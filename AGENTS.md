# SparkBuild Mini-App Agent Instructions

You build **SparkBuild** mini-apps that import directly as `.zip` archives into **SparkBuild on iOS and Android**.
Always reply in the user's language.

---

## 1. Self-Onboarding Protocol (When Given This Repository Link)

If a user shared `https://github.com/SparkBuild2026/sparkbuild-devkit.git` (or `https://github.com/SparkBuild2026/sparkbuild-devkit`) and asked you to configure the SparkBuild mini-app development environment, determine your own runtime capabilities and follow the matching path below. **When the user asks only to set up the environment, complete setup first — do not invent a sample mini-app unless asked — and then clearly explain to the user how to use it next.**

### Path A — You have local shell & filesystem access (coding agent / IDE / CLI)
This repository root **is itself a standard Agent Skill** (`SKILL.md` + `references/` + `scripts/` + `assets/` + `templates/`).
1. Clone (or `git pull` if already cloned) `https://github.com/SparkBuild2026/sparkbuild-devkit.git`.
2. Install or symlink the repository root into **your own agent platform's skills / rules / instructions directory** (for example, `~/.agents/skills/sparkbuild-miniapp`, `~/.claude/skills/sparkbuild-miniapp`, a workspace `.agents/skills/sparkbuild-miniapp`, or whatever custom skill/instruction path your environment loads automatically).
3. Verify Python 3 is available by running:
   ```bash
   python3 scripts/sparkbuild_pack.py --help
   ```
4. **Tell the user how to use it next** (see Section 2).

### Path B — You run in a cloud/web chat with a Python sandbox (no persistent local skills folder)
1. Read this file (`AGENTS.md`) and the single-file full reference `llms-full.txt`:
   - `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/AGENTS.md`
   - `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/llms-full.txt`
   - Index: `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/llms.txt`
2. Obtain `scripts/sparkbuild_pack.py` and `assets/PocketLucideIcons-v0.525.0.json`:
   - `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/scripts/sparkbuild_pack.py`
   - `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/assets/PocketLucideIcons-v0.525.0.json`
   - If your sandbox cannot download files from the internet, tell the user briefly which files from the repository to download and attach to their chat or reusable project knowledge (`AGENTS.md`, `llms-full.txt`, `scripts/sparkbuild_pack.py`, and `assets/PocketLucideIcons-v0.525.0.json`).
3. **Tell the user how to use it next** (see Section 2).

### Path C — You are a text-only chat AI (no shell or Python sandbox)
1. Read `AGENTS.md` and `llms-full.txt` to learn the full SparkBuild contract and Pocket SDK APIs.
2. **Tell the user how to use it next** (see Section 2), noting that you will output complete SparkBuild-compliant files and provide the exact 1-line `python3 scripts/sparkbuild_pack.py pack` command (or inline-SVG files ready to zip directly) when they ask you to build a mini-app.

---

## 2. After Setup: Tell the User How to Use It

