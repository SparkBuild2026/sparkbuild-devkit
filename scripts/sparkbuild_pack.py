#!/usr/bin/env python3
"""
SparkBuild Mini-App Validator, Icon Materializer & ZIP Packager.

Zero third-party dependencies (Python 3.9+ standard library only).
Works identically in local terminals and cloud Python sandboxes.

Usage:
  python3 sparkbuild_pack.py init <dir> --name "My App" [--template minimal|data]
  python3 sparkbuild_pack.py validate <dir> [--lucide-json <path>] [--json]
  python3 sparkbuild_pack.py pack <dir> [-o <output.zip>] [--name "..."] [--description "..."] [--in-place]
"""

from __future__ import annotations

import argparse
import base64
import dataclasses
import hashlib
import io
import json
import math
import os
import posixpath
import re
import shutil
import subprocess
import sys
import uuid
import zipfile
import zlib
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Authoritative SparkBuild v2 contract defaults (synced from RuntimeRules.swift)
# ---------------------------------------------------------------------------

DEFAULT_CONTRACT: Dict[str, Any] = {
    "format": "pocket.app",
    "formatVersion": 2,
    "sdkVersion": 2,
    "entry": "index.html",
    "manifestPath": "pocket.json",
    "infoPath": "pocket.info.json",
    "browserRuntimeDir": "pocket-runtime/",
    "lucideDir": "assets/lucide/",
    "lucideVersion": "0.525.0",
    "lucideResourceFile": "PocketLucideIcons-v0.525.0.json",
    "identifierPattern": r"^[A-Za-z][A-Za-z0-9_-]*$",
    "fieldTypes": ["string", "number", "boolean", "stringArray", "mediaRef"],
    "systemFields": ["createdAt", "id", "revision", "updatedAt"],
    "binaryExtensions": [
        "png", "jpg", "jpeg", "gif", "webp", "heic", "heif",
        "tiff", "tif", "bmp", "avif", "ico", "pdf", "docx",
    ],
    "documentAssetExtensions": ["txt", "md", "csv", "json"],
    "textExtensions": ["html", "css", "js", "svg", "json", "txt", "md", "csv"],
    "capabilities": [
        "camera", "microphone", "photos", "files", "notify", "calendar",
        "reminders", "widgets", "liveActivities", "biometrics", "contacts",
        "ai", "speech", "alarms",
    ],
    "deprecations": [
        {"api": "Pocket.health", "replacement": "manual health entries without device health access"},
        {"api": "Pocket.motion", "replacement": "manual input without motion or fitness access"},
        {"api": "Pocket.location", "replacement": "a manually entered location"},
        {"api": "devicemotion", "replacement": "touch controls without device motion access"},
        {"api": "deviceorientation", "replacement": "touch controls without device orientation access"},
        {"api": "Pocket.calendar.list", "replacement": "project-local records; manage system events in Calendar"},
        {"api": "Pocket.calendar.update", "replacement": "the system Calendar app for editing saved events"},
        {"api": "Pocket.calendar.remove", "replacement": "the system Calendar app for deleting saved events"},
    ],
}

# Modules that map to PocketCapability IDs in pocket.json.capabilities
CAPABILITY_MODULES: Dict[str, str] = {
    "camera": "camera",
    "scan": "camera",
    "audio": "microphone",
    "photos": "photos",
    "files": "files",
    "notify": "notify",
    "calendar": "calendar",
    "reminders": "reminders",
    "widgets": "widgets",
    "activities": "liveActivities",
    "auth": "biometrics",
    "contacts": "contacts",
    "ai": "ai",
    "speech": "speech",
    "alarms": "alarms",
}

IGNORED_DIRS: Set[str] = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", "__MACOSX",
    ".venv", "venv", ".idea", ".vscode", ".pytest_cache", "dist", "build",
}
IGNORED_FILES: Set[str] = {
    ".DS_Store", "Thumbs.db", "desktop.ini",
}

PATH_SAFE_RE = re.compile(r"^[A-Za-z0-9_./-]+$")
LUCIDE_REF_RE = re.compile(r"\bassets/lucide/([A-Za-z0-9_-]+)\.svg\b")
LUCIDE_CDN_RE = re.compile(r"(?:https?:)?//[^\s'\"<>)]*lucide[^\s'\"<>)]*", re.IGNORECASE)
LUCIDE_PLACEHOLDER_RE = re.compile(
    r"<(?:i|span)\b[^>]*\bdata-lucide\s*=|\blucide\s*\.\s*createIcons\s*\(",
    re.IGNORECASE,
)
IFRAME_RE = re.compile(r"<iframe\b", re.IGNORECASE)
SCRIPT_SRC_RE = re.compile(r"<script\b[^>]*\bsrc\s*=\s*(['\"])([^'\"]+)\1", re.IGNORECASE)
INLINE_SCRIPT_RE = re.compile(r"<script\b([^>]*)>([\s\S]*?)</script\s*>", re.IGNORECASE)
LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
HREF_ATTR_RE = re.compile(r"\bhref\s*=\s*(['\"])([^'\"]+)\1", re.IGNORECASE)
TYPE_ATTR_RE = re.compile(r"\btype\s*=\s*(['\"])([^'\"]+)\1", re.IGNORECASE)
INLINE_HANDLER_RE = re.compile(r"\bon[a-z]+\s*=\s*(['\"])([\s\S]*?)\1", re.IGNORECASE)
TITLE_RE = re.compile(r"<title\b[^>]*>([\s\S]*?)</title>", re.IGNORECASE)
BROWSER_HW_WARN_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bgetUserMedia\s*\("), "Use Pocket.camera or Pocket.audio instead of navigator.mediaDevices.getUserMedia."),
    (re.compile(r"\bnew\s+MediaRecorder\b"), "Use Pocket.audio.record or Pocket.camera.recordVideo instead of MediaRecorder."),
    (re.compile(r"\bnavigator\s*\.\s*geolocation\b"), "Location access is unsupported in SparkBuild; ask the user to enter a location manually."),
    (re.compile(r"\bnew\s+Notification\s*\("), "Use Pocket.notify.schedule instead of browser Notification."),
]


def load_contract() -> Dict[str, Any]:
    """Load contract.json next to the skill if present, else use embedded defaults."""
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir.parent / "assets" / "contract.json",
        script_dir / "contract.json",
    ]
    for path in candidates:
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                merged = dict(DEFAULT_CONTRACT)
                merged.update(loaded)
                return merged
            except Exception:
                pass
    return dict(DEFAULT_CONTRACT)


DEFAULT_ICON_COLORS: List[Dict[str, str]] = [
    {"id": "red", "hex": "#E84B48"},
    {"id": "coral", "hex": "#F47B67"},
    {"id": "orange", "hex": "#EF8E32"},
    {"id": "yellow", "hex": "#E6B72E"},
    {"id": "lime", "hex": "#91AC36"},
    {"id": "green", "hex": "#3A9C65"},
    {"id": "mint", "hex": "#08AA7F"},
    {"id": "teal", "hex": "#299C9A"},
    {"id": "cyan", "hex": "#319EBF"},
    {"id": "sky", "hex": "#479FDA"},
    {"id": "blue", "hex": "#4073D5"},
    {"id": "indigo", "hex": "#5C5FCC"},
    {"id": "violet", "hex": "#8161CF"},
    {"id": "purple", "hex": "#A45DC2"},
    {"id": "pink", "hex": "#D65C9E"},
    {"id": "rose", "hex": "#CE667F"},
    {"id": "brown", "hex": "#99745D"},
    {"id": "gray", "hex": "#7E8792"},
]

DEFAULT_APP_ICON: Dict[str, str] = {"symbol": "house", "color": "mint"}

ICON_KEYWORD_RULES: List[Tuple[Tuple[str, ...], str, str]] = [
    (("diary", "journal", "日记", "手账", "随笔"), "book-open", "orange"),
    (("note", "memo", "笔记", "备忘"), "square-pen", "yellow"),
    (("water", "drink", "hydrat", "喝水", "饮水"), "droplet", "sky"),
    (("coffee", "cafe", "tea", "咖啡", "茶"), "coffee", "brown"),
    (("budget", "expense", "money", "finance", "ledger", "记账", "账本", "消费", "财务", "开销"), "wallet", "green"),
    (("habit", "streak", "todo", "task", "checklist", "打卡", "习惯", "待办", "清单"), "list-checks", "mint"),
    (("pomodoro", "timer", "countdown", "stopwatch", "番茄", "计时", "倒计时"), "timer", "coral"),
    (("alarm", "clock", "闹钟", "时钟"), "alarm-clock", "orange"),
    (("calendar", "schedule", "event", "日历", "日程"), "calendar", "blue"),
    (("calculator", "calc", "convert", "unit", "计算", "换算"), "calculator", "indigo"),
    (("camera", "photo", "gallery", "拍照", "相册", "摄影"), "camera", "violet"),
    (("voice", "audio", "record", "podcast", "录音", "语音"), "mic", "rose"),
    (("music", "song", "beat", "metronome", "音乐", "节拍"), "music", "pink"),
    (("workout", "fitness", "gym", "exercise", "健身", "锻炼"), "dumbbell", "red"),
    (("run", "walk", "step", "跑步", "步数"), "footprints", "green"),
    (("health", "med", "pill", "weight", "sleep", "健康", "服药", "吃药", "睡眠"), "heart-pulse", "rose"),
    (("recipe", "food", "cook", "meal", "diet", "食谱", "菜谱", "美食", "餐饮"), "utensils", "orange"),
    (("travel", "trip", "flight", "itinerary", "旅行", "行程", "出行"), "plane", "sky"),
    (("shop", "grocery", "cart", "buy", "购物", "采购", "买菜"), "shopping-cart", "teal"),
    (("study", "flashcard", "vocab", "word", "quiz", "learn", "学习", "单词", "背词", "闪卡", "复习"), "brain", "indigo"),
    (("weather", "forecast", "天气"), "cloud-sun", "sky"),
    (("qr", "barcode", "scan", "扫码", "二维码"), "qr-code", "teal"),
    (("game", "dice", "puzzle", "score", "游戏", "骰子", "计分"), "gamepad-2", "purple"),
    (("translate", "dictionary", "language", "翻译", "词典"), "globe", "blue"),
    (("ai", "assistant", "chat", "智能", "问答"), "sparkles", "violet"),
    (("book", "read", "library", "读书", "阅读", "书单"), "library-big", "brown"),
    (("pet", "cat", "dog", "宠物", "猫", "狗"), "paw-print", "coral"),
    (("plant", "garden", "flower", "植物", "养花", "浇花"), "leaf", "green"),
]

