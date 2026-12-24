#!/usr/bin/env python3
"""
SparkBuild DevKit Local Live-Reload Preview Server & Workbench.

Zero third-party dependencies (Python 3.9+ standard library only).
Serves a SparkBuild mini-app project with:
  - In-memory injection of the official SparkBuild browser runtime (Pocket.data IndexedDB + Pocket SDK)
  - On-the-fly official Lucide SVG serving without modifying the project directory
  - Automatic SSE hot reload (CSS hot-swap + full reload on HTML/JS/JSON edits)
  - Desktop workbench with iPhone/Android/iPad/Desktop frames, SparkBuild capsule overlay,
    Safe Area guides, Live Validator, interactive native capability mocks, Pocket.data inspector,
    live console streaming, LAN mobile QR preview, and one-click strict ZIP export
  - Pre-wired LAN endpoints (/__sparkbuild__/meta, /events, /bundle.zip, /log) ready for
    native SparkBuild mobile live-preview integration.

Usage:
  python3 scripts/sparkbuild_preview.py <project_dir> [--port 4173] [--lan] [--open] [--background]
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.server
import json
import mimetypes
import os
import queue
import re
import secrets
import signal
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
DEVKIT_DIR = SCRIPTS_DIR.parent
PREVIEW_ASSETS_DIR = SCRIPTS_DIR / "preview"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import sparkbuild_pack as sp  # noqa: E402


# ---------------------------------------------------------------------------
# Pure-Python ISO/IEC 18004 QR Code Generator (Versions 1-6, EC Level L, Byte)
# ---------------------------------------------------------------------------

_QR_VERSIONS: List[Tuple[int, int, int, int, List[int]]] = [
    # (version, size, total_data_cw, ec_cw_per_block, alignment_centers)
    # Note: Versions 1-5 have 1 block; Version 6 has 2 identical blocks (68 data + 18 EC each).
    (1, 21, 19, 7, []),
    (2, 25, 34, 10, [6, 18]),
    (3, 29, 55, 15, [6, 22]),
    (4, 33, 80, 20, [6, 26]),
    (5, 37, 108, 26, [6, 30]),
    (6, 41, 136, 18, [6, 34]),
]

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree: int) -> List[int]:
    poly = [1]
    for i in range(degree):
        root = _GF_EXP[i]
        nxt = [0] * (len(poly) + 1)
        for j, coeff in enumerate(poly):
            nxt[j] ^= coeff
            nxt[j + 1] ^= _gf_mul(coeff, root)
        poly = nxt
    return poly


def _rs_encode(data: Sequence[int], ec_len: int) -> List[int]:
    gen = _rs_generator(ec_len)
    rem = list(data) + [0] * ec_len
    for i in range(len(data)):
        factor = rem[i]
        if factor:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], factor)
    return rem[len(data):]


def _format_bits(mask: int) -> int:
    # EC Level L = 0b01
    data = (0b01 << 3) | (mask & 0b111)
    rem = data << 10
    poly = 0b10100110111
    for bit in range(14, 9, -1):
        if rem & (1 << bit):
            rem ^= poly << (bit - 10)
    return ((data << 10) | rem) ^ 0b101010000010010


def encode_qr_matrix(text: str) -> List[List[bool]]:
    payload = text.encode("utf-8")
    spec = None
    for candidate in _QR_VERSIONS:
        ver, _, data_cw, _, _ = candidate
        # Mode (4 bits) + char count (8 bits for V1-9) = 12 bits -> 2 bytes overhead
        if len(payload) <= data_cw - 2:
            spec = candidate
            break
    if spec is None:
        raise ValueError("QR payload too long for built-in encoder (max 134 bytes).")

    version, size, total_data_cw, ec_cw_per_block, align_centers = spec
    num_blocks = 2 if version == 6 else 1

    # Bit stream: 0100 (byte mode), 8-bit length, payload bytes, terminator, byte-align, pad
    bits: List[int] = [0, 1, 0, 0]
    for shift in range(7, -1, -1):
        bits.append((len(payload) >> shift) & 1)
    for byte in payload:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    max_bits = total_data_cw * 8
    term = min(4, max_bits - len(bits))
    bits.extend([0] * term)
    while len(bits) % 8 != 0:
        bits.append(0)
    codewords = [
        int("".join(str(b) for b in bits[i:i + 8]), 2)
        for i in range(0, len(bits), 8)
    ]
    pad_bytes = [0xEC, 0x11]
    pad_idx = 0
    while len(codewords) < total_data_cw:
        codewords.append(pad_bytes[pad_idx % 2])
        pad_idx += 1

    # Split into RS blocks & interleave
    block_size = total_data_cw // num_blocks
    data_blocks = [codewords[i * block_size:(i + 1) * block_size] for i in range(num_blocks)]
    ec_blocks = [_rs_encode(b, ec_cw_per_block) for b in data_blocks]

    interleaved: List[int] = []
    for col in range(block_size):
        for blk in data_blocks:
            interleaved.append(blk[col])
    for col in range(ec_cw_per_block):
        for blk in ec_blocks:
            interleaved.append(blk[col])

    stream_bits: List[int] = []
    for cw in interleaved:
        for shift in range(7, -1, -1):
            stream_bits.append((cw >> shift) & 1)

    # Build base matrix & reserved map
    matrix: List[List[bool]] = [[False] * size for _ in range(size)]
    reserved: List[List[bool]] = [[False] * size for _ in range(size)]

    def set_fn(r: int, c: int, val: bool) -> None:
        if 0 <= r < size and 0 <= c < size:
            matrix[r][c] = val
            reserved[r][c] = True

    def draw_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if dr in (-1, 7) or dc in (-1, 7):
                    set_fn(r, c, False)
                else:
                    dark = (
                        dr in (0, 6)
                        or dc in (0, 6)
                        or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_fn(r, c, dark)

    draw_finder(0, 0)
    draw_finder(0, size - 7)
    draw_finder(size - 7, 0)

    # Timing patterns
    for i in range(8, size - 8):
        dark = (i % 2 == 0)
        set_fn(6, i, dark)
        set_fn(i, 6, dark)

    # Alignment patterns
    for r_c in align_centers:
        for c_c in align_centers:
            if reserved[r_c][c_c]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) != 1
                    set_fn(r_c + dr, c_c + dc, dark)

    # Dark module & reserve format info strips
    set_fn(4 * version + 9, 8, True)
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(8):
        reserved[8][size - 1 - i] = True
    for i in range(7):
        reserved[size - 1 - i][8] = True

    # Place data bits in zig-zag columns
    bit_idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[row][c]:
                    matrix[row][c] = bool(stream_bits[bit_idx]) if bit_idx < len(stream_bits) else False
                    bit_idx += 1
        upward = not upward
        col -= 2

    def mask_cond(mask: int, r: int, c: int) -> bool:
        if mask == 0:
            return (r + c) % 2 == 0
        if mask == 1:
            return r % 2 == 0
        if mask == 2:
            return c % 3 == 0
        if mask == 3:
            return (r + c) % 3 == 0
        if mask == 4:
            return ((r // 2) + (c // 3)) % 2 == 0
        if mask == 5:
            return ((r * c) % 2) + ((r * c) % 3) == 0
        if mask == 6:
            return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
        return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0

    def apply_mask_and_format(mask: int) -> List[List[bool]]:
        m = [row[:] for row in matrix]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and mask_cond(mask, r, c):
                    m[r][c] = not m[r][c]
        fmt = _format_bits(mask)
        # Format bits placed MSB (14) down to LSB (0)
        f_bits = [(fmt >> (14 - i)) & 1 for i in range(15)]
        # Top-left around finder
        top_coords = [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]
        for idx, (r, c) in enumerate(top_coords):
            m[r][c] = bool(f_bits[idx])
        # Bottom-left & top-right
        for i in range(7):
            m[size - 1 - i][8] = bool(f_bits[i])
        for i in range(8):
            m[8][size - 8 + i] = bool(f_bits[7 + i])
        return m

    def penalty(m: List[List[bool]]) -> int:
        score = 0
        for r in range(size):
            run_val, run_len = m[r][0], 1
            for c in range(1, size):
                if m[r][c] == run_val:
                    run_len += 1
                else:
                    if run_len >= 5:
                        score += run_len - 2
                    run_val, run_len = m[r][c], 1
            if run_len >= 5:
                score += run_len - 2
        for c in range(size):
            run_val, run_len = m[0][c], 1
            for r in range(1, size):
                if m[r][c] == run_val:
                    run_len += 1
                else:
                    if run_len >= 5:
                        score += run_len - 2
                    run_val, run_len = m[r][c], 1
            if run_len >= 5:
                score += run_len - 2
        for r in range(size - 1):
            for c in range(size - 1):
                v = m[r][c]
                if m[r][c + 1] == v and m[r + 1][c] == v and m[r + 1][c + 1] == v:
                    score += 3
        dark_count = sum(1 for row in m for cell in row if cell)
        ratio = abs((dark_count * 100) // (size * size) - 50) // 5
        score += ratio * 10
        return score

    best_matrix = None
    best_score = 10**9
    for mask_id in range(8):
        cand = apply_mask_and_format(mask_id)
        sc = penalty(cand)
        if sc < best_score:
            best_score = sc
            best_matrix = cand
    assert best_matrix is not None
    return best_matrix


def render_qr_svg(text: str, border: int = 3) -> str:
    try:
        matrix = encode_qr_matrix(text)
    except ValueError:
        return ""
    size = len(matrix)
    full = size + border * 2
    rects = []
    for r, row in enumerate(matrix):
        for c, cell in enumerate(row):
            if cell:
                rects.append(f"M{c + border},{r + border}h1v1h-1z")
    path_d = "".join(rects)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {full} {full}" shape-rendering="crispEdges">'
        f'<rect width="{full}" height="{full}" fill="#ffffff"/>'
        f'<path d="{path_d}" fill="#0f172a"/>'
        f"</svg>"
    )


def render_qr_terminal(text: str, border: int = 2) -> str:
    try:
        matrix = encode_qr_matrix(text)
    except ValueError:
        return ""
    size = len(matrix)
    padded: List[List[bool]] = []
    empty_row = [False] * (size + border * 2)
    for _ in range(border):
        padded.append(empty_row)
    for row in matrix:
        padded.append([False] * border + row + [False] * border)
    for _ in range(border):
        padded.append(empty_row)

    lines: List[str] = []
    for r in range(0, len(padded), 2):
        top = padded[r]
        bot = padded[r + 1] if r + 1 < len(padded) else empty_row
        # Dark module = space/black, light module = full block so dark terminals scan reliably;
        # Using inverted contrast (white background blocks, dark ink) works on both dark & light themes
        # when paired with quiet zone. Standard convention: dark QR module = "█", light = " ".
        # Wait: on dark terminal backgrounds, black-on-white ("█" for light, " " for dark) scans best!
        # Let's invert: light=█, dark=space (white quiet zone around dark modules).
        chars = []
        for t, b in zip(top, bot):
            t_light, b_light = (not t), (not b)
            if t_light and b_light:
                chars.append("█")
            elif t_light and not b_light:
                chars.append("▀")
            elif not t_light and b_light:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append("".join(chars))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helpers: LAN IP, MIME types, HTML injection
# ---------------------------------------------------------------------------

MIME_OVERRIDES: Dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".pdf": "application/pdf",
}

HEAD_OPEN_RE = re.compile(r"<head\b[^>]*>", re.IGNORECASE)


def guess_content_type(rel_path: str) -> str:
    ext = Path(rel_path).suffix.lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    guessed, _ = mimetypes.guess_type(rel_path)
    return guessed or "application/octet-stream"


def inject_preview_bootstrap(html: str) -> str:
    tag = '\n<script src="/__sparkbuild__/bootstrap.js" charset="utf-8"></script>\n'
    m = HEAD_OPEN_RE.search(html)
    if m:
        return html[:m.end()] + tag + html[m.end():]
    return tag + html


def detect_lan_ip() -> Optional[str]:
    # On macOS, prefer physical Wi-Fi / Ethernet interfaces (en0..en6) so VPN/TUN
    # virtual interfaces (utun*, 198.18.*, 172.19.*) don't hijack the phone QR URL.
    if sys.platform == "darwin":
        for iface in ("en0", "en1", "en2", "en3", "en4", "en5", "en6"):
            try:
                out = subprocess.check_output(
                    ["ipconfig", "getifaddr", iface],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=1.5,
                ).strip()
                if out and not out.startswith("127.") and not out.startswith("169.254."):
                    return out
            except Exception:
                continue

    if sys.platform.startswith("linux"):
        try:
            out = subprocess.check_output(
                ["ip", "-4", "-o", "addr", "show", "scope", "global"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=1.5,
            )
            skip_prefixes = ("lo", "tun", "utun", "tap", "docker", "br-", "veth", "wg", "tailscale")
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 4 and not parts[1].startswith(skip_prefixes):
                    ip = parts[3].split("/")[0]
                    if ip and not ip.startswith("127.") and not ip.startswith("198.18."):
                        return ip
        except Exception:
            pass

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127.") and not ip.startswith("198.18."):
                return ip
    except OSError:
        pass
    try:
        host_ip = socket.gethostbyname(socket.gethostname())
        if host_ip and not host_ip.startswith("127."):
            return host_ip
    except OSError:
        pass
    return None


def find_free_port(host: str, preferred: int, auto_fallback: bool) -> int:
    if preferred == 0 or not auto_fallback:
        return preferred
    for candidate in range(preferred, preferred + 40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, candidate))
                return candidate
            except OSError:
                continue
    return preferred


# ---------------------------------------------------------------------------
# Live Project State, Validation & SSE Broadcast Hub
# ---------------------------------------------------------------------------

class DevMediaStore:
    """Ephemeral in-memory media store backing Pocket.media/camera/photos/audio in preview."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: Dict[str, Tuple[Dict[str, Any], bytes]] = {}

    def save(self, data: bytes, mime: str, name: str = "", extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        media_id = str(uuid.uuid4())
        url = f"/__sparkbuild__/media/{media_id}"
        meta: Dict[str, Any] = {
            "id": media_id,
            "url": url,
            "blobURL": url,
            "dataUrl": url,
            "mime": mime or "application/octet-stream",
            "name": name or f"media-{media_id[:8]}",
            "byteLength": len(data),
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
        if extra:
            for k, v in extra.items():
                if v is not None and k not in ("id", "url", "base64"):
                    meta[k] = v
        with self._lock:
            self._items[media_id] = (meta, data)
        return dict(meta)

    def get(self, media_id: str) -> Optional[Tuple[Dict[str, Any], bytes]]:
        with self._lock:
            entry = self._items.get(media_id)
            if not entry:
                return None
            return dict(entry[0]), entry[1]

    def list_items(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(meta) for meta, _ in self._items.values()]

    def remove(self, media_id: str) -> bool:
        with self._lock:
            return self._items.pop(media_id, None) is not None


def compute_project_id(project_dir: Path) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"sparkbuild-preview://{project_dir.resolve().as_posix()}"))


