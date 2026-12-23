#!/usr/bin/env python3
"""
Automated test suite for sparkbuild-devkit:
- Verifies repository entrypoints (README.md, SKILL.md, AGENTS.md, llms.txt, llms-full.txt)
- Verifies minimal and structured-data starter templates pass validate & pack
- Verifies strict rejection of host violations (module scripts, iframes,
  insecure URLs, bad paths, misplaced binaries, bad manifest, bad schema,
  Lucide concatenation/CDN/unknown icons, deprecated APIs, JS syntax errors)
- Verifies auto-manifest capability detection (camera, recordVideo->microphone,
  speech->microphone, optional chaining, ignoring comments/strings/regexes)
- Verifies ZIP binary headers match SparkBuild iOS's strict parser
"""

from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

DEVKIT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = DEVKIT_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import sparkbuild_pack as sp  # noqa: E402


class SparkBuildDevKitTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "sparkbuild_pack.py"), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

    def test_universal_entrypoints_and_assets_present(self) -> None:
        for rel in (
            "README.md",
            "docs/README.zh-Hans.md",
            "docs/README.zh-Hant.md",
            "docs/README.ja.md",
            "docs/README.ko.md",
            "docs/README.de.md",
            "docs/README.fr.md",
            "SKILL.md",
            "AGENTS.md",
            "llms.txt",
            "llms-full.txt",
            "LICENSE",
            "references/project-contract.md",
            "references/skills/INDEX.md",
            "references/skills/pocket-basics.md",
            "scripts/sparkbuild_pack.py",
            "assets/contract.json",
            "assets/PocketLucideIcons-v0.525.0.json",
        ):
            path = DEVKIT_DIR / rel
            self.assertTrue(path.is_file(), f"Missing required file: {rel}")

        # Ensure no unexpanded placeholders or retired brand names leaked into docs
        text_files = [
            DEVKIT_DIR / "README.md",
            DEVKIT_DIR / "SKILL.md",
            DEVKIT_DIR / "AGENTS.md",
            DEVKIT_DIR / "llms.txt",
            DEVKIT_DIR / "llms-full.txt",
            *(DEVKIT_DIR / "docs").glob("*.md"),
            *(DEVKIT_DIR / "references").rglob("*.md"),
        ]
        for doc in text_files:
            text = doc.read_text(encoding="utf-8")
            self.assertNotIn("{{data.", text, f"Unexpanded placeholder in {doc}")
            self.assertNotIn("{{icons.", text, f"Unexpanded placeholder in {doc}")
            self.assertNotIn("口袋小", text, f"Retired brand name found in {doc}")

    def test_init_and_pack_minimal_and_data_templates(self) -> None:
        for template in ("minimal", "data"):
            with tempfile.TemporaryDirectory() as tmp:
                project_dir = Path(tmp) / f"app-{template}"
                zip_path = Path(tmp) / f"app-{template}.zip"

                res_init = self.run_cli("init", str(project_dir), "--name", f"Test {template}", "--template", template)
                self.assertEqual(res_init.returncode, 0, res_init.stderr)

                res_pack = self.run_cli("pack", str(project_dir), "-o", str(zip_path), "--json")
                self.assertEqual(res_pack.returncode, 0, res_pack.stdout + res_pack.stderr)
                payload = json.loads(res_pack.stdout)
                self.assertTrue(payload["ok"])
                self.assertTrue(zip_path.is_file())
                self.assertGreater(len(payload["materializedLucideIcons"]), 0)

                # Verify ZIP conforms to SparkBuild iOS strict binary ZIP header rules
                raw = zip_path.read_bytes()
                self._assert_strict_ios_zip(raw)
                with zipfile.ZipFile(zip_path, "r") as zf:
                    names = zf.namelist()
                    self.assertIn("index.html", names)
                    self.assertIn("pocket.json", names)
                    self.assertIn("pocket.info.json", names)
                    self.assertIn("assets/lucide/plus.svg", names)
                    info = json.loads(zf.read("pocket.info.json").decode("utf-8"))
                    self.assertEqual(info["format"], "pocket.info")
                    self.assertEqual(info["formatVersion"], 1)
                    self.assertEqual(info["name"], f"Test {template}")
                    self.assertIn("symbol", info["icon"])
                    self.assertEqual(info["icon"]["color"], info["icon"]["gradientId"])
                    plus_svg = zf.read("assets/lucide/plus.svg").decode("utf-8")
                    self.assertIn("Lucide v0.525.0", plus_svg)
                    self.assertIn("Permission to use, copy, modify", plus_svg)

    def test_launcher_icon_catalog_validation_and_dual_platform_info(self) -> None:
        # All built-in keyword rules must reference valid official 257x18 catalog entries
        for _, sym, col in sp.ICON_KEYWORD_RULES:
            self.assertIn(sym, sp.VALID_ICON_SYMBOLS, f"Rule symbol '{sym}' not in official catalog")
            self.assertIn(col, sp.VALID_ICON_COLORS, f"Rule color '{col}' not in official catalog")

        base_html = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>拾光日记</title></head><body><p>Diary</p></body></html>"
        )

        # Invalid icon symbol / color must be rejected
        bad_icon_manifest = json.dumps({
            "format": "pocket.app",
            "formatVersion": 2,
            "app": {"name": "Diary", "description": "Daily journal", "icon": {"symbol": "nonexistent-icon", "color": "neon"}},
            "runtime": {"entry": "index.html", "sdkVersion": 2},
            "capabilities": {"required": [], "optional": []},
        })
        issues, _ = sp.validate_project([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("pocket.json", bad_icon_manifest),
        ], lucide_catalogue=sp.find_lucide_catalogue())
        icon_errors = [i for i in issues if i.severity == "error" and i.rule == "appIcon"]
        self.assertEqual(len(icon_errors), 2)

        # Packing without app.icon auto-infers theme-matched icon & writes dual-compatible pocket.info.json
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "diary"
            project_dir.mkdir()
            (project_dir / "index.html").write_text(base_html, encoding="utf-8")
            zip_path = Path(tmp) / "diary.zip"
            res = self.run_cli("pack", str(project_dir), "-o", str(zip_path), "--json")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            out = json.loads(res.stdout)
            self.assertEqual(out["icon"], {"symbol": "book-open", "color": "orange"})
            # pocket.info.json must NOT leak into source dir even with --in-place
            self.assertFalse((project_dir / "pocket.info.json").exists())
            with zipfile.ZipFile(zip_path, "r") as zf:
                info = json.loads(zf.read("pocket.info.json").decode("utf-8"))
                self.assertEqual(info["icon"], {"symbol": "book-open", "color": "orange", "gradientId": "orange"})
                self.assertEqual(info["app"]["name"], "拾光日记")
                self.assertEqual(info["name"], "拾光日记")
                self.assertEqual(len(info["sourceRevision"]), 64)

        # SVG preview renderer outputs valid SparkBuild gradient + white glyph SVG
        svg = sp.render_launcher_icon_svg("book-open", "orange", sp.find_lucide_catalogue())
        self.assertIn("<linearGradient", svg)
        self.assertIn('stroke="#FFFFFF"', svg)

    def test_auto_manifest_and_capability_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "auto-app"
            project_dir.mkdir()
            (project_dir / "index.html").write_text(
                "<!DOCTYPE html>\n<html><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>Voice Cam</title></head><body>"
                "<img src='assets/lucide/camera.svg'>"
                "<script src='app.js'></script></body></html>\n",
                encoding="utf-8",
            )
            (project_dir / "app.js").write_text(
                "// Pocket.notify.schedule()\n"
                "const fake = 'Pocket.contacts.pick()';\n"
                "const re = /Pocket.alarms/;\n"
                "async function go() {\n"
                "  await Pocket.camera.recordVideo({ maxDuration: 10 });\n"
                "  await Pocket?.['photos']?.pick();\n"
                "  await Pocket.haptics.play('light');\n"
                "}\n",
                encoding="utf-8",
            )

            zip_path = Path(tmp) / "out.zip"
            res = self.run_cli("pack", str(project_dir), "-o", str(zip_path), "--json")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["capabilities"], ["camera", "microphone", "photos"])

            with zipfile.ZipFile(zip_path, "r") as zf:
                manifest = json.loads(zf.read("pocket.json").decode("utf-8"))
                self.assertEqual(manifest["app"]["name"], "Voice Cam")
                self.assertEqual(manifest["capabilities"]["optional"], ["camera", "microphone", "photos"])
                self.assertNotIn("haptics", manifest["capabilities"]["optional"])

    def test_validator_rejects_host_violations(self) -> None:
        base_html = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>T</title></head><body><script src='app.js'></script></body></html>"
        )
        base_manifest = json.dumps({
            "format": "pocket.app",
            "formatVersion": 2,
            "app": {"name": "T", "description": ""},
            "runtime": {"entry": "index.html", "sdkVersion": 2},
            "capabilities": {"required": [], "optional": []},
        })

        def check_rules(files: list[sp.ProjectFile]) -> set[str]:
            issues, _ = sp.validate_project(files, lucide_catalogue=sp.find_lucide_catalogue(), require_lucide_files=True)
            return {i.rule for i in issues if i.severity == "error"}

        self.assertIn("scriptMode", check_rules([
            sp.ProjectFile.from_text("index.html", base_html.replace("<script src='app.js'>", "<script type='module' src='app.js'>")),
            sp.ProjectFile.from_text("app.js", "console.log(1);"),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))
        self.assertIn("embeddedFrames", check_rules([
            sp.ProjectFile.from_text("index.html", base_html.replace("</body>", "<iframe src='https://example.com'></iframe></body>")),
            sp.ProjectFile.from_text("app.js", ""),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))
        self.assertIn("insecureResources", check_rules([
            sp.ProjectFile.from_text("index.html", base_html.replace("app.js", "http://example.com/a.js")),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))
        self.assertIn("lucide", check_rules([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("app.js", "const p = 'assets/lucide/' + name + '.svg';"),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))
        self.assertIn("lucide", check_rules([
            sp.ProjectFile.from_text("index.html", base_html.replace("</body>", "<img src='assets/lucide/no-such-icon-xyz.svg'></body>")),
            sp.ProjectFile.from_text("app.js", ""),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))
        self.assertIn("deprecatedAPI", check_rules([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("app.js", "Pocket.location.getCurrent();"),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))
        self.assertIn("sourcePath", check_rules([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("app.js", ""),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
            sp.ProjectFile.from_bytes("logo.png", b"\x89PNG\r\n\x1a\n1234"),
        ]))

        bad_manifest = json.dumps({
            "format": "pocket.app",
            "formatVersion": 2,
            "app": {"name": "T", "description": ""},
            "runtime": {"entry": "index.html", "sdkVersion": 2},
            "capabilities": {"required": ["haptics"], "optional": []},
        })
        self.assertIn("capabilities", check_rules([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("app.js", ""),
            sp.ProjectFile.from_text("pocket.json", bad_manifest),
        ]))

        data_manifest = json.dumps({
            "format": "pocket.app",
            "formatVersion": 2,
            "app": {"name": "T", "description": ""},
            "runtime": {"entry": "index.html", "sdkVersion": 2},
            "data": {"schema": "data/schema.json", "version": 1},
            "capabilities": {"required": [], "optional": []},
        })
        bad_schema = json.dumps({
            "version": 1,
            "entities": {
                "Note": {
                    "fields": {
                        "id": {"type": "string"},
                        "photo": {"type": "mediaRef", "default": "not-null"},
                    }
                }
            },
        })
        schema_rules = check_rules([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("app.js", ""),
            sp.ProjectFile.from_text("pocket.json", data_manifest),
            sp.ProjectFile.from_text("data/schema.json", bad_schema),
        ])
        self.assertIn("identifier", schema_rules)
        self.assertIn("mediaDefault", schema_rules)

        self.assertIn("scriptSyntax", check_rules([
            sp.ProjectFile.from_text("index.html", base_html),
            sp.ProjectFile.from_text("app.js", "function broken( {"),
            sp.ProjectFile.from_text("pocket.json", base_manifest),
        ]))

    def _assert_strict_ios_zip(self, data: bytes) -> None:
        self.assertGreaterEqual(len(data), 22)
        end = next(
            i for i in range(len(data) - 22, max(-1, len(data) - 65558), -1)
            if struct.unpack_from("<I", data, i)[0] == 0x06054B50
            and i + 22 + struct.unpack_from("<H", data, i + 20)[0] == len(data)
        )
        disk1, disk2, c1, c2, csize, coff = struct.unpack_from("<HHHHII", data, end + 4)
        self.assertEqual((disk1, disk2), (0, 0))
        self.assertEqual(c1, c2)
        self.assertEqual(csize, end - coff)
        cur = coff
        ranges = []
        for _ in range(c1):
            self.assertEqual(struct.unpack_from("<I", data, cur)[0], 0x02014B50)
            flags, method = struct.unpack_from("<HH", data, cur + 8)
            crc, packed, size = struct.unpack_from("<III", data, cur + 16)
            nsize, esize, cmsize = struct.unpack_from("<HHH", data, cur + 28)
            disk_start = struct.unpack_from("<H", data, cur + 34)[0]
            ext_attr = struct.unpack_from("<I", data, cur + 38)[0]
            local = struct.unpack_from("<I", data, cur + 42)[0]
            ftype = (ext_attr >> 16) & 0xF000
            self.assertGreater(nsize, 0)
            self.assertEqual(flags & ~0x0808, 0)
            self.assertIn(method, (0, 8))
            self.assertEqual(disk_start, 0)
            self.assertIn(ftype, (0, 0x8000, 0x4000))
            self.assertEqual(struct.unpack_from("<I", data, local)[0], 0x04034B50)
            self.assertEqual(struct.unpack_from("<H", data, local + 6)[0], flags)
            self.assertEqual(struct.unpack_from("<H", data, local + 8)[0], method)
            lnsize, lesize = struct.unpack_from("<HH", data, local + 26)
            self.assertEqual(lnsize, nsize)
            body = local + 30 + lnsize + lesize
            lcrc, lpacked, lsize = struct.unpack_from("<III", data, local + 14)
            if (flags & 8) == 0:
                self.assertEqual((lcrc, lpacked, lsize), (crc, packed, size))
            raw = data[body : body + packed]
            content = raw if method == 0 else zlib.decompress(raw, -zlib.MAX_WBITS)
            self.assertEqual(len(content), size)
            self.assertEqual(zlib.crc32(content) & 0xFFFFFFFF, crc)
            ranges.append((local, body + packed))
            cur = cur + 46 + nsize + esize + cmsize
        self.assertEqual(cur, end)
        ranges.sort()
        for a, b in zip(ranges, ranges[1:]):
            self.assertLessEqual(a[1], b[0])


if __name__ == "__main__":
    unittest.main()