GENERIC_UI_ICONS: Set[str] = {
    "plus", "minus", "x", "check", "chevron-left", "chevron-right", "chevron-up", "chevron-down",
    "arrow-left", "arrow-right", "trash-2", "pencil", "pen-line", "search", "settings", "more-horizontal",
    "ellipsis", "rotate-ccw", "download", "upload", "share-2", "copy", "eye", "eye-off", "info",
}

CONTRACT = load_contract()
SOURCE_EXTENSIONS: Set[str] = set(CONTRACT["textExtensions"]) | set(CONTRACT["binaryExtensions"])
BINARY_EXTENSIONS: Set[str] = set(CONTRACT["binaryExtensions"])
DOC_ASSET_EXTENSIONS: Set[str] = set(CONTRACT["documentAssetExtensions"])
VALID_CAPABILITIES: Set[str] = set(CONTRACT["capabilities"])
FIELD_TYPES: Set[str] = set(CONTRACT["fieldTypes"])
SYSTEM_FIELDS: Set[str] = set(CONTRACT["systemFields"])
IDENTIFIER_RE = re.compile(CONTRACT["identifierPattern"])
ICON_COLORS_BY_ID: Dict[str, str] = {
    c["id"]: c["hex"]
    for c in (CONTRACT.get("iconColors") or DEFAULT_ICON_COLORS)
    if isinstance(c, dict) and isinstance(c.get("id"), str) and isinstance(c.get("hex"), str)
}
VALID_ICON_COLORS: Set[str] = set(ICON_COLORS_BY_ID.keys())
VALID_ICON_SYMBOLS: Set[str] = set(CONTRACT.get("iconSymbols") or [])


@dataclasses.dataclass
class ProjectFile:
    path: str
    data: bytes
    is_binary: bool = False
    text: Optional[str] = None

    @classmethod
    def from_bytes(cls, path: str, data: bytes) -> "ProjectFile":
        ext = Path(path).suffix.lstrip(".").lower()
        if ext in BINARY_EXTENSIONS:
            return cls(path=path, data=data, is_binary=True, text=None)
        try:
            decoded = data.decode("utf-8")
            return cls(path=path, data=data, is_binary=False, text=decoded)
        except UnicodeDecodeError:
            if ext in DOC_ASSET_EXTENSIONS:
                return cls(path=path, data=data, is_binary=True, text=None)
            raise ValueError(f"{path}: text source file is not valid UTF-8")

    @classmethod
    def from_text(cls, path: str, text: str) -> "ProjectFile":
        return cls(path=path, data=text.encode("utf-8"), is_binary=False, text=text)


@dataclasses.dataclass
class Issue:
    rule: str
    path: str
    message: str
    severity: str = "error"  # "error" or "warning"

    def to_dict(self) -> Dict[str, str]:
        return {
            "severity": self.severity,
            "rule": self.rule,
            "path": self.path,
            "message": self.message,
        }

    def format_line(self) -> str:
        prefix = "ERROR" if self.severity == "error" else "WARN "
        return f"[{prefix}] ({self.rule}) {self.path}: {self.message}"


# ---------------------------------------------------------------------------
# Path & Reference Normalization (mirrors AppSource.swift)
# ---------------------------------------------------------------------------

def normalize_path(raw: str) -> Optional[str]:
    path = raw.strip().replace("\\", "/")
    if path.startswith("./"):
        path = path[2:]
    if (
        not path
        or not PATH_SAFE_RE.match(path)
        or path.startswith("/")
        or path.startswith(".")
        or ".." in path
        or ":" in path
        or "//" in path
    ):
        return None
    parts = path.split("/")
    if any(part.startswith(".") or not part for part in parts):
        return None
    ext = Path(path).suffix.lstrip(".").lower()
    if ext not in SOURCE_EXTENSIONS:
        return None
    if path.lower() == "index.html":
        return "index.html"
    return path


def resolve_reference(raw: str, from_path: str) -> Optional[str]:
    clean = re.split(r"[?#]", raw, maxsplit=1)[0]
    if (
        not clean
        or clean.startswith("/")
        or ":" in clean
        or "%" in clean
        or "\\" in clean
    ):
        return None
    parts = from_path.split("/")[:-1]
    for part in clean.split("/"):
        if part == ".":
            continue
        if part == "..":
            if not parts:
                return None
            parts.pop()
        else:
            if not part:
                return None
            parts.append(part)
    return normalize_path("/".join(parts))


def is_remote_url(value: str) -> bool:
    lowered = value.strip().lower()
    return lowered.startswith("http://") or lowered.startswith("https://") or lowered.startswith("//")


def is_secure_remote_url(value: str) -> bool:
    return value.strip().lower().startswith("https://")


# ---------------------------------------------------------------------------
# Lucide Catalogue Discovery & Materialization (mirrors ProjectIconAssets.swift)
# ---------------------------------------------------------------------------

class LucideCatalogue:
    def __init__(self, version: str, license_text: str, icons: Dict[str, str], source_path: Path):
        self.version = version
        self.license_text = license_text
        self.icons = icons
        self.source_path = source_path

    def render_svg(self, name: str) -> str:
        svg = self.icons.get(name)
        if svg is None:
            raise KeyError(name)
        return f"<!-- Lucide v{self.version}\n{self.license_text}-->\n{svg}\n"

    def suggest(self, missing: str, limit: int = 5) -> List[str]:
        needle = missing.lower()
        exact_sub = [k for k in self.icons if needle in k or k in needle]
        if exact_sub:
            return sorted(exact_sub)[:limit]
        tokens = [t for t in re.split(r"[-_]+", needle) if t]
        scored: List[Tuple[int, str]] = []
        for name in self.icons:
            score = sum(1 for t in tokens if t in name)
            if score > 0:
                scored.append((-score, name))
        scored.sort()
        return [name for _, name in scored[:limit]]


def find_lucide_catalogue(explicit_path: Optional[str] = None) -> Optional[LucideCatalogue]:
    filename = CONTRACT["lucideResourceFile"]
    script_dir = Path(__file__).resolve().parent
    candidates: List[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))
    env_path = os.environ.get("SPARKBUILD_LUCIDE_JSON")
    if env_path:
        candidates.append(Path(env_path))
    candidates.extend([
        script_dir.parent / "assets" / filename,
        script_dir / filename,
        Path.cwd() / filename,
        Path.cwd() / "assets" / filename,
        # Common cloud sandbox upload directories
        Path("/mnt/data") / filename,
        Path("/mnt/user-data/uploads") / filename,
    ])
    for candidate in candidates:
        if candidate.is_file():
            try:
                raw = json.loads(candidate.read_text(encoding="utf-8"))
                if (
                    raw.get("library") == "lucide"
                    and isinstance(raw.get("icons"), dict)
                    and len(raw["icons"]) > 1000
                    and "Permission to use, copy, modify" in raw.get("license", "")
                ):
                    return LucideCatalogue(
                        version=str(raw["version"]),
                        license_text=str(raw["license"]),
                        icons=raw["icons"],
                        source_path=candidate,
                    )
            except Exception:
                continue
    return None


def find_lucide_references(files: Sequence[ProjectFile]) -> List[Tuple[str, str]]:
    refs: List[Tuple[str, str]] = []
    for f in files:
        ext = Path(f.path).suffix.lstrip(".").lower()
        if ext in {"html", "css", "js", "json"} and f.text is not None:
            for match in LUCIDE_REF_RE.finditer(f.text):
                refs.append((f.path, match.group(1)))
    return refs


def managed_lucide_names(files: Sequence[ProjectFile]) -> Set[str]:
    prefix = CONTRACT["lucideDir"]
    names: Set[str] = set()
    for f in files:
        if f.path.startswith(prefix) and f.path.endswith(".svg"):
            names.add(f.path[len(prefix):-4])
    return names


def has_incomplete_lucide_path(source: str) -> bool:
    mentions = source.count(CONTRACT["lucideDir"])
    matches = len(LUCIDE_REF_RE.findall(source))
    return mentions > matches


# ---------------------------------------------------------------------------
# JS Lexer & Native Capability Detection (mirrors ProjectBrowserExport.swift)
# ---------------------------------------------------------------------------

def extract_inline_scripts(html: str) -> List[str]:
    blocks: List[str] = []
    for match in INLINE_SCRIPT_RE.finditer(html):
        attrs = match.group(1)
        body = match.group(2)
        if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE):
            continue
        type_match = TYPE_ATTR_RE.search(attrs)
        if type_match:
            script_type = type_match.group(2).strip().lower()
            if script_type not in {"text/javascript", "application/javascript", "module", ""}:
                continue
        blocks.append(body)
    return blocks


