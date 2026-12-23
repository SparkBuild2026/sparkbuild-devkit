#!/usr/bin/env python3
"""
Automated test suite for sparkbuild_preview.py (local live-reload workbench):
- Verifies official synced browser runtime and preview assets exist & are valid JS
- Verifies in-memory HTML injection & on-the-fly Lucide SVG serving without touching disk
- Verifies SSE live-reload events (CSS hot-swap vs full reload) & live validator errors
- Verifies in-memory strict ZIP export (/bundle.zip) and HTTP 422 on validation errors
- Verifies dev media store CRUD and log ingestion/log-file mirroring
- Verifies path traversal rejection and pure-Python QR encoder (SVG + terminal)
"""

from __future__ import annotations

import base64
import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

DEVKIT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = DEVKIT_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import sparkbuild_pack as sp  # noqa: E402
import sparkbuild_preview as spv  # noqa: E402


class SparkBuildPreviewTests(unittest.TestCase):
    def test_preview_assets_present(self) -> None:
        for rel in (
            "scripts/sparkbuild_preview.py",
            "scripts/preview/workbench.html",
            "scripts/preview/bridge.js",
            "assets/pocket-browser-runtime.js",
        ):
            self.assertTrue((DEVKIT_DIR / rel).is_file(), f"Missing {rel}")

    def test_qr_encoder_versions_and_renders(self) -> None:
        for sample in (
            "http://127.0.0.1:4173/app/",
            "http://192.168.1.42:4173/app/",
            "pocketapps://dev?url=http%3A%2F%2F192.168.1.42%3A4173&token=abcdef123456",
            "https://example.com/" + "a" * 95,
        ):
            matrix = spv.encode_qr_matrix(sample)
            n = len(matrix)
            self.assertIn(n, (21, 25, 29, 33, 37, 41))
            # Check top-left finder outer border (7x7)
            for i in range(7):
                self.assertTrue(matrix[0][i])
                self.assertTrue(matrix[6][i])
                self.assertTrue(matrix[i][0])
                self.assertTrue(matrix[i][6])
            svg = spv.render_qr_svg(sample)
            self.assertIn("<svg ", svg)
            self.assertIn("<path ", svg)
            term = spv.render_qr_terminal(sample)
            self.assertTrue(len(term.splitlines()) >= 10)

        with self.assertRaises(ValueError):
            spv.encode_qr_matrix("x" * 200)

    def test_live_preview_server_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "habit-app"
            log_file = Path(tmp) / "preview.jsonl"
            sp.scaffold_project(project_dir, "Habit Tracker", "Track habits", "data")

            # Confirm Lucide SVGs do not exist on disk before preview starts
            self.assertFalse((project_dir / "assets" / "lucide" / "plus.svg").exists())
            original_html = (project_dir / "index.html").read_text(encoding="utf-8")

            server, _ = spv.start_preview_server(
                project_dir=project_dir,
                host="127.0.0.1",
                port=0,
                lan=False,
                log_file=log_file,
                poll_interval=0.12,
                auto_port_fallback=False,
            )
            server_thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
            server_thread.start()
            base = f"http://127.0.0.1:{server.state.port}"

            try:
                # 1. Workbench HTML
                with urllib.request.urlopen(f"{base}/") as resp:
                    self.assertEqual(resp.status, 200)
                    body = resp.read().decode("utf-8")
                    self.assertIn("SparkBuild Dev Preview", body)

                # 2. In-memory injected /app/ without touching disk
                with urllib.request.urlopen(f"{base}/app/") as resp:
                    self.assertEqual(resp.status, 200)
                    app_html = resp.read().decode("utf-8")
                    self.assertIn('/__sparkbuild__/bootstrap.js', app_html)
                self.assertEqual((project_dir / "index.html").read_text(encoding="utf-8"), original_html)

                # 3. On-the-fly official Lucide SVG serving without touching disk
                with urllib.request.urlopen(f"{base}/app/assets/lucide/plus.svg") as resp:
                    self.assertEqual(resp.status, 200)
                    svg_txt = resp.read().decode("utf-8")
                    self.assertIn("Lucide v0.525.0", svg_txt)
                    self.assertIn("<svg", svg_txt)
                self.assertFalse((project_dir / "assets" / "lucide" / "plus.svg").exists())

                # 4. Dynamic bootstrap.js includes official runtime + preview bridge
                with urllib.request.urlopen(f"{base}/__sparkbuild__/bootstrap.js") as resp:
                    self.assertEqual(resp.status, 200)
                    boot_js = resp.read().decode("utf-8")
                    self.assertIn("window.__pocketAutoBoot = false;", boot_js)
                    self.assertIn("window.__sparkbuildRuntime", boot_js)
                    self.assertIn("__sparkbuildPreviewBridgeInstalled", boot_js)

                # 5. Meta endpoint reports clean validation, schema, and launcher icon
                with urllib.request.urlopen(f"{base}/__sparkbuild__/meta") as resp:
                    meta = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(meta["validation"]["ok"])
                    self.assertTrue(meta["hasSchema"])
                    self.assertEqual(meta["appName"], "Habit Tracker")
                    self.assertIn("symbol", meta["icon"])
                    self.assertIn("<linearGradient", meta["iconSvg"])
                    self.assertIn("<svg ", meta["qrSvg"])
                    rev0 = meta["revision"]

                with urllib.request.urlopen(f"{base}/__sparkbuild__/icon.svg") as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("<linearGradient", resp.read().decode("utf-8"))

                # 6. Strict in-memory bundle.zip (includes dual-compatible pocket.info.json)
                with urllib.request.urlopen(f"{base}/__sparkbuild__/bundle.zip") as resp:
                    self.assertEqual(resp.status, 200)
                    zip_data = resp.read()
                zip_tmp = Path(tmp) / "downloaded.zip"
                zip_tmp.write_bytes(zip_data)
                with zipfile.ZipFile(zip_tmp, "r") as zf:
                    names = zf.namelist()
                    self.assertIn("index.html", names)
                    self.assertIn("pocket.json", names)
                    self.assertIn("pocket.info.json", names)
                    self.assertIn("data/schema.json", names)
                    self.assertIn("assets/lucide/plus.svg", names)
                    info = json.loads(zf.read("pocket.info.json").decode("utf-8"))
                    self.assertEqual(info["icon"]["symbol"], meta["icon"]["symbol"])
                    self.assertEqual(info["icon"]["color"], meta["icon"]["color"])
                    self.assertEqual(info["icon"]["gradientId"], meta["icon"]["color"])

                # 7. SSE live reload: CSS hot-swap vs invalid HTML full reload
                sse_events: list[tuple[str, dict]] = []
                sse_ready = threading.Event()

                def read_sse() -> None:
                    conn = http.client.HTTPConnection("127.0.0.1", server.state.port, timeout=10)
                    conn.request("GET", "/__sparkbuild__/events")
                    resp = conn.getresponse()
                    ev_name = ""
                    while not server.stop_event.is_set():
                        raw_line = resp.readline()
                        if not raw_line:
                            break
                        line = raw_line.decode("utf-8").strip()
                        if line.startswith("event:"):
                            ev_name = line[6:].strip()
                        elif line.startswith("data:"):
                            payload = json.loads(line[5:].strip())
                            sse_events.append((ev_name, payload))
                            if ev_name == "connected":
                                sse_ready.set()
                            if len(sse_events) >= 3:
                                break
                    conn.close()

                sse_thread = threading.Thread(target=read_sse, daemon=True)
                sse_thread.start()
                self.assertTrue(sse_ready.wait(timeout=3.0), "SSE connected event not received")

                # 7a. Edit styles.css -> expect cssOnly == True
                css_path = project_dir / "styles.css"
                css_path.write_text(css_path.read_text(encoding="utf-8") + "\n/* hot edit */\n", encoding="utf-8")
                deadline = time.time() + 3.0
                while len(sse_events) < 2 and time.time() < deadline:
                    time.sleep(0.05)
                self.assertGreaterEqual(len(sse_events), 2)
                self.assertEqual(sse_events[1][0], "update")
                self.assertTrue(sse_events[1][1]["cssOnly"])
                self.assertNotEqual(sse_events[1][1]["revision"], rev0)

                # 7b. Break HTML with <script type="module"> -> validation fails & /bundle.zip returns 422
                broken_html = original_html.replace('<script src="app.js">', '<script type="module" src="app.js">')
                (project_dir / "index.html").write_text(broken_html, encoding="utf-8")
                deadline = time.time() + 3.0
                while len(sse_events) < 3 and time.time() < deadline:
                    time.sleep(0.05)
                self.assertGreaterEqual(len(sse_events), 3)
                self.assertFalse(sse_events[2][1]["cssOnly"])
                self.assertFalse(sse_events[2][1]["validation"]["ok"])
                with self.assertRaises(urllib.error.HTTPError) as ctx_err:
                    urllib.request.urlopen(f"{base}/__sparkbuild__/bundle.zip")
                self.assertEqual(ctx_err.exception.code, 422)

                # 8. Log endpoint & --log-file mirroring
                log_req = urllib.request.Request(
                    f"{base}/__sparkbuild__/log",
                    data=json.dumps({"level": "warn", "source": "test", "message": "hello log"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(log_req) as resp:
                    self.assertEqual(resp.status, 200)
                with urllib.request.urlopen(f"{base}/__sparkbuild__/logs") as resp:
                    logged = json.loads(resp.read().decode("utf-8"))["logs"]
                    self.assertEqual(len(logged), 1)
                    self.assertEqual(logged[0]["message"], "hello log")
                self.assertTrue(log_file.is_file())
                self.assertIn("hello log", log_file.read_text(encoding="utf-8"))

                # 9. Dev media store CRUD
                sample_bytes = b"\x89PNG\r\n\x1a\nhello-image"
                m_req = urllib.request.Request(
                    f"{base}/__sparkbuild__/media",
                    data=json.dumps({
                        "base64": base64.b64encode(sample_bytes).decode("ascii"),
                        "mime": "image/png",
                        "name": "shot.png",
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(m_req) as resp:
                    media_meta = json.loads(resp.read().decode("utf-8"))
                    media_id = media_meta["id"]
                    self.assertEqual(media_meta["byteLength"], len(sample_bytes))
                with urllib.request.urlopen(f"{base}/__sparkbuild__/media/{media_id}") as resp:
                    self.assertEqual(resp.read(), sample_bytes)
                del_req = urllib.request.Request(f"{base}/__sparkbuild__/media/{media_id}", method="DELETE")
                with urllib.request.urlopen(del_req) as resp:
                    self.assertTrue(json.loads(resp.read().decode("utf-8"))["removed"])

                # 10. Path traversal rejected
                with self.assertRaises(urllib.error.HTTPError) as trav_err:
                    urllib.request.urlopen(f"{base}/app/..%2Fsecret.txt")
                self.assertEqual(trav_err.exception.code, 404)

                sse_thread.join(timeout=2.0)
            finally:
                spv.stop_preview_server(server)
                server_thread.join(timeout=3.0)


if __name__ == "__main__":
    unittest.main()