class PreviewState:
    def __init__(
        self,
        project_dir: Path,
        lucide_json: Optional[str] = None,
        lan_enabled: bool = False,
        lan_ip: Optional[str] = None,
        token: Optional[str] = None,
        log_file: Optional[Path] = None,
    ) -> None:
        self.project_dir = project_dir.resolve()
        self.project_id = compute_project_id(self.project_dir)
        self.catalogue = sp.find_lucide_catalogue(lucide_json)
        self.lan_enabled = lan_enabled
        self.lan_ip = (lan_ip or detect_lan_ip()) if lan_enabled else None
        self.token = token or secrets.token_hex(6)
        self.port = 0
        self.log_file = log_file.resolve() if log_file else None

        self.media = DevMediaStore()
        self._lock = threading.RLock()
        self._subscribers: Set[queue.Queue[Tuple[str, str]]] = set()
        self._logs: List[Dict[str, Any]] = []
        self._signature: Dict[str, Tuple[int, int]] = {}

        # Snapshot fields populated by refresh()
        self.files_by_path: Dict[str, sp.ProjectFile] = {}
        self.prepared_files: List[sp.ProjectFile] = []
        self.revision: str = ""
        self.app_name: str = "Mini App"
        self.manifest: Dict[str, Any] = {}
        self.schema: Optional[Dict[str, Any]] = None
        self.json_resources: Dict[str, str] = {}
        self.capabilities: List[str] = []
        self.js_engine: Optional[str] = None
        self.errors: List[sp.Issue] = []
        self.warnings: List[sp.Issue] = []

        self.runtime_js = self._load_official_runtime_js()
        self.i18n_js = (PREVIEW_ASSETS_DIR / "i18n.js").read_text(encoding="utf-8")
        self.bridge_js = (PREVIEW_ASSETS_DIR / "bridge.js").read_text(encoding="utf-8")
        self.workbench_html = (PREVIEW_ASSETS_DIR / "workbench.html").read_text(encoding="utf-8")

        self.refresh(initial=True)

    def _load_official_runtime_js(self) -> str:
        candidates = [
            DEVKIT_DIR / "assets" / "pocket-browser-runtime.js",
            SCRIPTS_DIR / "pocket-browser-runtime.js",
        ]
        for path in candidates:
            if path.is_file():
                return path.read_text(encoding="utf-8")
        raise FileNotFoundError(
            "Official browser runtime 'assets/pocket-browser-runtime.js' not found. "
            "Run PocketApps scripts/sync_sparkbuild_devkit.py to generate it."
        )

    def _collect_disk_signature(self) -> Dict[str, Tuple[int, int]]:
        sig: Dict[str, Tuple[int, int]] = {}
        root = self.project_dir
        for dirpath, dirnames, filenames in os.walk(root):
            rel_dir = Path(dirpath).relative_to(root)
            dirnames[:] = [
                d for d in sorted(dirnames)
                if d not in sp.IGNORED_DIRS
                and not d.startswith(".")
                and not (rel_dir == Path(".") and d.lower() == "pocket-runtime")
            ]
            for fname in sorted(filenames):
                if fname in sp.IGNORED_FILES or fname.startswith("."):
                    continue
                if fname.lower().endswith(".zip") and rel_dir == Path("."):
                    continue
                rel = (rel_dir / fname).as_posix()
                if rel.startswith("./"):
                    rel = rel[2:]
                if rel.lower() == sp.CONTRACT["infoPath"]:
                    continue
                full = Path(dirpath) / fname
                try:
                    st = full.stat()
                    sig[rel] = (st.st_mtime_ns, st.st_size)
                except OSError:
                    continue
        return sig

    def refresh(self, initial: bool = False) -> Optional[Dict[str, Any]]:
        new_sig = self._collect_disk_signature()
        with self._lock:
            if not initial and new_sig == self._signature:
                return None
            old_sig = self._signature
            self._signature = new_sig

            changed_paths = sorted(
                (set(old_sig.keys()) ^ set(new_sig.keys()))
                | {p for p in (set(old_sig.keys()) & set(new_sig.keys())) if old_sig[p] != new_sig[p]}
            )
            css_only = bool(changed_paths) and all(p.lower().endswith(".css") for p in changed_paths)

            raw_files, scan_issues = sp.scan_project_directory(self.project_dir, include_reserved=False)
            prepared = sp.prepare_manifest(list(raw_files), auto_manifest=True)
            prepared, _, lucide_issues = sp.materialize_lucide(prepared, catalogue=self.catalogue, auto_lucide=True)
            val_issues, js_engine = sp.validate_project(
                prepared,
                lucide_catalogue=self.catalogue,
                require_lucide_files=True,
                fail_on_deprecated=True,
            )

            deduped: List[sp.Issue] = []
            seen: Set[Tuple[str, str, str, str]] = set()
            for item in scan_issues + lucide_issues + val_issues:
                key = (item.severity, item.rule, item.path, item.message)
                if key not in seen:
                    seen.add(key)
                    deduped.append(item)

            hasher = hashlib.sha256()
            for f in sorted(prepared, key=lambda it: it.path):
                hasher.update(f.path.encode("utf-8"))
                hasher.update(b"\0")
                hasher.update(f.data)
                hasher.update(b"\0")
            revision = hasher.hexdigest()

            by_path = {f.path: f for f in prepared}
            manifest_dict: Dict[str, Any] = {}
            manifest_file = by_path.get(sp.CONTRACT["manifestPath"])
            if manifest_file and manifest_file.text:
                try:
                    parsed = json.loads(manifest_file.text)
                    if isinstance(parsed, dict):
                        manifest_dict = parsed
                except Exception:
                    pass

            schema_dict: Optional[Dict[str, Any]] = None
            data_cfg = manifest_dict.get("data") if isinstance(manifest_dict, dict) else None
            schema_path = data_cfg.get("schema") if isinstance(data_cfg, dict) else "data/schema.json"
            if isinstance(schema_path, str) and schema_path in by_path and by_path[schema_path].text:
                try:
                    parsed_schema = json.loads(by_path[schema_path].text or "")
                    if isinstance(parsed_schema, dict):
                        schema_dict = parsed_schema
                except Exception:
                    pass

            json_resources = {
                f.path: f.text
                for f in prepared
                if f.path.endswith(".json") and f.text is not None
            }

            caps_obj = manifest_dict.get("capabilities") if isinstance(manifest_dict, dict) else {}
            req_caps = caps_obj.get("required", []) if isinstance(caps_obj, dict) else []
            opt_caps = caps_obj.get("optional", []) if isinstance(caps_obj, dict) else []
            all_caps = sorted({c for c in list(req_caps) + list(opt_caps) if isinstance(c, str)})

            app_meta = manifest_dict.get("app") if isinstance(manifest_dict, dict) else {}
            app_name = (
                (app_meta.get("name") if isinstance(app_meta, dict) else None)
                or sp.infer_title_from_html(prepared)
                or self.project_dir.name
            )

            self.prepared_files = prepared
            self.files_by_path = by_path
            self.revision = revision
            self.app_name = str(app_name)
            self.manifest = manifest_dict
            self.schema = schema_dict
            self.json_resources = json_resources
            self.capabilities = all_caps
            self.js_engine = js_engine
            self.errors = [i for i in deduped if i.severity == "error"]
            self.warnings = [i for i in deduped if i.severity == "warning"]

            payload = self.meta_payload(changed_paths=changed_paths, css_only=css_only)

        if not initial:
            self.broadcast("update", payload)
            stamp = datetime.now().strftime("%H:%M:%S")
            changed_str = ", ".join(changed_paths[:4]) + ("…" if len(changed_paths) > 4 else "")
            if self.errors:
                print(
                    f"[{stamp}] Updated (r:{revision[:8]}) · {changed_str} · "
                    f"VALIDATION FAILED ({len(self.errors)} error(s), {len(self.warnings)} warning(s))",
                    flush=True,
                )
                for err in self.errors[:5]:
                    print(f"    {err.format_line()}", flush=True)
            else:
                mode = "CSS hot-swap" if css_only else "Reload"
                print(
                    f"[{stamp}] {mode} (r:{revision[:8]}) · {changed_str} · OK (0 errors, {len(self.warnings)} warning(s))",
                    flush=True,
                )
        return payload

    def meta_payload(self, changed_paths: Optional[List[str]] = None, css_only: bool = False) -> Dict[str, Any]:
        with self._lock:
            lan_base = f"http://{self.lan_ip}:{self.port}" if (self.lan_enabled and self.lan_ip and self.port) else None
            lan_app_url = f"{lan_base}/app/" if lan_base else None
            lan_bundle_url = f"{lan_base}/__sparkbuild__/bundle.zip" if lan_base else None
            lan_install_link = (
                f"pocketapps://import?url={urllib.parse.quote(lan_bundle_url, safe='')}&token={urllib.parse.quote(self.token, safe='')}"
                if lan_bundle_url else None
            )
            qr_target = lan_install_link or (
                f"pocketapps://import?url={urllib.parse.quote(f'http://127.0.0.1:{self.port}/__sparkbuild__/bundle.zip', safe='')}&token={urllib.parse.quote(self.token, safe='')}"
                if self.port else ""
            )
            app_obj = self.manifest.get("app") if isinstance(self.manifest, dict) else {}
            raw_icon = app_obj.get("icon") if isinstance(app_obj, dict) else None
            icon_dict = (
                {"symbol": raw_icon["symbol"], "color": raw_icon["color"]}
                if sp.is_valid_app_icon(raw_icon)
                else dict(sp.DEFAULT_APP_ICON)
            )
            icon_svg = sp.render_launcher_icon_svg(icon_dict["symbol"], icon_dict["color"], self.catalogue, size=120)
            return {
                "appName": self.app_name,
                "projectId": self.project_id,
                "revision": self.revision,
                "fileCount": len(self.prepared_files),
                "files": [f.path for f in self.prepared_files],
                "capabilities": self.capabilities,
                "manifest": self.manifest,
                "icon": icon_dict,
                "iconSvg": icon_svg,
                "hasSchema": self.schema is not None,
                "jsSyntaxChecker": self.js_engine or "unavailable",
                "validation": {
                    "ok": len(self.errors) == 0,
                    "errors": [i.to_dict() for i in self.errors],
                    "warnings": [i.to_dict() for i in self.warnings],
                },
                "changedPaths": changed_paths or [],
                "cssOnly": css_only,
                "lanEnabled": bool(self.lan_enabled and self.lan_ip),
                "lanAppUrl": lan_app_url,
                "lanInstallLink": lan_install_link,
                "lanDeepLink": lan_install_link,
                "token": self.token,
                "qrSvg": render_qr_svg(qr_target) if qr_target else "",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def render_bootstrap_js(self) -> bytes:
        with self._lock:
            preview_ctx = {
                "projectId": self.project_id,
                "revision": self.revision,
                "manifest": self.manifest,
                "schema": self.schema,
                "resources": self.json_resources,
                "nativeCapabilities": self.capabilities,
            }
            ctx_json = json.dumps(preview_ctx, ensure_ascii=False)
            combined = (
                "window.__pocketAutoBoot = false;\n"
                f"window.__sparkbuildPreview = {ctx_json};\n"
                + self.runtime_js
                + "\n"
                + self.i18n_js
                + "\n"
                + self.bridge_js
                + "\n"
            )
            return combined.encode("utf-8")

    def resolve_app_file(self, rel_path: str) -> Optional[Tuple[bytes, str]]:
        rel = rel_path.lstrip("/")
        if not rel:
            rel = str(self.manifest.get("runtime", {}).get("entry") or sp.CONTRACT["entry"])
        if ".." in rel.split("/") or "\x00" in rel or "\\" in rel:
            return None

        with self._lock:
            entry = self.files_by_path.get(rel)
            if entry is not None:
                if rel.lower().endswith(".html") and entry.text is not None:
                    injected = inject_preview_bootstrap(entry.text)
                    return injected.encode("utf-8"), "text/html; charset=utf-8"
                return entry.data, guess_content_type(rel)

            # Fallback: on-the-fly Lucide SVG lookup even if referenced dynamically during drafting
            m = re.fullmatch(r"assets/lucide/([A-Za-z0-9_-]+)\.svg", rel)
            if m and self.catalogue and m.group(1) in self.catalogue.icons:
                svg = self.catalogue.render_svg(m.group(1))
                return svg.encode("utf-8"), "image/svg+xml; charset=utf-8"

            # Direct disk fallback for non-indexed preview assets (never escaping project_dir)
            candidate = (self.project_dir / rel).resolve()
            try:
                candidate.relative_to(self.project_dir)
            except ValueError:
                return None
            if candidate.is_file() and not candidate.is_symlink():
                data = candidate.read_bytes()
                if rel.lower().endswith(".html"):
                    try:
                        injected = inject_preview_bootstrap(data.decode("utf-8"))
                        return injected.encode("utf-8"), "text/html; charset=utf-8"
                    except UnicodeDecodeError:
                        pass
                return data, guess_content_type(rel)
        return None

    def build_bundle_zip(self) -> Tuple[Optional[bytes], str, List[Dict[str, str]]]:
        with self._lock:
            if self.errors:
                return None, sp.safe_zip_filename(self.app_name), [i.to_dict() for i in self.errors]
            archive_files = list(self.prepared_files)
            info_file = sp.build_project_info_file(self.prepared_files, self.manifest)
            if info_file is not None:
                archive_files.append(info_file)
            return (
                sp.build_strict_zip_bytes(archive_files),
                sp.safe_zip_filename(self.app_name),
                [],
            )

    def record_log(self, entry: Dict[str, Any]) -> None:
        cleaned = {
            "level": str(entry.get("level") or "log")[:16],
            "source": str(entry.get("source") or "app")[:80],
            "message": str(entry.get("message") or "")[:4000],
            "stack": str(entry.get("stack") or "")[:4000],
            "timestamp": str(entry.get("timestamp") or datetime.now(timezone.utc).isoformat()),
        }
        with self._lock:
            self._logs.append(cleaned)
            if len(self._logs) > 200:
                self._logs = self._logs[-200:]
        if self.log_file:
            try:
                self.log_file.parent.mkdir(parents=True, exist_ok=True)
                with self.log_file.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(cleaned, ensure_ascii=False) + "\n")
            except OSError:
                pass
        if cleaned["level"] == "error":
            print(f"[PREVIEW ERROR] ({cleaned['source']}) {cleaned['message']}", file=sys.stderr, flush=True)

    def get_logs(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._logs)

    def subscribe(self) -> "queue.Queue[Tuple[str, str]]":
        q: "queue.Queue[Tuple[str, str]]" = queue.Queue(maxsize=32)
        with self._lock:
            self._subscribers.add(q)
        return q

    def unsubscribe(self, q: "queue.Queue[Tuple[str, str]]") -> None:
        with self._lock:
            self._subscribers.discard(q)

    def broadcast(self, event: str, payload: Dict[str, Any]) -> None:
        encoded = json.dumps(payload, ensure_ascii=False)
        with self._lock:
            subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait((event, encoded))
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait((event, encoded))
                except queue.Empty:
                    pass

    def close_all_subscribers(self) -> None:
        with self._lock:
            subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait(("__close__", ""))
            except queue.Full:
                pass