def tokenize_js(source: str) -> List[str]:
    """Lex JS tokens while skipping comments/strings/regexes, keeping template ${...} expressions."""
    tokens: List[str] = []
    n = len(source)
    idx = 0

    def is_word(ch: str) -> bool:
        return ch.isalnum() or ch in {"_", "$"}

    def read_quoted(quote: str) -> str:
        nonlocal idx
        idx += 1
        out: List[str] = []
        while idx < n:
            ch = source[idx]
            idx += 1
            if ch == quote:
                break
            if ch == "\\" and idx < n:
                out.append(source[idx])
                idx += 1
            else:
                out.append(ch)
        return "'" + "".join(out)

    regex_prev = {
        "=", "(", "[", "{", ",", ":", ";", "!", "?", "&&", "||", "=>",
        "return", "throw", "case", "yield",
    }

    def scan(template_expr: bool = False, depth: int = 0) -> None:
        nonlocal idx
        if depth >= 128:
            return
        braces = 0
        while idx < n:
            ch = source[idx]
            nxt = source[idx + 1] if idx + 1 < n else " "
            if ch.isspace():
                idx += 1
                continue
            if ch == "/" and nxt == "/":
                idx += 2
                while idx < n and source[idx] not in "\n\r":
                    idx += 1
                continue
            if ch == "/" and nxt == "*":
                idx += 2
                while idx + 1 < n and not (source[idx] == "*" and source[idx + 1] == "/"):
                    idx += 1
                idx = min(n, idx + 2)
                continue
            if ch in {'"', "'"}:
                tokens.append(read_quoted(ch))
                continue
            if ch == "`":
                idx += 1
                while idx < n:
                    if source[idx] == "\\":
                        idx = min(n, idx + 2)
                    elif source[idx] == "`":
                        idx += 1
                        break
                    elif source[idx] == "$" and idx + 1 < n and source[idx + 1] == "{":
                        idx += 2
                        tokens.append("(")
                        scan(True, depth + 1)
                        tokens.append(")")
                    else:
                        idx += 1
                tokens.append("'template")
                continue
            if ch == "/":
                prev = tokens[-1] if tokens else None
                if prev is None or prev in regex_prev:
                    idx += 1
                    in_class = False
                    while idx < n:
                        cur = source[idx]
                        idx += 1
                        if cur == "\\":
                            idx = min(n, idx + 1)
                        elif cur == "[":
                            in_class = True
                        elif cur == "]":
                            in_class = False
                        elif cur == "/" and not in_class:
                            break
                    while idx < n and source[idx].isalpha():
                        idx += 1
                    tokens.append("'regex")
                    continue
            if is_word(ch):
                start = idx
                idx += 1
                while idx < n and is_word(source[idx]):
                    idx += 1
                tokens.append(source[start:idx])
                continue
            if template_expr and ch == "}":
                idx += 1
                if braces == 0:
                    return
                braces -= 1
                tokens.append("}")
                continue
            if ch == "{":
                braces += 1
            pair = ch + nxt
            if pair in {"?.", "&&", "||", "=>"}:
                tokens.append(pair)
                idx += 2
            else:
                tokens.append(ch)
                idx += 1

    scan()
    return tokens


def detect_capabilities(files: Sequence[ProjectFile]) -> List[str]:
    """Detect PocketCapability IDs referenced by project JS, inline scripts, and HTML handlers."""
    needs: Set[str] = set()
    code_chunks: List[str] = []
    for f in files:
        if f.text is None:
            continue
        if f.path.endswith(".js"):
            code_chunks.append(f.text)
        elif f.path.endswith(".html"):
            code_chunks.extend(extract_inline_scripts(f.text))
            for m in INLINE_HANDLER_RE.finditer(f.text):
                code_chunks.append(m.group(2))

    for source in code_chunks:
        tokens = tokenize_js(source)
        tlen = len(tokens)

        def prop_after(i: int) -> Optional[Tuple[str, int, bool]]:
            nxt = i + 1
            if nxt >= tlen:
                return None
            if tokens[nxt] == ".":
                nxt += 1
                if nxt >= tlen:
                    return None
                return (tokens[nxt], nxt, False)
            if tokens[nxt] == "?.":
                nxt += 1
                if nxt >= tlen:
                    return None
                if tokens[nxt] == "[":
                    if nxt + 2 < tlen and tokens[nxt + 1].startswith("'") and tokens[nxt + 2] == "]":
                        return (tokens[nxt + 1][1:], nxt + 2, False)
                    return ("", nxt, True)
                return (tokens[nxt], nxt, False)
            if tokens[nxt] == "[":
                if nxt + 2 < tlen and tokens[nxt + 1].startswith("'") and tokens[nxt + 2] == "]":
                    return (tokens[nxt + 1][1:], nxt + 2, False)
                return ("", nxt, True)
            return None

        camera_aliases: Set[str] = set()

        def inspect_camera(end_idx: int, expr_start: int) -> None:
            member = prop_after(end_idx)
            if member is not None:
                if not member[2] and member[0] == "recordVideo":
                    needs.add("microphone")
                return
            if expr_start >= 2 and tokens[expr_start - 1] == "=":
                if tokens[expr_start - 2] == "}":
                    cur = expr_start - 3
                    while cur >= 0 and tokens[cur] != "{":
                        if (cur == 0 or tokens[cur - 1] != ":") and tokens[cur] == "recordVideo":
                            needs.add("microphone")
                        cur -= 1
                else:
                    cand = tokens[expr_start - 2]
                    if cand and (cand[0].isalpha() or cand[0] in {"_", "$"}):
                        camera_aliases.add(cand)

        def access_at(i: int) -> bool:
            member = prop_after(i)
            if member is None:
                return False
            name, end_idx, dynamic = member
            if dynamic:
                return True
            cap = CAPABILITY_MODULES.get(name)
            if cap:
                needs.add(cap)
            if name == "camera":
                start = i - 2 if (i >= 2 and tokens[i - 1] == "." and tokens[i - 2] == "window") else i
                inspect_camera(end_idx, start)
            return True

        for i, tok in enumerate(tokens):
            if tok != "Pocket":
                continue
            if access_at(i):
                continue
            start = i - 2 if (i >= 2 and tokens[i - 1] == "." and tokens[i - 2] == "window") else i
            if start <= 0 or tokens[start - 1] != "=":
                continue
            if start >= 2 and tokens[start - 2] == "}":
                cur = start - 3
                while cur >= 0 and tokens[cur] != "{":
                    if cur == 0 or tokens[cur - 1] != ":":
                        cap = CAPABILITY_MODULES.get(tokens[cur])
                        if cap:
                            needs.add(cap)
                            if tokens[cur] == "camera":
                                binding = (
                                    tokens[cur + 2]
                                    if (cur + 2 < start - 2 and tokens[cur + 1] == ":")
                                    else tokens[cur]
                                )
                                camera_aliases.add(binding)
                    cur -= 1
            elif start >= 2 and (i + 1 == tlen or tokens[i + 1] in {";", ",", ")"}):
                alias = tokens[start - 2]
                for use_idx, use_tok in enumerate(tokens):
                    if use_tok == alias:
                        access_at(use_idx)

        for alias in camera_aliases:
            for use_idx, use_tok in enumerate(tokens):
                if use_tok == alias:
                    member = prop_after(use_idx)
                    if member is not None and not member[2] and member[0] == "recordVideo":
                        needs.add("microphone")

    # Live dictation also records from the microphone (mirrors ProjectBrowserExport.swift)
    if "speech" in needs:
        needs.add("microphone")

    return sorted(c for c in needs if c in VALID_CAPABILITIES)


# ---------------------------------------------------------------------------
# Data Schema Validator (mirrors ProjectDataSchema in ProjectPackage.swift)
# ---------------------------------------------------------------------------

def is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def is_strict_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)


def validate_field_value(value: Any, field: Dict[str, Any], path: str) -> Optional[str]:
    ftype = field.get("type")
    required = field.get("required") is True
    max_len = field.get("maxLength")
    max_items = field.get("maxItems")
    minimum = field.get("minimum")

    if value is None:
        if not required:
            return None
        return f"{path}: default cannot be null when required is true"

    if ftype == "string":
        if not isinstance(value, str):
            return f"{path}: expected string default"
        if is_strict_int(max_len) and len(value) > max_len:
            return f"{path}: string length {len(value)} exceeds maxLength {max_len}"
        return None
    if ftype == "mediaRef":
        if not isinstance(value, str):
            return f"{path}: mediaRef default must be null or omitted"
        try:
            uuid.UUID(value)
        except Exception:
            return f"{path}: mediaRef value must be a valid UUID"
        return None
    if ftype == "number":
        if not is_strict_number(value):
            return f"{path}: expected finite number default"
        if is_strict_number(minimum) and value < minimum:
            return f"{path}: number {value} is below minimum {minimum}"
        return None
    if ftype == "boolean":
        if not isinstance(value, bool):
            return f"{path}: expected boolean default"
        return None
    if ftype == "stringArray":
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            return f"{path}: expected array of strings"
        if is_strict_int(max_items) and len(value) > max_items:
            return f"{path}: array length {len(value)} exceeds maxItems {max_items}"
        if is_strict_int(max_len) and any(len(v) > max_len for v in value):
            return f"{path}: element exceeds maxLength {max_len}"
        return None
    return f"{path}: unsupported field type {ftype!r}"


