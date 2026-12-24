---
name: sparkbuild-miniapp
description: Build, validate, live-preview, and package SparkBuild mini-apps as directly importable .zip archives for SparkBuild on iOS and Android. Use whenever the user asks to configure SparkBuild development, or to create, edit, adapt, validate, preview, or package a SparkBuild mini-app.
---

# SparkBuild Mini-App Development Skill

Build production-quality SparkBuild mini-apps as ordinary static web projects (HTML, CSS, classic JavaScript) and package them into validated `.zip` archives that import cleanly into **SparkBuild on both iOS and Android**.

## End-to-End Workflow

Follow this exact loop every time:

1. **Understand the request & pick capabilities**
   - Decide whether the app needs structured persistence (`Pocket.data` + `data/schema.json`) or native device capabilities (`Pocket.camera`, `Pocket.audio`, `Pocket.notify`, `Pocket.ai`, etc.).
   - Read [`references/project-contract.md`](references/project-contract.md) whenever you need manifest, schema, layout, or validation details.
   - Read [`references/skills/INDEX.md`](references/skills/INDEX.md) and **load only the specific `references/skills/<name>.md` files** needed for the APIs you will call (always read `references/skills/pocket-basics.md` when using any `Pocket.*` API).
   - Never guess `Pocket.*` method signatures or option names; always verify against the reference docs.

2. **Create or edit project source files in a dedicated workspace folder**
   - Simple tools can be a single `index.html` + `pocket.json`.
   - Once an app exceeds ~500 lines, split into ordinary relative files (e.g. `index.html`, `styles.css`, `app.js`, `data/schema.json`).
   - Do **not** introduce npm, bundlers, TypeScript compilation, or ES modules.
   - Do **not** create `pocket-runtime/` or `pocket.info.json` (both are host-reserved).

3. **Validate & package with `sparkbuild_pack.py` (mandatory)**
   - Always run the bundled validator/packager before delivering:
     ```bash
     python3 scripts/sparkbuild_pack.py pack <project_dir> -o <AppName>.zip
     ```
   - `sparkbuild_pack.py` automatically:
     - validates every iOS & Android host rule (`RuntimeRules`, `HTMLReview`, manifest, `data/schema.json`, JS syntax, deprecated APIs, Lucide icon rules),
     - generates or updates `pocket.json` with detected capabilities and schema version,
     - materializes official byte-exact `assets/lucide/<name>.svg` files (with required ISC license header) from `assets/PocketLucideIcons-v0.525.0.json`,
     - produces a strict-parser-compatible `.zip` ready to import into SparkBuild.
   - If `sparkbuild_pack.py` exits non-zero, **fix every reported issue and re-run until exit code 0**. Never deliver an unvalidated `.zip`.