# ---------------------------------------------------------------------------
# Threaded HTTP Server & Request Handler
# ---------------------------------------------------------------------------

class SparkBuildPreviewServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address: Tuple[str, int], state: PreviewState) -> None:
        self.state = state
        self.stop_event = threading.Event()
        super().__init__(server_address, PreviewRequestHandler)
        self.state.port = int(self.server_address[1])


class PreviewRequestHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Suppress noisy per-asset HTTP logs; file watcher & runtime errors print cleanly instead.
        return

    @property
    def state(self) -> PreviewState:
        return self.server.state  # type: ignore[attr-defined]

    def _send_bytes(
        self,
        status: int,
        data: bytes,
        content_type: str,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, must-revalidate")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, obj: Any) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, raw, "application/json; charset=utf-8")

    def _read_json_body(self, max_bytes: int = 25 * 1024 * 1024) -> Optional[Dict[str, Any]]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length < 0 or length > max_bytes:
            return None
        raw = self.rfile.read(length) if length else b"{}"
        try:
            parsed = json.loads(raw.decode("utf-8"))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/":
            self._send_bytes(200, self.state.workbench_html.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path == "/app":
            self.send_response(302)
            self.send_header("Location", "/app/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if path.startswith("/app/"):
            rel = urllib.parse.unquote(path[len("/app/"):])
            resolved = self.state.resolve_app_file(rel)
            if resolved is None:
                self._send_bytes(404, f"Not found: {rel}".encode("utf-8"), "text/plain; charset=utf-8")
                return
            data, ctype = resolved
            self._send_bytes(200, data, ctype)
            return

        if path == "/__sparkbuild__/bootstrap.js":
            self._send_bytes(200, self.state.render_bootstrap_js(), "text/javascript; charset=utf-8")
            return

        if path == "/__sparkbuild__/i18n.js":
            self._send_bytes(200, self.state.i18n_js.encode("utf-8"), "text/javascript; charset=utf-8")
            return

        if path == "/__sparkbuild__/meta":
            self._send_json(200, self.state.meta_payload())
            return

        if path == "/__sparkbuild__/icon.svg":
            svg = self.state.meta_payload().get("iconSvg") or ""
            self._send_bytes(200, svg.encode("utf-8"), "image/svg+xml; charset=utf-8")
            return

        if path.startswith("/__sparkbuild__/bezels/"):
            name = urllib.parse.unquote(path[len("/__sparkbuild__/bezels/"):])
            if not re.fullmatch(r"[A-Za-z0-9._-]+\.(?:png|webp|svg)", name):
                self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
                return
            bezel_file = PREVIEW_ASSETS_DIR / "bezels" / name
            if not bezel_file.is_file():
                self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
                return
            self._send_bytes(200, bezel_file.read_bytes(), guess_content_type(name))
            return

        if path == "/__sparkbuild__/logs":
            self._send_json(200, {"logs": self.state.get_logs()})
            return

        if path == "/__sparkbuild__/qr.svg":
            target = (query.get("data") or [""])[0]
            if not target:
                self._send_bytes(400, b"Missing data parameter", "text/plain; charset=utf-8")
                return
            svg = render_qr_svg(target)
            if not svg:
                self._send_bytes(400, b"Payload too long for QR", "text/plain; charset=utf-8")
                return
            self._send_bytes(200, svg.encode("utf-8"), "image/svg+xml; charset=utf-8")
            return

        if path == "/__sparkbuild__/bundle.zip":
            client_ip = (self.client_address[0] if self.client_address else "")
            is_loopback = client_ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")
            req_token = (query.get("token") or [""])[0]
            if not is_loopback and req_token != self.state.token:
                self._send_json(403, {"ok": False, "error": "Invalid or missing LAN install token."})
                return
            zip_bytes, filename, errors = self.state.build_bundle_zip()
            if zip_bytes is None:
                self._send_json(422, {"ok": False, "errors": errors})
                return
            ascii_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename) or "SparkBuild-App.zip"
            utf8_name = urllib.parse.quote(filename)
            self._send_bytes(
                200,
                zip_bytes,
                "application/zip",
                extra_headers={
                    "Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{utf8_name}",
                },
            )
            return

        if path == "/__sparkbuild__/media":
            self._send_json(200, {"items": self.state.media.list_items()})
            return

        if path.startswith("/__sparkbuild__/media/"):
            media_id = urllib.parse.unquote(path[len("/__sparkbuild__/media/"):])
            found = self.state.media.get(media_id)
            if not found:
                self._send_json(404, {"ok": False, "code": "invalid", "message": "Media not found"})
                return
            meta, raw = found
            if query.get("meta") == ["1"]:
                self._send_json(200, meta)
            else:
                self._send_bytes(200, raw, str(meta.get("mime") or "application/octet-stream"))
            return

        if path == "/__sparkbuild__/events":
            self._handle_sse()
            return

        self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path

        if path == "/__sparkbuild__/log":
            body = self._read_json_body(max_bytes=256 * 1024)
            if body is None:
                self._send_json(400, {"ok": False, "error": "Invalid JSON"})
                return
            self.state.record_log(body)
            self._send_json(200, {"ok": True})
            return

        if path == "/__sparkbuild__/media":
            body = self._read_json_body(max_bytes=25 * 1024 * 1024)
            if body is None:
                self._send_json(400, {"ok": False, "error": "Invalid JSON"})
                return
            b64 = str(body.get("base64") or "")
            try:
                raw = base64.b64decode(b64, validate=False) if b64 else b""
            except Exception:
                self._send_json(400, {"ok": False, "error": "Invalid base64"})
                return
            mime = str(body.get("mime") or "application/octet-stream")
            name = str(body.get("name") or "")
            extra = {k: v for k, v in body.items() if k in ("width", "height", "duration")}
            meta = self.state.media.save(raw, mime=mime, name=name, extra=extra)
            self._send_json(200, meta)
            return

        self._send_json(404, {"ok": False, "error": "Not Found"})

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        if path.startswith("/__sparkbuild__/media/"):
            media_id = urllib.parse.unquote(path[len("/__sparkbuild__/media/"):])
            removed = self.state.media.remove(media_id)
            self._send_json(200, {"removed": removed})
            return
        self._send_json(404, {"ok": False, "error": "Not Found"})

    def _handle_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        q = self.state.subscribe()
        stop_event: threading.Event = self.server.stop_event  # type: ignore[attr-defined]
        try:
            init_payload = json.dumps(self.state.meta_payload(), ensure_ascii=False)
            self.wfile.write(f"event: connected\ndata: {init_payload}\n\n".encode("utf-8"))
            self.wfile.flush()
            while not stop_event.is_set():
                try:
                    ev_name, data = q.get(timeout=15.0)
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    continue
                if ev_name == "__close__":
                    break
                self.wfile.write(f"event: {ev_name}\ndata: {data}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            self.state.unsubscribe(q)


# ---------------------------------------------------------------------------
# Server Lifecycle & CLI Entrypoint
# ---------------------------------------------------------------------------

def start_preview_server(
    project_dir: Path,
    host: str = "127.0.0.1",
    port: int = 4173,
    lan: bool = False,
    lan_ip: Optional[str] = None,
    lucide_json: Optional[str] = None,
    token: Optional[str] = None,
    log_file: Optional[Path] = None,
    poll_interval: float = 0.35,
    auto_port_fallback: bool = True,
) -> Tuple[SparkBuildPreviewServer, threading.Thread]:
    bind_host = "0.0.0.0" if lan else host
    actual_port = find_free_port(bind_host, port, auto_fallback=auto_port_fallback)
    state = PreviewState(
        project_dir=project_dir,
        lucide_json=lucide_json,
        lan_enabled=lan or (bind_host == "0.0.0.0"),
        lan_ip=lan_ip,
        token=token,
        log_file=log_file,
    )
    server = SparkBuildPreviewServer((bind_host, actual_port), state)

    def watch_loop() -> None:
        while not server.stop_event.wait(poll_interval):
            try:
                state.refresh(initial=False)
            except Exception as exc:
                print(f"[WATCH ERROR] {exc}", file=sys.stderr, flush=True)

    watcher = threading.Thread(target=watch_loop, name="sparkbuild-watcher", daemon=True)
    watcher.start()
    return server, watcher


def stop_preview_server(server: SparkBuildPreviewServer) -> None:
    server.stop_event.set()
    server.state.close_all_subscribers()
    server.shutdown()
    server.server_close()


def preview_state_path(project_id: str) -> Path:
    return Path(tempfile.gettempdir()) / f"sparkbuild-preview-{project_id[:12]}.json"


def _write_json_atomic(path: Path, payload: Dict[str, Any]) -> None:
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _remove_state_file_if_owned(path: Path, pid: int) -> None:
    try:
        if not path.is_file():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("pid") == pid:
            path.unlink(missing_ok=True)
    except OSError:
        pass
    except ValueError:
        pass


def _fetch_local_meta(port: int, timeout: float = 0.6) -> Optional[Dict[str, Any]]:
    url = f"http://127.0.0.1:{port}/__sparkbuild__/meta"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, dict) else None
    except Exception:
        return None


def probe_running_preview(
    project_dir: Path,
    *,
    want_lan: bool,
    explicit_port: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    project_id = compute_project_id(project_dir)
    state_path = preview_state_path(project_id)
    if not state_path.is_file():
        return None
    try:
        recorded = json.loads(state_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(recorded, dict):
        return None
    port = recorded.get("port")
    if not isinstance(port, int) or port <= 0:
        return None
    if explicit_port is not None and explicit_port != port:
        return None

    meta = _fetch_local_meta(port)
    if not meta or meta.get("projectId") != project_id:
        return None
    if not want_lan and meta.get("lanEnabled"):
        return None
    if want_lan and not meta.get("lanEnabled") and detect_lan_ip():
        return None
    return {
        "pid": recorded.get("pid"),
        "port": port,
        "workbenchUrl": f"http://127.0.0.1:{port}/",
        "serverLog": recorded.get("serverLog"),
        "meta": meta,
    }


def _print_background_summary(
    *,
    project_dir: Path,
    workbench_url: str,
    meta: Dict[str, Any],
    pid: Optional[int],
    server_log: Optional[str],
    reused: bool,
) -> None:
    app_name = str(meta.get("appName") or "Mini App")
    status_note = "already running, auto-reloading" if reused else "background"
    pid_note = f", PID {pid}" if pid else ""
    validation = meta.get("validation") if isinstance(meta.get("validation"), dict) else {}
    errors = validation.get("errors") if isinstance(validation.get("errors"), list) else []
    warnings = validation.get("warnings") if isinstance(validation.get("warnings"), list) else []
    file_count = int(meta.get("fileCount") or 0)

    print("")
    print(f"  ✦ SparkBuild Live Preview — {app_name} ({status_note}{pid_note})")
    print(f"    Project:     {project_dir}")
    print(f"    Workbench:   {workbench_url}")
    if meta.get("lanEnabled") and meta.get("lanInstallLink"):
        print(f"    Install QR:  {meta['lanInstallLink']}")
    if errors:
        print(f"    Validation:  FAILED ({len(errors)} error(s), {len(warnings)} warning(s))")
    else:
        print(f"    Validation:  OK ({file_count} files, {len(warnings)} warning(s))")
    if server_log:
        print(f"    Server log:  {server_log}")
    if pid and os.name != "nt":
        print(f"    Stop:        kill {pid}")
    print("", flush=True)


def launch_background_preview(
    args: argparse.Namespace,
    project_dir: Path,
    *,
    explicit_port: bool,
    use_lan: bool,
) -> int:
    existing = probe_running_preview(
        project_dir,
        want_lan=use_lan,
        explicit_port=args.port if explicit_port else None,
    )
    if existing is not None:
        _print_background_summary(
            project_dir=project_dir,
            workbench_url=existing["workbenchUrl"],
            meta=existing["meta"],
            pid=existing.get("pid"),
            server_log=existing.get("serverLog"),
            reused=True,
        )
        if args.open_browser:
            webbrowser.open(existing["workbenchUrl"])
        return 0

    project_id = compute_project_id(project_dir)
    ready_file = Path(tempfile.gettempdir()) / f"sparkbuild-preview-ready-{project_id[:12]}-{os.getpid()}-{secrets.token_hex(4)}.json"
    server_log = Path(tempfile.gettempdir()) / f"sparkbuild-preview-{project_id[:12]}.log"

    cmd: List[str] = [
        sys.executable,
        str(Path(__file__).resolve()),
        str(project_dir),
        "--poll-interval",
        str(args.poll_interval),
        "--ready-file",
        str(ready_file),
    ]
    if explicit_port:
        cmd.extend(["--port", str(args.port)])
    if args.local:
        cmd.append("--local")
    if args.lan:
        cmd.append("--lan")
    if args.host:
        cmd.extend(["--host", args.host])
    if args.lan_ip:
        cmd.extend(["--lan-ip", args.lan_ip])
    if args.lucide_json:
        cmd.extend(["--lucide-json", args.lucide_json])
    if args.token:
        cmd.extend(["--token", args.token])
    if args.log_file:
        cmd.extend(["--log-file", args.log_file])

    popen_kwargs: Dict[str, Any] = {}
    if os.name == "nt":
        popen_kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        )
    else:
        popen_kwargs["start_new_session"] = True
        popen_kwargs["close_fds"] = True

    with server_log.open("wb") as log_fh:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            **popen_kwargs,
        )

    ready_data: Optional[Dict[str, Any]] = None
    deadline = time.monotonic() + 10.0
    try:
        while time.monotonic() < deadline:
            if ready_file.is_file():
                try:
                    parsed = json.loads(ready_file.read_text(encoding="utf-8"))
                    if isinstance(parsed, dict) and parsed.get("port"):
                        ready_data = parsed
                        break
                except Exception:
                    pass
            if proc.poll() is not None:
                break
            time.sleep(0.05)
    finally:
        ready_file.unlink(missing_ok=True)

    if ready_data is None:
        print("ERROR: SparkBuild preview server failed to start in background.", file=sys.stderr)
        if server_log.is_file():
            tail = server_log.read_text(encoding="utf-8", errors="replace").strip()
            if tail:
                print(tail[-2000:], file=sys.stderr)
        return 1

    port = int(ready_data["port"])
    workbench_url = str(ready_data.get("workbenchUrl") or f"http://127.0.0.1:{port}/")
    meta: Optional[Dict[str, Any]] = None
    verify_deadline = time.monotonic() + 2.0
    while time.monotonic() < verify_deadline:
        meta = _fetch_local_meta(port, timeout=0.5)
        if meta is not None:
            break
        time.sleep(0.05)

    if meta is None:
        print(f"ERROR: Preview server bound port {port} but did not respond on {workbench_url}.", file=sys.stderr)
        return 1

    # Record serverLog path alongside the child's state file for diagnostics.
    state_path = preview_state_path(project_id)
    try:
        _write_json_atomic(
            state_path,
            {
                "pid": ready_data.get("pid") or proc.pid,
                "port": port,
                "workbenchUrl": workbench_url,
                "projectDir": str(project_dir),
                "projectId": project_id,
                "serverLog": str(server_log),
            },
        )
    except OSError:
        pass

    _print_background_summary(
        project_dir=project_dir,
        workbench_url=workbench_url,
        meta=meta,
        pid=int(ready_data.get("pid") or proc.pid),
        server_log=str(server_log),
        reused=False,
    )
    if args.open_browser:
        webbrowser.open(workbench_url)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sparkbuild_preview.py",
        description="Live-reload local preview workbench for SparkBuild mini-apps (zero dependencies).",
    )
    parser.add_argument("dir", help="Mini-app project directory to preview.")
    parser.add_argument("--host", default=None, help="Bind host (defaults to 0.0.0.0 for LAN QR install; use --local for 127.0.0.1).")
    parser.add_argument("--port", type=int, default=4173, help="HTTP port (default: 4173; auto-increments if busy).")
    parser.add_argument("--lan", action="store_true", help="Bind 0.0.0.0 for LAN QR install (enabled by default unless --local is set).")
    parser.add_argument("--local", action="store_true", help="Bind 127.0.0.1 only (disable LAN QR install).")
    parser.add_argument("--lan-ip", help="Override the advertised LAN IP address.")
    parser.add_argument("--open", dest="open_browser", action="store_true", help="Open the preview workbench in your default browser.")
    parser.add_argument(
        "--background",
        action="store_true",
        help="Start (or reuse) the preview server detached in the background, print the active Workbench URL, and exit immediately.",
    )
    parser.add_argument("--lucide-json", help="Path to PocketLucideIcons-v0.525.0.json.")
    parser.add_argument("--token", help="Custom short token for pre-wired LAN dev endpoints.")
    parser.add_argument("--log-file", help="Optional JSONL file path to mirror live browser console/runtime errors.")
    parser.add_argument("--poll-interval", type=float, default=0.35, help="File watcher poll interval in seconds (default: 0.35).")
    parser.add_argument("--ready-file", help=argparse.SUPPRESS)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    raw_argv = list(argv) if argv is not None else sys.argv[1:]
    args = parser.parse_args(raw_argv)

    project_dir = Path(args.dir).resolve()
    if not project_dir.is_dir():
        print(f"ERROR: project directory not found: {project_dir}", file=sys.stderr)
        return 1

    explicit_port = any(tok == "--port" or tok.startswith("--port=") for tok in raw_argv)
    use_lan = (not args.local) and (args.lan or args.host in (None, "0.0.0.0"))
    if args.background:
        return launch_background_preview(args, project_dir, explicit_port=explicit_port, use_lan=use_lan)

    bind_host = "127.0.0.1" if args.local else (args.host or "0.0.0.0")
    server, _ = start_preview_server(
        project_dir=project_dir,
        host=bind_host,
        port=args.port,
        lan=use_lan,
        lan_ip=args.lan_ip,
        lucide_json=args.lucide_json,
        token=args.token,
        log_file=Path(args.log_file) if args.log_file else None,
        poll_interval=max(0.1, args.poll_interval),
        auto_port_fallback=not explicit_port,
    )

    state = server.state
    local_url = f"http://127.0.0.1:{state.port}/"
    meta = state.meta_payload()
    state_path = preview_state_path(state.project_id)
    startup_info = {
        "pid": os.getpid(),
        "port": state.port,
        "workbenchUrl": local_url,
        "projectDir": str(project_dir),
        "projectId": state.project_id,
    }
    try:
        _write_json_atomic(state_path, startup_info)
    except OSError:
        pass
    if args.ready_file:
        try:
            _write_json_atomic(Path(args.ready_file), startup_info)
        except OSError:
            pass

    print("")
    print(f"  ✦ SparkBuild Live Preview — {state.app_name}")
    print(f"    Project:     {project_dir}")
    print(f"    Workbench:   {local_url}")
    if meta["lanEnabled"] and meta["lanInstallLink"]:
        print(f"    Install QR:  {meta['lanInstallLink']}")
    if state.errors:
        print(f"    Validation:  FAILED ({len(state.errors)} error(s), {len(state.warnings)} warning(s))")
        for err in state.errors[:5]:
            print(f"      {err.format_line()}")
    else:
        print(f"    Validation:  OK ({len(state.prepared_files)} files, {len(state.warnings)} warning(s))")
    if meta["lanEnabled"] and meta["lanInstallLink"]:
        qr_txt = render_qr_terminal(meta["lanInstallLink"])
        if qr_txt:
            print("")
            print("  Scan in SparkBuild (My Apps → + → Scan QR Code) to install directly:")
            for line in qr_txt.splitlines():
                print("    " + line)
    print("")
    print("  Watching for file changes… Press Ctrl+C to stop.", flush=True)

    if args.open_browser:
        threading.Timer(0.25, lambda: webbrowser.open(local_url)).start()

    def handle_signal(_signum: int, _frame: Any) -> None:
        print("\nStopping SparkBuild preview server…", flush=True)
        threading.Thread(target=stop_preview_server, args=(server,), daemon=True).start()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    try:
        server.serve_forever(poll_interval=0.25)
    finally:
        _remove_state_file_if_owned(state_path, os.getpid())
        server.stop_event.set()
        server.state.close_all_subscribers()
        server.server_close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