def validate_data_schema(text: str, schema_path: str) -> Tuple[Optional[int], List[Issue]]:
    issues: List[Issue] = []
    try:
        obj = json.loads(text)
    except Exception as exc:
        issues.append(Issue("jsonSyntax", schema_path, f"Invalid JSON in schema: {exc}"))
        return None, issues

    if not isinstance(obj, dict):
        issues.append(Issue("schemaVersion", schema_path, "Schema root must be a JSON object."))
        return None, issues

    version = obj.get("version")
    if not is_strict_int(version) or version <= 0:
        issues.append(Issue("schemaVersion", f"{schema_path}:version", f"Schema version must be a positive integer (got {version!r})."))
        version = None

    entities = obj.get("entities")
    if not isinstance(entities, dict):
        issues.append(Issue("identifier", f"{schema_path}:entities", "Schema must contain an 'entities' object."))
        return version, issues

    for entity_name, entity in entities.items():
        if not isinstance(entity_name, str) or not IDENTIFIER_RE.match(entity_name):
            issues.append(Issue("identifier", f"{schema_path}:{entity_name}", f"Entity name '{entity_name}' must match {CONTRACT['identifierPattern']}."))
        if not isinstance(entity, dict) or not isinstance(entity.get("fields"), dict):
            issues.append(Issue("fieldType", f"{schema_path}:{entity_name}", "Entity must have a 'fields' object."))
            continue
        fields: Dict[str, Any] = entity["fields"]
        for field_name, field in fields.items():
            fpath = f"{schema_path}:{entity_name}.{field_name}"
            if not isinstance(field_name, str) or not IDENTIFIER_RE.match(field_name) or field_name in SYSTEM_FIELDS:
                issues.append(Issue("identifier", fpath, f"Invalid or reserved field name '{field_name}' (system fields: {', '.join(sorted(SYSTEM_FIELDS))})."))
            if not isinstance(field, dict):
                issues.append(Issue("fieldType", fpath, "Field definition must be an object."))
                continue
            ftype = field.get("type")
            if ftype not in FIELD_TYPES:
                issues.append(Issue("fieldType", f"{fpath}.type", f"Unsupported field type {ftype!r}; allowed: {', '.join(CONTRACT['fieldTypes'])}."))
            if "required" in field and field["required"] is not None and not isinstance(field["required"], bool):
                issues.append(Issue("fieldValue", f"{fpath}.required", "'required' must be a boolean."))
            if "maxLength" in field and field["maxLength"] is not None:
                if not is_strict_int(field["maxLength"]) or field["maxLength"] <= 0:
                    issues.append(Issue("fieldLength", f"{fpath}.maxLength", "'maxLength' must be a positive integer."))
            if "maxItems" in field and field["maxItems"] is not None:
                if not is_strict_int(field["maxItems"]) or field["maxItems"] <= 0:
                    issues.append(Issue("fieldItems", f"{fpath}.maxItems", "'maxItems' must be a positive integer."))
            if "minimum" in field and field["minimum"] is not None:
                if not is_strict_number(field["minimum"]):
                    issues.append(Issue("minimum", f"{fpath}.minimum", "'minimum' must be a finite number."))
            if "default" in field:
                if ftype == "mediaRef" and field["default"] is not None:
                    issues.append(Issue("mediaDefault", f"{fpath}.default", "A mediaRef default may only be null or omitted."))
                elif ftype in FIELD_TYPES:
                    err = validate_field_value(field["default"], field, f"{fpath}.default")
                    if err:
                        issues.append(Issue("fieldValue", f"{fpath}.default", err))

        indexes = entity.get("indexes")
        if indexes is not None:
            if not isinstance(indexes, list):
                issues.append(Issue("indexes", f"{schema_path}:{entity_name}.indexes", "'indexes' must be an array."))
            else:
                for idx_i, idx_obj in enumerate(indexes):
                    ipath = f"{schema_path}:{entity_name}.indexes[{idx_i}]"
                    if not isinstance(idx_obj, dict):
                        issues.append(Issue("indexes", ipath, "Index entry must be an object."))
                        continue
                    idx_fields = idx_obj.get("fields")
                    idx_order = idx_obj.get("order")
                    if not isinstance(idx_fields, list) or not idx_fields or not all(
                        isinstance(fn, str) and (fn in fields or fn in SYSTEM_FIELDS) for fn in idx_fields
                    ):
                        issues.append(Issue("indexes", ipath, f"Index fields {idx_fields!r} must name defined fields or system fields."))
                    if idx_order is not None and idx_order not in {"asc", "desc"}:
                        issues.append(Issue("indexes", ipath, f"Index order must be 'asc' or 'desc' (got {idx_order!r})."))

    return version, issues


# ---------------------------------------------------------------------------
# JS Syntax Check (mirrors JSContext Function() check in AppSource.swift)
# ---------------------------------------------------------------------------

