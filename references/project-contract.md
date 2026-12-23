# SparkBuild Mini-App Project Contract (v2)

This document is the authoritative external specification matching SparkBuild's host validators (`RuntimeRules`, `ProjectManifest`, `ProjectDataSchema`, `HTMLReview`, `ProjectIconAssets`, `ProjectSourceImport`). Passing these rules guarantees smooth import on **both iOS and Android** SparkBuild apps.

---

## 1. Directory Structure

Minimal single-file project:

```text
index.html
pocket.json
```

Multi-file project with structured data and icons:

```text
index.html
styles.css
app.js
data/
  schema.json           # Required only when using Pocket.data
assets/
  lucide/
    plus.svg            # Populated by sparkbuild_pack.py from official Lucide JSON
    trash-2.svg
  hero.png              # Binary assets must live inside assets/
pocket.json
```

### Path Rules
- Relative paths only, using forward slashes `/`.
- Allowed characters: ASCII letters, digits, `_`, `-`, `.`, `/` (`^[A-Za-z0-9_./-]+$`).
- No leading `/` or `.`, no `..`, no `:`, no `//`, no path segment starting with `.`.
- Paths must be unique **case-insensitively** (`app.js` and `App.js` cannot coexist).
- Allowed text extensions: `html`, `css`, `js`, `svg`, `json`, `txt`, `md`, `csv`.
- Allowed binary extensions (MUST live under `assets/` and be non-empty): `png`, `jpg`, `jpeg`, `gif`, `webp`, `heic`, `heif`, `tiff`, `tif`, `bmp`, `avif`, `ico`, `pdf`, `docx`.
- Reserved host paths (never create manually): `pocket-runtime/`, `pocket.info.json`.

---

## 2. Manifest (`pocket.json`)

Required at the project root:

```json
{
  "format": "pocket.app",
  "formatVersion": 2,
  "app": {
    "name": "My Mini App",
    "description": "Concise summary of what this mini app does",
    "icon": {
      "symbol": "book-open",
      "color": "orange"
    }
  },
  "runtime": {
    "entry": "index.html",
    "sdkVersion": 2,
    "allowsPageZoom": false
  },
  "data": {
    "schema": "data/schema.json",
    "version": 1
  },
  "capabilities": {
    "required": [],
    "optional": []
  }
}
```

### Field Constraints
- `format`: MUST be `"pocket.app"`.
- `formatVersion`: MUST be `2`.
- `app.name`: MUST be a non-empty string. (For Chinese names, 2–5 characters look cleanest on the home grid.)
- `app.description`: string summarizing the app's purpose.
- `app.icon`: recommended object `{ "symbol": "<official-catalog-symbol>", "color": "<official-color-id>" }` matching SparkBuild's 257 official Lucide launcher symbols and 18 official gradient colors (`references/skills/icons.md`). `sparkbuild_pack.py pack` validates `app.icon` (auto-selecting a theme-matched fallback if omitted) and embeds dual-compatible `pocket.info.json` inside the `.zip` so both iOS and Android show the identical gradient + white Lucide launcher icon on import.
- `runtime.entry`: MUST be `"index.html"`.
- `runtime.sdkVersion`: MUST be `2`.
- `runtime.allowsPageZoom`: optional boolean (default `false`; omit or set `false` unless zooming is intentionally needed).
- `data`: omit completely if not using `Pocket.data`. When present:
  - `schema`: relative path to an existing `.json` file (conventionally `"data/schema.json"`).
  - `version`: positive integer strictly equal to `version` inside `data/schema.json`.
- `capabilities.required` & `capabilities.optional`:
  - Arrays of unique capability IDs (no duplicates across `required` and `optional`).
  - Allowed values (14 total):
    `camera`, `microphone`, `photos`, `files`, `notify`, `calendar`, `reminders`, `widgets`, `liveActivities`, `biometrics`, `contacts`, `ai`, `speech`, `alarms`.
  - APIs that require **no** capability entry: `Pocket.data`, `Pocket.media`, `Pocket.haptics`, `Pocket.ocr`, `Pocket.share`, `Pocket.open`, `Pocket.screen`, `Pocket.print`, `Pocket.translate`, `Pocket.vision`, `Pocket.capabilities()`.

---

## 3. Data Schema (`data/schema.json`)

Used whenever the project calls `Pocket.data.*`:

```json
{
  "version": 1,
  "entities": {
    "Entry": {
      "fields": {
        "title": { "type": "string", "required": true },
        "amount": { "type": "number", "minimum": 0, "default": 0 },
        "done": { "type": "boolean", "default": false },
        "tags": { "type": "stringArray", "default": [] },
        "photoId": { "type": "mediaRef", "default": null }
      },
      "indexes": [
        { "fields": ["createdAt"], "order": "desc" },
        { "fields": ["done", "createdAt"], "order": "desc" }
      ]
    }
  }
}
```