4. **Start the local live-preview workbench (MANDATORY in local desktop environments — on EVERY create or edit)**
   - **Never wait for the user to ask for a preview.** Most users do not know the local preview workbench exists unless you proactively start it and share the link after every build or edit.
   - Always launch (or reuse) the zero-dependency live-reload preview server in the background:
     ```bash
     python3 scripts/sparkbuild_preview.py <project_dir> --background
     ```
   - `--background` starts the preview server detached (or reuses the already-running server for the same `<project_dir>`), verifies it is accepting requests, prints the active `Workbench` URL (e.g. `http://127.0.0.1:4173/`), and exits immediately without blocking. (If your agent runtime kills detached child processes at the end of a shell call, run `python3 scripts/sparkbuild_preview.py <project_dir>` via your runtime's native background/daemon task tool instead.)
   - `sparkbuild_preview.py` injects the official SparkBuild browser runtime (`Pocket.data` IndexedDB + `Pocket` SDK) and on-the-fly official Lucide SVGs **in memory without modifying source files**, auto-reloads on save (CSS hot-swap or full reload), previews inside official iPhone / Android / iPad bezels and Desktop layout, runs live validation, prompts you to test on a real phone whenever a native capability is invoked (no mocks), exposes `GET /__sparkbuild__/logs` (or `--log-file`) for debugging runtime errors, and displays a Wi-Fi QR code (enabled by default; pass `--local` for localhost only) that installs directly into SparkBuild on iOS & Android via **My Apps → `+` → Scan QR Code**.

5. **Deliver clearly (ALWAYS include the local preview link in local desktop environments)**
   - **Always prominently provide the clickable local preview URL** (e.g. `http://127.0.0.1:4173/`) printed by `sparkbuild_preview.py` right in your reply on every create or edit, and tell the user they can open it to preview on desktop and scan the Wi-Fi QR code in SparkBuild (**My Apps → `+` → Scan QR Code**) to install directly on their phone.
   - Also provide the generated `.zip` file path (or download link in sandboxed chats), summarize what the mini-app does and any native permissions it will request on device, and note the fallback ZIP import flow (**My Apps → `+` → Import Project → Choose ZIP**, localized to the user's language).

---

## Non-Negotiable SparkBuild Rules

### Runtime & Web Compatibility
- **Plain HTML/CSS/JS only**: `index.html` must be a complete document (`<!DOCTYPE html>`, `<html>`, `<head>`, `<meta name="viewport" ...>`, `<body>`, `</body>`, `</html>`).
- **Classic scripts only**: NEVER use `<script type="module">`. Use ordinary `<script src="app.js"></script>` or inline `<script>...</script>` so offline `file://` exports work too.
- **No `<iframe>`**: Embedded `<iframe>` tags are rejected by the host.
- **Offline-first & HTTPS-only**: Prefer zero external dependencies. If a remote script or stylesheet is truly needed, it MUST use `https://` — `http://` and protocol-relative `//` URLs are rejected.
- **iOS 18 WebKit compatibility**: Avoid unsupported bleeding-edge JS/CSS features without fallbacks.
- **Safe ASCII paths only**: File paths must match `^[A-Za-z0-9_./-]+$` (no spaces, no Chinese/Unicode characters, no hidden `.dotfiles`, no `..`), with allowed extensions (`html`, `css`, `js`, `svg`, `json`, `txt`, `md`, `csv`, plus binary assets strictly inside `assets/`: `png`, `jpg`, `jpeg`, `gif`, `webp`, `heic`, `heif`, `tiff`, `tif`, `bmp`, `avif`, `ico`, `pdf`, `docx`).

### Mobile-First Layout & Safe Areas
- Pages render edge-to-edge under the status bar and SparkBuild's top-right capsule button.
- Always pad the top of the primary view with `var(--pocket-content-top, 16px)` and fixed bottom bars with `var(--pocket-safe-bottom, 0px)` — **keep fallback values** so the page also looks great in a desktop browser.
- Design responsively (fluid widths, flex/grid, no horizontal page scroll) so the app adapts across iPhone, Android phones, iPad/tablet, and desktop browsers.
- Touch-friendly controls: at least `44px` tap targets and `16px` input font size (prevents iOS Safari auto-zoom on focus).
- For multi-section apps (e.g. Records / Stats / Settings), prefer a clean fixed bottom tab bar (2–5 tabs) over one huge endlessly scrolling page. Single-purpose tools (timer, calculator, counter) need no tabs.
- Do not auto-focus inputs on initial load (avoid unexpected keyboard popups). Use clear in-page feedback/confirmations instead of spamming `alert()`.

### Pocket SDK & Native Capabilities
- `window.Pocket` is injected automatically by the host before project scripts execute. **Never** implement or bundle a fake `pocket.js` SDK file.
- Guard optional or browser-preview environments gracefully: check `window.Pocket` / `await Pocket.capabilities()` and show friendly in-page explanations when a native capability is unavailable.
- **Persistence**:
  - For user records/entries/logs/lists, use `Pocket.data` with `data/schema.json` (read `references/skills/data.md`). It persists in SQLite inside SparkBuild and transparently falls back to IndexedDB in browser exports.
  - Use `localStorage` only for lightweight UI preferences/state.
  - When updating existing apps, preserve storage keys, entity names, field definitions, and record IDs.
- **Strict API Prohibitions**:
  - NEVER call deprecated/removed APIs: `Pocket.health`, `Pocket.motion`, `Pocket.location`, `devicemotion`, `deviceorientation`, `Pocket.calendar.list`, `Pocket.calendar.update`, `Pocket.calendar.remove`.
  - NEVER call browser hardware APIs instead of Pocket SDK: `getUserMedia`, `MediaRecorder`, `navigator.geolocation`, browser `Notification`.
  - Trigger capture/permission APIs (camera, microphone, photos, contacts, auth, share, files) **only inside direct user click/tap handlers**, never on page load.

### Lucide Icons
- Reference icons using **complete literal paths** like `assets/lucide/plus.svg` (in `<img src="assets/lucide/plus.svg">` or CSS `mask: url("assets/lucide/plus.svg") center / contain no-repeat` with `background: currentColor`).
- **NEVER** build paths dynamically (`'assets/lucide/' + name + '.svg'` or `` `assets/lucide/${name}.svg` ``). For dynamic lists/categories, store the full literal string (`icon: 'assets/lucide/utensils.svg'`) or use an explicit lookup table mapping keys to full paths.
- **NEVER** load Lucide from a CDN, and never use `data-lucide="..."` or `lucide.createIcons()`.
- Do not hand-write SVG files inside `assets/lucide/` — let `sparkbuild_pack.py` populate the exact official SVGs from `PocketLucideIcons-v0.525.0.json`. (Custom bespoke SVG graphics outside `assets/lucide/`, such as `assets/logo.svg` or inline `<svg>`, are completely fine.)

### Manifest (`pocket.json`) & Launcher Icon
- Every SparkBuild ZIP must include `pocket.json` at the project root:
  ```json
  {
    "format": "pocket.app",
    "formatVersion": 2,
    "app": {
      "name": "Habit Tracker",
      "description": "Track daily habits and streaks offline",
      "icon": {
        "symbol": "flame",
        "color": "orange"
      }
    },
    "runtime": {
      "entry": "index.html",
      "sdkVersion": 2,
      "allowsPageZoom": false
    },
    "capabilities": {
      "required": [],
      "optional": []
    }
  }
  ```
- **Launcher Icon (`app.icon`) — match mobile SparkBuild**: Always choose a theme-appropriate official `symbol` and `color` from [`references/skills/icons.md`](references/skills/icons.md) (18 official colors × 257 official Lucide symbols) and set `app.icon` in `pocket.json`. `sparkbuild_pack.py pack` validates `app.icon` (or auto-selects a fitting icon if omitted) and embeds SparkBuild-compatible launcher-icon metadata (`pocket.info.json`) inside the `.zip` so imported mini-apps display the exact same gradient + white Lucide icon on iOS and Android as mini-apps created on mobile. (Never author `pocket.info.json` manually in the source folder.)
- Only list official capability IDs in `capabilities.required` / `capabilities.optional`:
  `camera`, `microphone`, `photos`, `files`, `notify`, `calendar`, `reminders`, `widgets`, `liveActivities`, `biometrics`, `contacts`, `ai`, `speech`, `alarms`.
- Do **not** add `data`, `media`, `haptics`, `ocr`, `share`, `open`, `screen`, `print`, `translate`, `vision`, or `scan` to `capabilities` (note: `Pocket.scan.*` uses `camera`; `Pocket.files.exportPDF` uses `files`; `Pocket.camera.recordVideo` uses `camera` + `microphone`; `Pocket.speech.transcribe` live dictation uses `speech` + `microphone`).
- If `Pocket.data` is used, include `"data": { "schema": "data/schema.json", "version": 1 }` matching `data/schema.json`'s `"version"`.
- `sparkbuild_pack.py pack` will auto-create or verify `pocket.json` for you, and you can also author it explicitly to set exact app name, description, and required vs optional capabilities.