def check_js_syntax(files: Sequence[ProjectFile]) -> Tuple[List[Issue], Optional[str]]:
    executables: List[Tuple[str, str]] = []
    for f in files:
        if f.text is None:
            continue
        if f.path.endswith(".js"):
            executables.append((f.path, f.text))
        elif f.path.endswith(".html"):
            for i, body in enumerate(extract_inline_scripts(f.text), start=1):
                executables.append((f"{f.path}#script-{i}", body))

    if not executables:
        return [], None

    node_bin = shutil.which("node")
    if node_bin:
        checker = (
            "const fs=require('fs');"
            "const items=JSON.parse(fs.readFileSync(0,'utf8'));"
            "const errs=[];"
            "for(const [p,code] of items){"
            "  try{ new Function(code); }catch(e){ errs.push([p, String(e && e.message || e)]); }"
            "}"
            "process.stdout.write(JSON.stringify(errs));"
        )
        proc = subprocess.run(
            [node_bin, "-e", checker],
            input=json.dumps(executables).encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode == 0:
            try:
                errs = json.loads(proc.stdout.decode("utf-8"))
                return [Issue("scriptSyntax", p, msg) for p, msg in errs], "node"
            except Exception:
                pass

    jsc_bin = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"
    if os.path.isfile(jsc_bin) and os.access(jsc_bin, os.X_OK):
        issues: List[Issue] = []
        for path, code in executables:
            wrapper = f"try {{ new Function({json.dumps(code)}); }} catch (e) {{ print(String(e)); quit(1); }}"
            proc = subprocess.run(
                [jsc_bin, "-e", wrapper],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            if proc.returncode != 0:
                msg = (proc.stdout or proc.stderr).decode("utf-8", errors="replace").strip() or "JavaScript syntax error"
                issues.append(Issue("scriptSyntax", path, msg))
        return issues, "jsc"

    return [], None


# ---------------------------------------------------------------------------
# Full Project Validator (mirrors RuntimeRules + ProjectManifest + HTMLReview)
# ---------------------------------------------------------------------------

def validate_project(
    files: Sequence[ProjectFile],
    lucide_catalogue: Optional[LucideCatalogue] = None,
    require_lucide_files: bool = True,
    fail_on_deprecated: bool = True,
) -> Tuple[List[Issue], Optional[str]]:
    issues: List[Issue] = []

    if not files:
        issues.append(Issue("sources", "project", "Project contains no source files."))
        return issues, None

    # 1. Source path, binary placement, reserved paths, duplicates, entry file
    seen_lower: Set[str] = set()
    by_path: Dict[str, ProjectFile] = {}
    for f in files:
        ext = Path(f.path).suffix.lstrip(".").lower()
        norm = normalize_path(f.path)
        if norm != f.path:
            issues.append(Issue(
                "sourcePath",
                f.path,
                "Path must use safe ASCII characters (A-Z, a-z, 0-9, _, -, ., /), no hidden segments, and an allowed extension.",
            ))
        if (ext in BINARY_EXTENSIONS and not f.is_binary) or (
            f.is_binary and (not f.path.startswith("assets/") or ext not in (BINARY_EXTENSIONS | DOC_ASSET_EXTENSIONS) or len(f.data) == 0)
        ):
            issues.append(Issue("sourcePath", f.path, "Binary assets must be non-empty and placed inside assets/."))
        lower = f.path.lower()
        if lower.startswith(CONTRACT["browserRuntimeDir"]) or lower == CONTRACT["infoPath"]:
            issues.append(Issue("reservedPaths", f.path, "pocket-runtime/ and pocket.info.json are host-reserved and cannot be included as authored sources."))
        if lower in seen_lower:
            issues.append(Issue("sources", f.path, "Duplicate path ignoring case."))
        else:
            seen_lower.add(lower)
            by_path[f.path] = f

    entry_path = CONTRACT["entry"]
    if entry_path not in by_path:
        issues.append(Issue("sources", entry_path, "Missing required entry file index.html."))

    # 2. JSON syntax for every .json file
    for f in files:
        if f.path.endswith(".json") and f.text is not None:
            try:
                json.loads(f.text)
            except Exception as exc:
                issues.append(Issue("jsonSyntax", f.path, f"Invalid JSON: {exc}"))

    # 3. Manifest (pocket.json) validation
    manifest_path = CONTRACT["manifestPath"]
    manifest_file = by_path.get(manifest_path)
    if manifest_file is None or manifest_file.text is None:
        issues.append(Issue("manifest", manifest_path, "Missing required pocket.json manifest at project root."))
    else:
        try:
            manifest = json.loads(manifest_file.text)
        except Exception as exc:
            manifest = None
            issues.append(Issue("manifest", manifest_path, f"Unreadable pocket.json: {exc}"))

        if isinstance(manifest, dict):
            fmt = manifest.get("format")
            fmt_ver = manifest.get("formatVersion")
            app_obj = manifest.get("app")
            runtime_obj = manifest.get("runtime")
            caps_obj = manifest.get("capabilities")

            app_name = app_obj.get("name") if isinstance(app_obj, dict) else None
            app_desc = app_obj.get("description") if isinstance(app_obj, dict) else None
            rt_entry = runtime_obj.get("entry") if isinstance(runtime_obj, dict) else None
            rt_sdk = runtime_obj.get("sdkVersion") if isinstance(runtime_obj, dict) else None
            rt_zoom = runtime_obj.get("allowsPageZoom") if isinstance(runtime_obj, dict) else None

            if (
                fmt != CONTRACT["format"]
                or not is_strict_int(fmt_ver) or fmt_ver != CONTRACT["formatVersion"]
                or not is_strict_int(rt_sdk) or rt_sdk != CONTRACT["sdkVersion"]
                or rt_entry != entry_path
                or not isinstance(app_name, str) or not app_name.strip()
                or not isinstance(app_desc, str)
            ):
                issues.append(Issue(
                    "manifest",
                    manifest_path,
                    f"Manifest must use format='{CONTRACT['format']}', formatVersion={CONTRACT['formatVersion']}, "
                    f"runtime.sdkVersion={CONTRACT['sdkVersion']}, runtime.entry='{entry_path}', "
                    "non-empty app.name, and string app.description.",
                ))

            if rt_zoom is not None and not isinstance(rt_zoom, bool):
                issues.append(Issue("manifest", f"{manifest_path}:runtime.allowsPageZoom", "allowsPageZoom must be a boolean if set."))

            app_icon = app_obj.get("icon") if isinstance(app_obj, dict) else None
            if app_icon is None:
                issues.append(Issue(
                    "appIcon",
                    f"{manifest_path}:app.icon",
                    "app.icon is omitted; set {\"symbol\": \"<official-icon>\", \"color\": \"<official-color>\"} "
                    "to match mobile SparkBuild launcher icons (pack will auto-pick one if left unset).",
                    severity="warning",
                ))
            elif not isinstance(app_icon, dict):
                issues.append(Issue("appIcon", f"{manifest_path}:app.icon", "app.icon must be an object with 'symbol' and 'color'."))
            else:
                sym = app_icon.get("symbol")
                col = app_icon.get("color")
                if not isinstance(sym, str) or not sym.strip():
                    issues.append(Issue("appIcon", f"{manifest_path}:app.icon.symbol", "app.icon.symbol must be a non-empty official catalog symbol name."))
                else:
                    if VALID_ICON_SYMBOLS and sym not in VALID_ICON_SYMBOLS:
                        hint = suggest_from_set(sym, VALID_ICON_SYMBOLS)
                        hint_txt = f" Similar catalog symbols: {', '.join(hint)}." if hint else ""
                        issues.append(Issue(
                            "appIcon",
                            f"{manifest_path}:app.icon.symbol",
                            f"'{sym}' is not in SparkBuild's 257 official launcher icon symbols.{hint_txt}",
                        ))
                    elif not VALID_ICON_SYMBOLS and lucide_catalogue and sym not in lucide_catalogue.icons:
                        hint = lucide_catalogue.suggest(sym)
                        hint_txt = f" Similar icons: {', '.join(hint)}." if hint else ""
                        issues.append(Issue("appIcon", f"{manifest_path}:app.icon.symbol", f"Unknown icon symbol '{sym}'.{hint_txt}"))
                if not isinstance(col, str) or col not in VALID_ICON_COLORS:
                    issues.append(Issue(
                        "appIcon",
                        f"{manifest_path}:app.icon.color",
                        f"app.icon.color must be one of the 18 official colors: {', '.join(sorted(VALID_ICON_COLORS))}.",
                    ))

            if not isinstance(caps_obj, dict) or not isinstance(caps_obj.get("required"), list) or not isinstance(caps_obj.get("optional"), list):
                issues.append(Issue("capabilities", f"{manifest_path}:capabilities", "capabilities must have 'required' and 'optional' string arrays."))
            else:
                declared = list(caps_obj["required"]) + list(caps_obj["optional"])
                if not all(isinstance(c, str) for c in declared):
                    issues.append(Issue("capabilities", f"{manifest_path}:capabilities", "All capability entries must be strings."))
                else:
                    if len(set(declared)) != len(declared):
                        issues.append(Issue("capabilities", f"{manifest_path}:capabilities", f"Duplicate capabilities declared: {declared}"))
                    unknown = [c for c in declared if c not in VALID_CAPABILITIES]
                    if unknown:
                        issues.append(Issue(
                            "capabilities",
                            f"{manifest_path}:capabilities",
                            f"Unsupported capability ID(s): {', '.join(unknown)}. Allowed: {', '.join(sorted(VALID_CAPABILITIES))}. "
                            "(Note: data, media, haptics, ocr, share, open, screen, print, translate, vision need no capability entry.)",
                        ))

            data_def = manifest.get("data")
            if data_def is not None:
                if not isinstance(data_def, dict):
                    issues.append(Issue("schemaVersion", f"{manifest_path}:data", "'data' must be an object with 'schema' and 'version'."))
                else:
                    schema_ref = data_def.get("schema")
                    data_ver = data_def.get("version")
                    if not isinstance(schema_ref, str) or normalize_path(schema_ref) != schema_ref or not schema_ref.endswith(".json"):
                        issues.append(Issue("resources", str(schema_ref), "data.schema must be a safe relative .json path."))
                    elif schema_ref not in by_path:
                        issues.append(Issue("resources", schema_ref, "Referenced data schema file does not exist (check exact casing)."))
                    if not is_strict_int(data_ver) or data_ver <= 0:
                        issues.append(Issue("schemaVersion", str(schema_ref), f"data.version must be a positive integer (got {data_ver!r})."))
                    if isinstance(schema_ref, str) and schema_ref in by_path and by_path[schema_ref].text is not None:
                        schema_ver, schema_issues = validate_data_schema(by_path[schema_ref].text or "", schema_ref)
                        issues.extend(schema_issues)
                        if schema_ver is not None and is_strict_int(data_ver) and schema_ver != data_ver:
                            issues.append(Issue("schemaVersion", schema_ref, f"manifest data.version ({data_ver}) != schema version ({schema_ver})."))
        elif manifest is not None:
            issues.append(Issue("manifest", manifest_path, "pocket.json root must be a JSON object."))

    # 4. Entry HTML document checks
    entry_file = by_path.get(entry_path)
    if entry_file is not None and entry_file.text is not None:
        lowered = entry_file.text.lower()
        if "<html" not in lowered or "<body" not in lowered or "</html>" not in lowered:
            issues.append(Issue("entryDocument", entry_path, "index.html must contain <html>, <body>, and </html>."))
        if "<!doctype html" not in lowered:
            issues.append(Issue("entryDocument", entry_path, "index.html must start with <!DOCTYPE html>."))
        if "<head" not in lowered or "</head>" not in lowered or "</body>" not in lowered:
            issues.append(Issue("entryDocument", entry_path, "index.html must include <head>...</head> and </body>."))
        if "viewport" not in lowered:
            issues.append(Issue("entryDocument", entry_path, 'index.html must include a <meta name="viewport" ...> tag.'))

    # 5. Script mode, iframes, local/remote resource references
    for f in files:
        if f.text is None:
            continue
        lowered = f.text.lower()
        if 'type="module"' in lowered or "type='module'" in lowered:
            issues.append(Issue("scriptMode", f.path, 'ES module scripts (<script type="module">) are unsupported; use classic scripts.'))
        if f.path.endswith(".html"):
            if IFRAME_RE.search(f.text):
                issues.append(Issue("embeddedFrames", f.path, "<iframe> elements are unsupported in SparkBuild HTML."))
            for m in SCRIPT_SRC_RE.finditer(f.text):
                src = m.group(2).strip()
                if is_remote_url(src):
                    if not is_secure_remote_url(src):
                        issues.append(Issue("insecureResources", f.path, f"Remote script must use https:// (got {src})."))
                else:
                    resolved = resolve_reference(src, f.path)
                    if not resolved or not resolved.endswith(".js"):
                        issues.append(Issue("resources", f.path, f"Invalid local script src: {src}"))
                    elif resolved not in by_path:
                        issues.append(Issue("resources", f.path, f"Missing script file referenced by src='{src}' (resolved: {resolved})."))
            for tag_match in LINK_TAG_RE.finditer(f.text):
                tag = tag_match.group(0)
                href_match = HREF_ATTR_RE.search(tag)
                if not href_match:
                    continue
                href = href_match.group(2).strip()
                if "stylesheet" not in tag.lower() and not href.lower().endswith(".css"):
                    continue
                if is_remote_url(href):
                    if not is_secure_remote_url(href):
                        issues.append(Issue("insecureResources", f.path, f"Remote stylesheet must use https:// (got {href})."))
                else:
                    resolved = resolve_reference(href, f.path)
                    if not resolved or not resolved.endswith(".css") or resolved not in by_path:
                        issues.append(Issue("resources", f.path, f"Missing or invalid stylesheet href='{href}'."))

    # 6. Lucide icon rules (mirrors ProjectIconAssets.issues)
    lucide_refs = find_lucide_references(files)
    all_lucide_names = sorted({name for _, name in lucide_refs} | managed_lucide_names(files))
    for f in files:
        ext = Path(f.path).suffix.lstrip(".").lower()
        if ext in {"html", "css", "js"} and f.text is not None:
            if has_incomplete_lucide_path(f.text):
                issues.append(Issue(
                    "lucide",
                    f.path,
                    "Every assets/lucide/<name>.svg path must appear as a complete literal (no concatenation or template interpolation).",
                ))
            if LUCIDE_CDN_RE.search(f.text):
                issues.append(Issue("lucide", f.path, "Lucide CDN URLs are forbidden; use local assets/lucide/<name>.svg."))
            if LUCIDE_PLACEHOLDER_RE.search(f.text):
                issues.append(Issue("lucide", f.path, "data-lucide attributes and lucide.createIcons() are forbidden; use local assets/lucide/<name>.svg."))

    for icon_name in all_lucide_names:
        icon_path = f"{CONTRACT['lucideDir']}{icon_name}.svg"
        if lucide_catalogue is not None:
            if icon_name not in lucide_catalogue.icons:
                suggestions = lucide_catalogue.suggest(icon_name)
                hint = f" Similar icons: {', '.join(suggestions)}." if suggestions else ""
                issues.append(Issue("lucide", icon_path, f"Unknown Lucide v{lucide_catalogue.version} icon name '{icon_name}'.{hint}"))
            elif require_lucide_files:
                expected = lucide_catalogue.render_svg(icon_name)
                existing = by_path.get(icon_path)
                if existing is None or existing.text != expected:
                    issues.append(Issue(
                        "lucide",
                        icon_path,
                        "Official Lucide SVG file is missing or does not match official ISC-licensed SVG. Run 'sparkbuild_pack.py pack' to materialize it automatically.",
                    ))
        elif require_lucide_files and icon_path not in by_path:
            issues.append(Issue(
                "lucide",
                icon_path,
                "Referenced Lucide SVG is missing and PocketLucideIcons-v0.525.0.json was not found. Supply --lucide-json or use inline <svg>.",
            ))

    # 7. Deprecated APIs and browser-only hardware API warnings
    for f in files:
        if f.text is None or not (f.path.endswith(".js") or f.path.endswith(".html")):
            continue
        for dep in CONTRACT["deprecations"]:
            if dep["api"] in f.text:
                issues.append(Issue(
                    "deprecatedAPI",
                    f.path,
                    f"{dep['api']} is deprecated/removed in SparkBuild; use {dep['replacement']}.",
                    severity="error" if fail_on_deprecated else "warning",
                ))
        for pattern, hint in BROWSER_HW_WARN_PATTERNS:
            if pattern.search(f.text):
                issues.append(Issue("browserHardwareAPI", f.path, hint, severity="warning"))

    # 8. JS syntax check
    js_issues, js_engine = check_js_syntax(files)
    issues.extend(js_issues)

    return issues, js_engine


# ---------------------------------------------------------------------------
# Workspace Loader, Auto-Manifest, Auto-Lucide, and Strict ZIP Writer
# ---------------------------------------------------------------------------

def scan_project_directory(root: Path, include_reserved: bool = False) -> Tuple[List[ProjectFile], List[Issue]]:
    files: List[ProjectFile] = []
    issues: List[Issue] = []
    root = root.resolve()

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        # Prune ignored & hidden directories in-place
        kept_dirs: List[str] = []
        for d in sorted(dirnames):
            if d in IGNORED_DIRS or d.startswith("."):
                continue
            if not include_reserved and rel_dir == Path(".") and d.lower() == "pocket-runtime":
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            if fname in IGNORED_FILES or fname.startswith("."):
                continue
            if fname.lower().endswith(".zip") and rel_dir == Path("."):
                continue
            full = Path(dirpath) / fname
            if full.is_symlink():
                issues.append(Issue("sourcePath", str(rel_dir / fname), "Symlinks are not allowed in SparkBuild projects."))
                continue
            rel_posix = (rel_dir / fname).as_posix()
            if rel_posix.startswith("./"):
                rel_posix = rel_posix[2:]
            if not include_reserved and rel_posix.lower() == CONTRACT["infoPath"]:
                continue
            try:
                files.append(ProjectFile.from_bytes(rel_posix, full.read_bytes()))
            except ValueError as exc:
                issues.append(Issue("sourcePath", rel_posix, str(exc)))

    files.sort(key=lambda item: item.path)
    return files, issues


def infer_title_from_html(files: Sequence[ProjectFile]) -> str:
    for f in files:
        if f.path == "index.html" and f.text:
            m = TITLE_RE.search(f.text)
            if m:
                title = re.sub(r"\s+", " ", m.group(1)).strip()
                if title:
                    return title
    return "Mini App"


def suggest_from_set(missing: str, candidates: Set[str], limit: int = 5) -> List[str]:
    needle = missing.lower()
    exact_sub = [k for k in candidates if needle in k or k in needle]
    if exact_sub:
        return sorted(exact_sub)[:limit]
    tokens = [t for t in re.split(r"[-_]+", needle) if t]
    scored: List[Tuple[int, str]] = []
    for name in candidates:
        score = sum(1 for t in tokens if t in name)
        if score > 0:
            scored.append((-score, name))
    scored.sort()
    return [name for _, name in scored[:limit]]


def is_valid_app_icon(icon: Any) -> bool:
    if not isinstance(icon, dict):
        return False
    sym = icon.get("symbol")
    col = icon.get("color")
    if not isinstance(sym, str) or not sym.strip() or not isinstance(col, str) or col not in VALID_ICON_COLORS:
        return False
    if VALID_ICON_SYMBOLS and sym not in VALID_ICON_SYMBOLS:
        return False
    return True


def infer_app_icon(
    files: Sequence[ProjectFile],
    app_name: str = "",
    app_description: str = "",
    capabilities: Optional[Sequence[str]] = None,
) -> Dict[str, str]:
    """Choose a fitting official SparkBuild launcher icon (symbol + color) when app.icon is unset."""
    haystack = f"{app_name} {app_description}".lower()
    for keywords, sym, col in ICON_KEYWORD_RULES:
        if any(kw in haystack for kw in keywords):
            if (not VALID_ICON_SYMBOLS or sym in VALID_ICON_SYMBOLS) and col in VALID_ICON_COLORS:
                return {"symbol": sym, "color": col}

    # Check non-generic Lucide icons already referenced in the project
    palette_cycle = ["mint", "orange", "blue", "violet", "coral", "teal", "indigo", "green"]
    refs = find_lucide_references(files)
    for _, name in refs:
        if name in GENERIC_UI_ICONS:
            continue
        if not VALID_ICON_SYMBOLS or name in VALID_ICON_SYMBOLS:
            color = palette_cycle[sum(ord(ch) for ch in (app_name or name)) % len(palette_cycle)]
            return {"symbol": name, "color": color}

    # Capability hints
    caps = set(capabilities or [])
    if "camera" in caps:
        return {"symbol": "camera", "color": "violet"}
    if "microphone" in caps or "speech" in caps:
        return {"symbol": "mic", "color": "rose"}
    if "alarms" in caps or "notify" in caps:
        return {"symbol": "bell", "color": "orange"}
    if "calendar" in caps:
        return {"symbol": "calendar", "color": "blue"}
    if "ai" in caps:
        return {"symbol": "sparkles", "color": "violet"}

    return dict(DEFAULT_APP_ICON)


def compute_ios_source_revision(files: Sequence[ProjectFile]) -> str:
    """
    Compute the byte-exact SHA-256 matching SparkBuild iOS's ProjectHash.revision(_ files: [SourceFile]):
      JSONEncoder(outputFormatting: [.sortedKeys]).encode(files.sorted { $0.path < $1.path })
    Note: Swift JSONEncoder escapes '/' as '\\/' by default and omits nil optional fields.
    """
    payload: List[Dict[str, Any]] = []
    for f in sorted(files, key=lambda item: item.path):
        if f.is_binary:
            payload.append({
                "binaryData": base64.b64encode(f.data).decode("ascii"),
                "content": "",
                "path": f.path,
            })
        else:
            payload.append({
                "content": f.text if f.text is not None else f.data.decode("utf-8"),
                "path": f.path,
            })
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("/", "\\/")
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def build_project_info_file(files: Sequence[ProjectFile], manifest: Dict[str, Any]) -> Optional[ProjectFile]:
    """
    Build a host-compatible pocket.info.json for ZIP archives (never written to authored source dirs).
    Works seamlessly on both already-shipped iOS (ProjectInformation) and Android (ProjectInformation) builds.
    """
    app_obj = manifest.get("app") if isinstance(manifest, dict) else None
    if not isinstance(app_obj, dict):
        return None
    name = str(app_obj.get("name") or "").strip()
    description = str(app_obj.get("description") or "").strip()
    if not name:
        return None

    icon_obj = app_obj.get("icon")
    icon_payload: Optional[Dict[str, str]] = None
    if is_valid_app_icon(icon_obj):
        sym = str(icon_obj["symbol"])
        col = str(icon_obj["color"])
        # Include both iOS ('color') and Android ('gradientId') keys; both decoders ignore unknown keys.
        icon_payload = {"symbol": sym, "color": col, "gradientId": col}

    info: Dict[str, Any] = {
        "format": "pocket.info",
        "formatVersion": 1,
        "sourceRevision": compute_ios_source_revision(files),
        "app": {"name": name, "description": description},
        "introduction": {"overview": description, "features": []},
        "constraints": [],
        # Android ProjectInformation compatibility fields
        "name": name,
        "summary": description,
    }
    if icon_payload is not None:
        info["icon"] = icon_payload

    text = json.dumps(info, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return ProjectFile.from_text(CONTRACT["infoPath"], text)


def render_launcher_icon_svg(
    symbol: str,
    color: str,
    catalogue: Optional[LucideCatalogue],
    size: int = 120,
) -> str:
    """Render an exact 1:1 SVG preview of SparkBuild's MiniAppSymbolArtwork (3-stop lifted gradient + white Lucide icon)."""
    hex_str = ICON_COLORS_BY_ID.get(color, "#08AA7F").lstrip("#")
    r = int(hex_str[0:2], 16)
    g = int(hex_str[2:4], 16)
    b = int(hex_str[4:6], 16)

    def lightened(amount: float) -> str:
        lr = round(r + (255 - r) * amount)
        lg = round(g + (255 - g) * amount)
        lb = round(b + (255 - b) * amount)
        return f"#{lr:02X}{lg:02X}{lb:02X}"

    c0, c1, c2 = lightened(0.52), lightened(0.28), lightened(0.12)
    radius = round(size * 0.23, 2)

    glyph_inner = ""
    if catalogue is not None:
        raw_svg = catalogue.icons.get(symbol) or catalogue.icons.get("house") or ""
        m = re.search(r"<svg\b[^>]*>([\s\S]*?)</svg>", raw_svg, re.IGNORECASE)
        if m:
            glyph_inner = m.group(1)

    glyph_box = round(size * 0.48, 2)
    glyph_offset = round((size - glyph_box) / 2, 2)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        "<defs>"
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{c0}"/>'
        f'<stop offset="52%" stop-color="{c1}"/>'
        f'<stop offset="100%" stop-color="{c2}"/>'
        "</linearGradient>"
        '<radialGradient id="hl" cx="0.18" cy="0.08" r="0.9">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.22"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        "</radialGradient>"
        "</defs>"
        f'<rect width="{size}" height="{size}" rx="{radius}" fill="url(#bg)"/>'
        f'<rect width="{size}" height="{size}" rx="{radius}" fill="url(#hl)"/>'
        f'<rect x="0.75" y="0.75" width="{size - 1.5}" height="{size - 1.5}" rx="{max(0.0, radius - 0.75)}" '
        'fill="none" stroke="#FFFFFF" stroke-opacity="0.26" stroke-width="1.5"/>'
        f'<svg x="{glyph_offset}" y="{glyph_offset}" width="{glyph_box}" height="{glyph_box}" '
        'viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        f"{glyph_inner}"
        "</svg>"
        "</svg>"
    )


def prepare_manifest(
    files: List[ProjectFile],
    app_name: Optional[str] = None,
    app_description: Optional[str] = None,
    icon_symbol: Optional[str] = None,
    icon_color: Optional[str] = None,
    auto_manifest: bool = True,
) -> List[ProjectFile]:
    by_path = {f.path: f for f in files}
    manifest_path = CONTRACT["manifestPath"]
    detected_caps = detect_capabilities(files)

    schema_path = "data/schema.json"
    schema_version: Optional[int] = None
    if schema_path in by_path and by_path[schema_path].text:
        try:
            parsed_schema = json.loads(by_path[schema_path].text or "")
            if isinstance(parsed_schema, dict) and is_strict_int(parsed_schema.get("version")) and parsed_schema["version"] > 0:
                schema_version = parsed_schema["version"]
        except Exception:
            pass

    if manifest_path not in by_path:
        if not auto_manifest:
            return files
        resolved_name = (app_name or infer_title_from_html(files)).strip() or "Mini App"
        resolved_desc = (app_description or "").strip()
        inferred = infer_app_icon(files, resolved_name, resolved_desc, detected_caps)
        resolved_icon = {
            "symbol": icon_symbol.strip() if icon_symbol else inferred["symbol"],
            "color": icon_color.strip() if icon_color else inferred["color"],
        }
        manifest: Dict[str, Any] = {
            "format": CONTRACT["format"],
            "formatVersion": CONTRACT["formatVersion"],
            "app": {
                "name": resolved_name,
                "description": resolved_desc,
                "icon": resolved_icon,
            },
            "runtime": {
                "entry": CONTRACT["entry"],
                "sdkVersion": CONTRACT["sdkVersion"],
                "allowsPageZoom": False,
            },
            "capabilities": {
                "required": [],
                "optional": detected_caps,
            },
        }
        if schema_version is not None:
            manifest["data"] = {"schema": schema_path, "version": schema_version}
        by_path[manifest_path] = ProjectFile.from_text(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    elif auto_manifest and by_path[manifest_path].text is not None:
        try:
            manifest = json.loads(by_path[manifest_path].text or "")
        except Exception:
            return files
        if isinstance(manifest, dict):
            changed = False
            app_obj = manifest.setdefault("app", {})
            if not isinstance(app_obj, dict):
                app_obj = {}
                manifest["app"] = app_obj
                changed = True
            if app_name:
                app_obj["name"] = app_name.strip()
                changed = True
            if app_description is not None:
                app_obj["description"] = app_description.strip()
                changed = True
            if icon_symbol or icon_color:
                existing_icon = app_obj.get("icon") if isinstance(app_obj.get("icon"), dict) else {}
                inferred = infer_app_icon(
                    files,
                    str(app_obj.get("name") or ""),
                    str(app_obj.get("description") or ""),
                    detected_caps,
                )
                app_obj["icon"] = {
                    "symbol": icon_symbol.strip() if icon_symbol else str(existing_icon.get("symbol") or inferred["symbol"]),
                    "color": icon_color.strip() if icon_color else str(existing_icon.get("color") or inferred["color"]),
                }
                changed = True
            elif "icon" not in app_obj or app_obj.get("icon") is None:
                app_obj["icon"] = infer_app_icon(
                    files,
                    str(app_obj.get("name") or ""),
                    str(app_obj.get("description") or ""),
                    detected_caps,
                )
                changed = True
            caps = manifest.get("capabilities")
            if isinstance(caps, dict) and isinstance(caps.get("required"), list) and isinstance(caps.get("optional"), list):
                existing_all = set(caps["required"]) | set(caps["optional"])
                missing_caps = [c for c in detected_caps if c not in existing_all]
                if missing_caps:
                    caps["optional"] = sorted(set(caps["optional"]) | set(missing_caps))
                    changed = True
            if schema_version is not None and "data" not in manifest:
                manifest["data"] = {"schema": schema_path, "version": schema_version}
                changed = True
            if changed:
                by_path[manifest_path] = ProjectFile.from_text(
                    manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
                )

    return sorted(by_path.values(), key=lambda item: item.path)


def materialize_lucide(
    files: List[ProjectFile],
    catalogue: Optional[LucideCatalogue],
    auto_lucide: bool = True,
) -> Tuple[List[ProjectFile], List[str], List[Issue]]:
    if not auto_lucide:
        return files, [], []

    refs = find_lucide_references(files)
    names = sorted({name for _, name in refs} | managed_lucide_names(files))
    if not names:
        return files, [], []
    if catalogue is None:
        return files, [], []

    by_path = {f.path: f for f in files}
    added: List[str] = []
    issues: List[Issue] = []
    for name in names:
        icon_path = f"{CONTRACT['lucideDir']}{name}.svg"
        if name not in catalogue.icons:
            suggestions = catalogue.suggest(name)
            hint = f" Similar icons: {', '.join(suggestions)}." if suggestions else ""
            issues.append(Issue("lucide", icon_path, f"Unknown Lucide v{catalogue.version} icon '{name}'.{hint}"))
            continue
        expected = catalogue.render_svg(name)
        existing = by_path.get(icon_path)
        if existing is None or existing.text != expected:
            by_path[icon_path] = ProjectFile.from_text(icon_path, expected)
            added.append(icon_path)

    return sorted(by_path.values(), key=lambda item: item.path), added, issues


def safe_zip_filename(title: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f\x7f]', "", title).strip().strip(".")
    cleaned = cleaned[:80]
    while len(cleaned.encode("utf-8")) > 200:
        cleaned = cleaned[:-1]
    return (cleaned or "SparkBuild-App") + ".zip"


def build_strict_zip_bytes(files: Sequence[ProjectFile]) -> bytes:
    """
    Build a standards-compliant ZIP in memory matching SparkBuild iOS's strict parser:
    - UTF-8 POSIX paths, sorted deterministically
    - Deflate when smaller, Store otherwise
    - Regular file external attributes (0100644), no encryption, no data descriptor mismatch
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w") as zf:
        for f in sorted(files, key=lambda item: item.path):
            raw = f.data
            compressed = zlib.compress(raw, level=9)[2:-4]  # raw deflate stream
            compress_type = zipfile.ZIP_DEFLATED if len(compressed) < len(raw) else zipfile.ZIP_STORED
            info = zipfile.ZipInfo(filename=f.path)
            info.date_time = (2026, 1, 1, 0, 0, 0)
            info.compress_type = compress_type
            info.create_system = 3  # Unix
            info.external_attr = 0o100644 << 16
            zf.writestr(info, raw, compress_type=compress_type, compresslevel=9 if compress_type == zipfile.ZIP_DEFLATED else None)
    return buf.getvalue()


def write_strict_zip(files: Sequence[ProjectFile], output_path: Path) -> None:
    """Write a standards-compliant SparkBuild ZIP archive to disk."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(build_strict_zip_bytes(files))


# ---------------------------------------------------------------------------
# Built-in Starter Templates (for standalone `init` even without templates dir)
# ---------------------------------------------------------------------------

def scaffold_project(
    target_dir: Path,
    name: str,
    description: str,
    template: str,
    icon_symbol: Optional[str] = None,
    icon_color: Optional[str] = None,
) -> None:
    if target_dir.exists() and any(target_dir.iterdir()):
        raise FileExistsError(f"Target directory is not empty: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)

    script_dir = Path(__file__).resolve().parent
    template_map = {"minimal": "minimal", "data": "structured-data"}
    template_dir = script_dir.parent / "templates" / template_map[template]

    if template_dir.is_dir():
        for src in template_dir.rglob("*"):
            if src.is_dir():
                continue
            rel = src.relative_to(template_dir)
            dest = target_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
    else:
        # Standalone fallback when sparkbuild_pack.py is run in an isolated sandbox
        html = (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="utf-8">\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            f"  <title>{name}</title>\n"
            "  <style>\n"
            "    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; "
            "padding: var(--pocket-content-top, 20px) 20px calc(24px + var(--pocket-safe-bottom, 0px)); }\n"
            "  </style>\n"
            "</head>\n"
            "<body>\n"
            f"  <h1>{name}</h1>\n"
            f"  <p>{description or 'Built for SparkBuild.'}</p>\n"
            "</body>\n"
            "</html>\n"
        )
        (target_dir / "index.html").write_text(html, encoding="utf-8")
        if template == "data":
            (target_dir / "data").mkdir(parents=True, exist_ok=True)
            (target_dir / "data" / "schema.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "entities": {
                            "Item": {
                                "fields": {
                                    "title": {"type": "string", "required": True},
                                    "done": {"type": "boolean", "default": False},
                                },
                                "indexes": [{"fields": ["createdAt"], "order": "desc"}],
                            }
                        },
                    },
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )

    manifest_file = target_dir / "pocket.json"
    inferred_icon = infer_app_icon([], name, description, [])
    if inferred_icon == DEFAULT_APP_ICON:
        inferred_icon = {"symbol": "list-checks", "color": "mint"} if template == "data" else dict(DEFAULT_APP_ICON)
    resolved_icon = {
        "symbol": icon_symbol.strip() if icon_symbol else inferred_icon["symbol"],
        "color": icon_color.strip() if icon_color else inferred_icon["color"],
    }
    manifest: Dict[str, Any] = {
        "format": CONTRACT["format"],
        "formatVersion": CONTRACT["formatVersion"],
        "app": {
            "name": name.strip() or "Mini App",
            "description": description.strip(),
            "icon": resolved_icon,
        },
        "runtime": {
            "entry": CONTRACT["entry"],
            "sdkVersion": CONTRACT["sdkVersion"],
            "allowsPageZoom": False,
        },
        "capabilities": {"required": [], "optional": []},
    }
    if template == "data":
        manifest["data"] = {"schema": "data/schema.json", "version": 1}
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def cmd_init(args: argparse.Namespace) -> int:
    try:
        scaffold_project(
            Path(args.dir),
            args.name,
            args.description or "",
            args.template,
            icon_symbol=args.icon_symbol,
            icon_color=args.icon_color,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Initialized SparkBuild project ({args.template}) at {Path(args.dir).resolve()}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    root = Path(args.dir)
    if not root.is_dir():
        print(f"ERROR: directory not found: {root}", file=sys.stderr)
        return 1

    catalogue = find_lucide_catalogue(args.lucide_json)
    files, scan_issues = scan_project_directory(root, include_reserved=True)
    issues, js_engine = validate_project(
        files,
        lucide_catalogue=catalogue,
        require_lucide_files=args.strict_lucide,
        fail_on_deprecated=True,
    )
    all_issues = scan_issues + issues
    errors = [i for i in all_issues if i.severity == "error"]
    warnings = [i for i in all_issues if i.severity == "warning"]

    if args.json:
        print(json.dumps({
            "ok": len(errors) == 0,
            "fileCount": len(files),
            "jsSyntaxChecker": js_engine or "unavailable",
            "lucideCatalogue": str(catalogue.source_path) if catalogue else None,
            "errors": [i.to_dict() for i in errors],
            "warnings": [i.to_dict() for i in warnings],
        }, ensure_ascii=False, indent=2))
    else:
        for item in all_issues:
            print(item.format_line())
        if not errors:
            note = f"JS syntax: {js_engine}" if js_engine else "JS syntax: skipped (no node/jsc in sandbox)"
            print(f"OK: {len(files)} files validated cleanly ({note}).")
        else:
            print(f"FAILED: {len(errors)} error(s), {len(warnings)} warning(s).", file=sys.stderr)

    return 0 if not errors else 1


def cmd_pack(args: argparse.Namespace) -> int:
    root = Path(args.dir)
    if not root.is_dir():
        print(f"ERROR: directory not found: {root}", file=sys.stderr)
        return 1

    catalogue = find_lucide_catalogue(args.lucide_json)
    files, scan_issues = scan_project_directory(root, include_reserved=False)
    files = prepare_manifest(
        files,
        app_name=args.name,
        app_description=args.description,
        icon_symbol=args.icon_symbol,
        icon_color=args.icon_color,
        auto_manifest=not args.no_auto_manifest,
    )
    files, added_icons, lucide_issues = materialize_lucide(
        files,
        catalogue=catalogue,
        auto_lucide=not args.no_auto_lucide,
    )

    issues, js_engine = validate_project(
        files,
        lucide_catalogue=catalogue,
        require_lucide_files=True,
        fail_on_deprecated=True,
    )
    all_issues = scan_issues + lucide_issues + issues
    # Deduplicate identical issues
    deduped: List[Issue] = []
    seen_keys: Set[Tuple[str, str, str, str]] = set()
    for item in all_issues:
        key = (item.severity, item.rule, item.path, item.message)
        if key not in seen_keys:
            seen_keys.add(key)
            deduped.append(item)

    errors = [i for i in deduped if i.severity == "error"]
    warnings = [i for i in deduped if i.severity == "warning"]

    if errors:
        if args.json:
            print(json.dumps({
                "ok": False,
                "errors": [i.to_dict() for i in errors],
                "warnings": [i.to_dict() for i in warnings],
            }, ensure_ascii=False, indent=2))
        else:
            for item in deduped:
                print(item.format_line(), file=sys.stderr)
            print(f"PACK FAILED: fix {len(errors)} error(s) above and re-run.", file=sys.stderr)
        return 1

    if args.in_place:
        # Persist materialized pocket.json and assets/lucide/*.svg back to the working folder
        for f in files:
            if f.path == CONTRACT["manifestPath"] or f.path in added_icons:
                dest = root / f.path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(f.data)

    # Determine output zip path & parse final manifest
    manifest_dict: Dict[str, Any] = {}
    manifest_entry = next((f for f in files if f.path == CONTRACT["manifestPath"]), None)
    if manifest_entry and manifest_entry.text:
        try:
            parsed_m = json.loads(manifest_entry.text)
            if isinstance(parsed_m, dict):
                manifest_dict = parsed_m
        except Exception:
            pass

    if args.output:
        out_path = Path(args.output)
    else:
        title = infer_title_from_html(files)
        app_title = (manifest_dict.get("app") or {}).get("name") if isinstance(manifest_dict.get("app"), dict) else None
        if isinstance(app_title, str) and app_title.strip():
            title = app_title
        out_path = root.resolve().parent / safe_zip_filename(title)

    # Embed host-compatible pocket.info.json inside the ZIP so both iOS and Android
    # render the exact launcher icon (and Android preserves title/summary) immediately on import.
    archive_files = list(files)
    info_file = build_project_info_file(files, manifest_dict)
    if info_file is not None:
        archive_files.append(info_file)

    write_strict_zip(archive_files, out_path)

    manifest_caps: List[str] = []
    app_icon: Optional[Dict[str, str]] = None
    if manifest_dict:
        manifest_caps = sorted(set(
            (manifest_dict.get("capabilities") or {}).get("required", [])
            + (manifest_dict.get("capabilities") or {}).get("optional", [])
        ))
        raw_icon = (manifest_dict.get("app") or {}).get("icon") if isinstance(manifest_dict.get("app"), dict) else None
        if is_valid_app_icon(raw_icon):
            app_icon = {"symbol": raw_icon["symbol"], "color": raw_icon["color"]}

    if args.json:
        print(json.dumps({
            "ok": True,
            "output": str(out_path.resolve()),
            "bytes": out_path.stat().st_size,
            "fileCount": len(files),
            "materializedLucideIcons": added_icons,
            "capabilities": manifest_caps,
            "icon": app_icon,
            "jsSyntaxChecker": js_engine or "unavailable",
            "warnings": [i.to_dict() for i in warnings],
        }, ensure_ascii=False, indent=2))
    else:
        for item in warnings:
            print(item.format_line())
        print(f"PACK OK: {out_path.resolve()} ({out_path.stat().st_size:,} bytes, {len(files)} files)")
        if app_icon:
            print(f"  Launcher icon: {app_icon['symbol']} ({app_icon['color']})")
        if added_icons:
            print(f"  Materialized {len(added_icons)} official Lucide SVG(s): {', '.join(added_icons)}")
        if manifest_caps:
            print(f"  Capabilities declared: {', '.join(manifest_caps)}")
        if js_engine:
            print(f"  JS syntax verified via {js_engine}")
        else:
            print("  Note: JS syntax check skipped (no node/jsc found in this environment)")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sparkbuild_pack.py",
        description="Validate and package SparkBuild mini-apps into import-ready ZIP archives.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new SparkBuild mini-app from a starter template.")
    p_init.add_argument("dir", help="Target directory for the new project.")
    p_init.add_argument("--name", required=True, help="Mini-app display name.")
    p_init.add_argument("--description", default="", help="Concise mini-app description.")
    p_init.add_argument("--icon-symbol", help="Official SparkBuild launcher icon symbol (e.g. book-open, flame).")
    p_init.add_argument("--icon-color", help="Official SparkBuild launcher icon color (e.g. mint, orange, blue).")
    p_init.add_argument("--template", choices=["minimal", "data"], default="minimal", help="Starter template.")
    p_init.set_defaults(func=cmd_init)

    p_val = sub.add_parser("validate", help="Validate a SparkBuild project directory against host rules.")
    p_val.add_argument("dir", help="Project directory to validate.")
    p_val.add_argument("--lucide-json", help="Path to PocketLucideIcons-v0.525.0.json.")
    p_val.add_argument("--strict-lucide", action="store_true", help="Require official Lucide SVG files to already exist on disk.")
    p_val.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_val.set_defaults(func=cmd_validate)

    p_pack = sub.add_parser("pack", help="Validate, materialize assets/manifest, and build an importable ZIP.")
    p_pack.add_argument("dir", help="Project directory to package.")
    p_pack.add_argument("-o", "--output", help="Output .zip path (defaults to <AppName>.zip beside project dir).")
    p_pack.add_argument("--name", help="Override app.name in pocket.json.")
    p_pack.add_argument("--description", help="Override app.description in pocket.json.")
    p_pack.add_argument("--icon-symbol", help="Override app.icon.symbol in pocket.json.")
    p_pack.add_argument("--icon-color", help="Override app.icon.color in pocket.json.")
    p_pack.add_argument("--lucide-json", help="Path to PocketLucideIcons-v0.525.0.json.")
    p_pack.add_argument("--no-auto-manifest", action="store_true", help="Do not auto-create or update pocket.json.")
    p_pack.add_argument("--no-auto-lucide", action="store_true", help="Do not auto-materialize assets/lucide/*.svg.")
    p_pack.add_argument("--in-place", action="store_true", help="Write materialized pocket.json and Lucide SVGs back into project dir.")
    p_pack.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_pack.set_defaults(func=cmd_pack)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