### Schema Validation Rules
- `version`: positive integer (`>= 1`) matching `pocket.json.data.version`.
- Entity names and field names: must match `^[A-Za-z][A-Za-z0-9_-]*$`.
- System fields (auto-managed by host, **forbidden** as user field names): `id`, `createdAt`, `updatedAt`, `revision`.
- Supported field `type` values: `string`, `number`, `boolean`, `stringArray`, `mediaRef`.
- Optional field constraints:
  - `required`: boolean (`true`/`false`).
  - `default`: must match `type` and satisfy `required`/`maxLength`/`maxItems`/`minimum`. For `mediaRef`, `default` may only be omitted or `null`.
  - `maxLength`: positive integer (for `string` or elements of `stringArray`). **Omit unless required by business logic** — the host has no implicit character quota.
  - `maxItems`: positive integer (for `stringArray`). **Omit unless required by business logic**.
  - `minimum`: finite number (for `number`).
- `indexes`: each index has non-empty `fields` referencing defined fields or system fields, and optional `order` (`"asc"` or `"desc"`).
- **Schema upgrades**: when editing an existing app, bump `version`, never drop or mutate existing fields, and give any newly added `required: true` field a valid `default`.

---

## 4. HTML, CSS & JavaScript Contract

### HTML Rules (`index.html` and any secondary `.html`)
- `index.html` must include `<!DOCTYPE html>`, `<html>`, `<head>...</head>`, `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">`, `<body>...</body>`, and `</html>`.
- **No `<script type="module">`** anywhere in the project.
- **No `<iframe>`** anywhere in HTML.
- Local `<script src="...">` must resolve inside the project to an existing `.js` file (exact case match).
- Local `<link rel="stylesheet" href="...">` must resolve inside the project to an existing `.css` file (exact case match).
- Remote script/stylesheet URLs must begin with `https://` (`http://` and `//` are rejected).
- Every `.json` file in the project must contain valid JSON.
- Every `.js` file and inline `<script>` block must be valid classic JavaScript (compatible with iOS 18 WebKit / JavaScriptCore).

### Host CSS Variables (Edge-to-Edge Layout)
SparkBuild injects these CSS custom properties on `:root` (when opened in a plain browser, capsule values are `0px`):

| Variable | Purpose | Recommended Usage |
| :--- | :--- | :--- |
| `--pocket-content-top` | Clears status bar + SparkBuild top-right capsule | `padding-top: var(--pocket-content-top, 16px);` |
| `--pocket-safe-top` | System top safe-area inset | `var(--pocket-safe-top, 0px)` |
| `--pocket-safe-bottom` | System bottom safe-area inset (home indicator) | `padding-bottom: calc(12px + var(--pocket-safe-bottom, 0px));` |
| `--pocket-safe-left` / `--pocket-safe-right` | Horizontal safe areas (landscape/notches) | `var(--pocket-safe-left, 0px)` |
| `--pocket-capsule-top` / `height` / `width` / `right` | Top-right floating host capsule geometry | Avoid placing fixed buttons in the top-right capsule zone |

### Lucide Icons
- Use complete literal paths: `assets/lucide/<icon-name>.svg`.
- Colorizable icon pattern with CSS mask:
  ```css
  .icon {
    display: inline-block;
    width: 20px;
    height: 20px;
    background: currentColor;
    -webkit-mask: url("assets/lucide/plus.svg") center / contain no-repeat;
    mask: url("assets/lucide/plus.svg") center / contain no-repeat;
  }
  ```
- Forbidden patterns:
  - Dynamic path assembly (`'assets/lucide/' + name + '.svg'`, `` `assets/lucide/${name}.svg` ``)
  - Lucide CDN links (`unpkg.com/lucide`, `cdn.jsdelivr.net/.../lucide...`)
  - `<i data-lucide="...">` or `lucide.createIcons()`
- `sparkbuild_pack.py` automatically writes the exact official SVG (including the Lucide v0.525.0 ISC license comment) for every referenced icon.

### Deprecated & Unsupported APIs (Forbidden)
Do not generate code referencing:
- `Pocket.health`, `Pocket.motion`, `Pocket.location`
- `devicemotion`, `deviceorientation`, `DeviceMotionEvent`, `DeviceOrientationEvent`
- `Pocket.calendar.list`, `Pocket.calendar.update`, `Pocket.calendar.remove` (Calendar only supports user-confirmed `Pocket.calendar.addEvent`)
- `navigator.mediaDevices.getUserMedia`, `MediaRecorder`, `navigator.geolocation`, `window.Notification`

---

## 5. ZIP Packaging Rules

SparkBuild iOS uses a strict built-in ZIP reader:
- UTF-8 file names, no encryption, compression method `0` (Store) or `8` (Deflate) only.
- Valid CRC-32 and uncompressed sizes matching local and central headers.
- No symlinks, no overlapping entries, no `..` or absolute paths.
- Exclude OS/VCS artifacts (`.DS_Store`, `__MACOSX/`, `.git/`, `node_modules/`).
- Place project files at the archive root (or inside at most one single enclosing folder).

Always package with `sparkbuild_pack.py pack` to satisfy every ZIP and source check automatically.