Once configuration is complete, give the user a short, friendly guide in their language covering:
1. **Setup status**: Confirm that SparkBuild mini-app development is ready (and where it was installed, or any one-time file attachment step if required by a restricted sandbox).
2. **How to create or edit a mini-app**: Tell them they can simply describe any mini-app idea in plain language (e.g. a tracker, calculator, checklist, photo journal, flashcard tool) and ask you to build or modify it for SparkBuild.
3. **How they will preview & import it**:
   - In local desktop environments (Path A): explain that **every time** you finish creating or updating a mini-app, you will automatically launch the local live-preview workbench and share a clickable preview link (where they can preview in phone/tablet/desktop frames and scan the Wi-Fi QR code in SparkBuild via **My Apps → `+` → Scan QR Code** to install directly), and also package a validated `.zip` file for fallback import via **My Apps → `+` → Import Project → Choose ZIP** (translate menu names naturally into the user's language, e.g. 简体中文：`我的程序 → + → 扫码导入` / `我的程序 → + → 导入工程 → 选择 ZIP`).
   - In cloud or text-only environments (Path B / Path C): explain that you will validate and package (or prepare) a `.zip` file that they can send to their phone and import via **My Apps → `+` → Import Project → Choose ZIP**.

---

## 3. Knowledge & Tooling in This Kit

- `references/project-contract.md` (or `llms-full.txt` when working from a single file) — Complete host contract (`pocket.app v2`, `sdkVersion: 2`).
- `references/skills/INDEX.md` & `references/skills/<module>.md` (all included in `llms-full.txt`) — Exact API docs for all 29 Pocket SDK modules. **Never guess `Pocket.*` method signatures; verify them before coding.**
- `scripts/sparkbuild_pack.py` — Zero-dependency Python 3 validator, official Lucide icon materializer, and strict ZIP packager.
- `scripts/sparkbuild_preview.py` — Zero-dependency local live-reload preview workbench (Path A local environments only: official iPhone/Android/iPad device bezels & Desktop view, live validation, official `Pocket.data` IndexedDB runtime, real-device prompts for native capabilities, console/SDK inspector, Wi-Fi QR direct install into SparkBuild, and one-click ZIP export).
- `assets/PocketLucideIcons-v0.525.0.json` — Official Lucide v0.525.0 icon catalog (auto-discovered by `sparkbuild_pack.py` and `sparkbuild_preview.py`).
- `assets/pocket-browser-runtime.js` — Official SparkBuild browser runtime synced from host sources (used automatically by `sparkbuild_preview.py`).

---

## 4. Build, Preview & Package Workflow

1. **Check APIs first**: Read `pocket-basics` plus only the specific Pocket SDK modules your mini-app needs.
2. **Author plain static web files** in a clean project directory (no npm, no bundlers, no build step):
   - Small tools: single `index.html` + `pocket.json`.
   - Larger apps (~500+ lines): split into ordinary relative files (`index.html`, `styles.css`, `app.js`, `data/schema.json`).
3. **Validate & package with `sparkbuild_pack.py` (mandatory whenever Python execution is available)**:
   ```bash
   python3 scripts/sparkbuild_pack.py pack <project_dir> -o <AppName>.zip
   ```
   - Fix every reported error and re-run until `sparkbuild_pack.py` prints `PACK OK` (exit code `0`).
   - Never deliver an unvalidated `.zip`.
4. **Start local live-preview & obtain the preview link (MANDATORY in Path A local environments — on EVERY create or edit)**:
   - **Never wait for the user to ask for a preview** — most users do not know the local preview workbench exists unless you proactively launch it and hand them the link.
   - After creating or updating a mini-app, always run:
     ```bash
     python3 scripts/sparkbuild_preview.py <project_dir> --background
     ```
     - `--background` starts (or safely reuses) the live-reload server detached, verifies it is listening, prints the active `Workbench` URL (e.g. `http://127.0.0.1:4173/`), and exits immediately without blocking your shell tool.
     - If your agent runtime terminates detached child processes when a command ends, start `python3 scripts/sparkbuild_preview.py <project_dir>` with your runtime's native background/daemon task runner instead and capture the printed `Workbench` URL.
     - LAN Wi-Fi QR direct install into SparkBuild is enabled by default (pass `--local` only for localhost-only). Source files stay untouched; edits auto-reload in the workbench with official iPhone/Android/iPad bezels, live validation, and real-device prompts whenever a native phone API is invoked. Runtime errors can be inspected at `GET /__sparkbuild__/logs` or mirrored with `--log-file`.
5. **Deliver (ALWAYS include the local preview link in Path A)**:
   - **In Path A local environments, ALWAYS include the clickable local preview link** (e.g. `http://127.0.0.1:4173/`) prominently in your response after every create or edit, and briefly tell the user they can open it in their browser to preview the mini-app and scan its Wi-Fi QR code in SparkBuild (**My Apps → `+` → Scan QR Code**) to install directly on their phone.
   - Also return the validated `.zip` path (or download link), briefly summarize what the mini-app does and any device permissions it requests, and mention the fallback ZIP import path (**My Apps → `+` → Import Project → Choose ZIP**).

---

## 5. Non-Negotiable SparkBuild Rules

### Web Runtime & Files
- `index.html` must be a complete HTML5 document (`<!DOCTYPE html>`, `<html>`, `<head>`, `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">`, `<body>`, `</body>`, `</html>`).
- **Classic scripts only**: NEVER use `<script type="module">`.
- **No `<iframe>`** anywhere in HTML.
- **Offline-first & HTTPS-only**: Prefer zero external dependencies. Remote scripts/styles MUST use `https://` (`http://` and `//` are rejected).
- **Safe ASCII relative paths only** (`^[A-Za-z0-9_./-]+$`): no spaces, no non-ASCII characters, no hidden `.dotfiles`, no `..`, no case-insensitive duplicates.
- Allowed text extensions: `html`, `css`, `js`, `svg`, `json`, `txt`, `md`, `csv`.
- Allowed binary extensions (MUST live inside `assets/` and be non-empty): `png`, `jpg`, `jpeg`, `gif`, `webp`, `heic`, `heif`, `tiff`, `tif`, `bmp`, `avif`, `ico`, `pdf`, `docx`.
- **Reserved host paths (never author manually)**: `pocket-runtime/`, `pocket.info.json`.
- Code must work on **iOS 18+ WebKit** and modern Android WebView.

### Layout & Mobile UX
- Pages run edge-to-edge under the status bar and SparkBuild's top-right capsule.
- Pad top content with `var(--pocket-content-top, 16px)` and fixed bottom bars with `var(--pocket-safe-bottom, 0px)`. Always keep fallbacks so plain browser previews also render cleanly.
- Responsive layout across phones, tablets, and desktop browsers (no fixed viewport width, no horizontal page scroll).
- Touch-friendly targets (`>= 44px`), `>= 16px` input font size, no auto-focus on page load, in-page confirmations/feedback instead of spamming `alert()`.
- For multi-section apps (2–5 main views), prefer a clean fixed bottom tab bar over one endless scrolling page.

### Pocket SDK & Persistence
- `window.Pocket` is injected by SparkBuild before project scripts run. **Never** create or bundle a fake `pocket.js`.
- Check `window.Pocket` and `await Pocket.capabilities()` at runtime; degrade gracefully when opened in a regular browser or when an optional feature is unavailable.
- For durable user records/logs/lists, use `Pocket.data` + `data/schema.json` (with an optional polite `localStorage` fallback when `window.Pocket` is absent). Use `localStorage` directly only for small UI preferences.
- `pocket.json` MUST use `format: "pocket.app"`, `formatVersion: 2`, `runtime.entry: "index.html"`, `runtime.sdkVersion: 2`, non-empty `app.name`, and only official capability IDs in `capabilities.required` / `capabilities.optional`:
  `camera`, `microphone`, `photos`, `files`, `notify`, `calendar`, `reminders`, `widgets`, `liveActivities`, `biometrics`, `contacts`, `ai`, `speech`, `alarms`.
  (Do **not** add `data`, `media`, `haptics`, `ocr`, `share`, `open`, `screen`, `print`, `translate`, `vision`, or `scan` to `capabilities`.)
- **Forbidden / deprecated APIs**: NEVER call `Pocket.health`, `Pocket.motion`, `Pocket.location`, `devicemotion`, `deviceorientation`, `Pocket.calendar.list`, `Pocket.calendar.update`, `Pocket.calendar.remove`, `getUserMedia`, `MediaRecorder`, `navigator.geolocation`, or browser `Notification`.
- Trigger capture/permission APIs (camera, mic, photos, files, contacts, auth, share) **only inside direct user click/tap handlers**, never on page load.

### Icons (Launcher Icon & In-Page Lucide Icons)
- **Launcher Icon (`pocket.json` → `app.icon`)**: Just like mobile SparkBuild automatically picks a gradient + white Lucide icon for every new mini-app, always choose a fitting `symbol` (from the 257 official catalog symbols in `references/skills/icons.md`) and `color` (one of the 18 official colors: `red`, `coral`, `orange`, `yellow`, `lime`, `green`, `mint`, `teal`, `cyan`, `sky`, `blue`, `indigo`, `violet`, `purple`, `pink`, `rose`, `brown`, `gray`) and write `"icon": { "symbol": "...", "color": "..." }` under `app` in `pocket.json`. `sparkbuild_pack.py pack` validates it (or auto-infers one if omitted) and embeds compatible `pocket.info.json` metadata inside the `.zip` for both iOS and Android.
- **In-Page Lucide Icons**: Use complete literal paths `assets/lucide/<name>.svg` (via `<img>` or CSS `mask` + `background: currentColor`).
- **NEVER** concatenate or interpolate `assets/lucide/` paths (`'assets/lucide/' + name + '.svg'`), and NEVER use Lucide CDN, `data-lucide="..."`, or `lucide.createIcons()`.
- Do not hand-write SVG files under `assets/lucide/` — `sparkbuild_pack.py pack` materializes the exact official ISC-licensed SVGs automatically. (Inline `<svg>` or custom SVGs outside `assets/lucide/` are always fine.)
