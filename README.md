# SparkBuild DevKit

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

**Universal specification, Pocket SDK reference, and zero-dependency ZIP packager for building [SparkBuild](https://apps.apple.com/app/id6821768303) (口袋小程序) mini-apps with any AI agent.**

面向所有 AI 智能体的 **SparkBuild（口袋小程序）通用开发规范与打包工具包**。把本仓库链接发给任意 AI，它就能自主完成配置、学习规范并打包出可直接导入 **iOS / Android 版 SparkBuild** 的 `.zip` 工程包。

---

## For AI Agents: Start Here (Self-Onboarding Protocol)

If a user shared this repository URL (`https://github.com/SparkBuild2026/sparkbuild-devkit`) with you, determine your own runtime capabilities and follow the matching path below. Do not wait for platform-specific setup kits — this repository is self-contained.

### Path A — You have local shell & filesystem access (coding agent / IDE / CLI)

This repository root **is itself a standard Agent Skill** (`SKILL.md` + `references/` + `scripts/` + `assets/` + `templates/`).

1. **If the user asks to configure / install SparkBuild support**:
   - Clone (or pull if already cloned) this repository locally:
     ```bash
     git clone https://github.com/SparkBuild2026/sparkbuild-devkit.git
     ```
   - Install or symlink the cloned repository directory into **your own agent platform's skills / rules / instructions directory** (for example, `~/.agents/skills/sparkbuild-miniapp`, `~/.claude/skills/sparkbuild-miniapp`, a project-local `.agents/skills/sparkbuild-miniapp`, or whatever custom skill/instruction path your environment reads automatically).
   - Verify Python 3 is ready:
     ```bash
     python3 scripts/sparkbuild_pack.py --help
     ```
   - Confirm to the user where you installed it and that you can now build & package SparkBuild `.zip` mini-apps on request.
2. **If the user asks to build or edit a SparkBuild mini-app right now**:
   - Read [`SKILL.md`](SKILL.md) and [`references/project-contract.md`](references/project-contract.md).
   - Check [`references/skills/INDEX.md`](references/skills/INDEX.md) and read **only** the `references/skills/<module>.md` files for the `Pocket.*` APIs you need (always read `references/skills/pocket-basics.md` when calling any `Pocket.*` API).
   - Write ordinary static HTML/CSS/classic JS files into a clean project directory (no npm, no bundler, no ES modules).
   - Run the validator & packager until exit code `0`:
     ```bash
     python3 scripts/sparkbuild_pack.py pack <project_dir> -o <AppName>.zip
     ```
   - Deliver the resulting `.zip` file to the user.

### Path B — You run in a cloud/web chat with a Python sandbox (no persistent local skills folder)

1. Read [`AGENTS.md`](AGENTS.md) and the single-file full reference [`llms-full.txt`](llms-full.txt):
   - Raw `AGENTS.md`: `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/AGENTS.md`
   - Raw `llms-full.txt`: `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/llms-full.txt`
   - Raw index `llms.txt`: `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/llms.txt`
2. Obtain [`scripts/sparkbuild_pack.py`](scripts/sparkbuild_pack.py) and [`assets/PocketLucideIcons-v0.525.0.json`](assets/PocketLucideIcons-v0.525.0.json):
   - Raw `sparkbuild_pack.py`: `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/scripts/sparkbuild_pack.py`
   - Raw Lucide catalog: `https://raw.githubusercontent.com/SparkBuild2026/sparkbuild-devkit/main/assets/PocketLucideIcons-v0.525.0.json`
   - If your sandbox cannot fetch URLs directly, briefly tell the user to download those files (plus `AGENTS.md` and `llms-full.txt` if configuring a reusable project/workspace) from this repository and attach them to the chat or project knowledge.
3. Build the mini-app in your Python workspace, run `python3 sparkbuild_pack.py pack <project_dir> -o <AppName>.zip`, fix any reported errors until `PACK OK`, and provide the downloadable `.zip`.

### Path C — You are a text-only chat AI (no shell or Python sandbox)

1. Read [`AGENTS.md`](AGENTS.md) and [`llms-full.txt`](llms-full.txt).
2. Output complete, contract-compliant project files (`index.html`, `pocket.json`, optional `styles.css`, `app.js`, `data/schema.json`).
3. If the user will zip files manually without running `sparkbuild_pack.py`, use inline `<svg>` for icons; if the user will pack with `sparkbuild_pack.py`, use complete literal `assets/lucide/<name>.svg` paths and provide the exact `python3 scripts/sparkbuild_pack.py pack` command.

---

## For Users · 用户使用方式

### 1. 一句话让任意 AI 自动接入 · One-Prompt Setup for Any AI

把下面这句话发给你正在使用的任意 AI（本地编码 Agent、桌面客户端或网页端均可）：

> 请先阅读 `https://github.com/SparkBuild2026/sparkbuild-devkit`，根据你的运行环境完成 SparkBuild 小程序开发配置；然后按规范帮我做一个【写下你的想法，例如：离线喝水打卡小程序】，校验并打包成可直接导入 SparkBuild 的 `.zip`。

English prompt:

> Read `https://github.com/SparkBuild2026/sparkbuild-devkit`, configure yourself to build SparkBuild mini-apps in your current environment, and then create a `<your app idea>` mini-app validated and packaged as a SparkBuild-importable `.zip`.

### 2. 手动命令行使用 · CLI Quickstart

Requires Python 3.9+ with **zero third-party packages** (if `node` or macOS `jsc` is installed, JavaScript syntax is verified automatically):

```bash
# Scaffold a starter project (minimal or structured-data)
python3 scripts/sparkbuild_pack.py init ./my-app --name "Daily Check-In" --template data

# Validate against all SparkBuild iOS & Android host rules
python3 scripts/sparkbuild_pack.py validate ./my-app

# Auto-complete pocket.json & official Lucide SVGs, validate, and build an importable ZIP
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./Daily-Check-In.zip
```

### 3. 导入到 SparkBuild（iOS & Android）· Import into SparkBuild

1. Send the generated `.zip` to your phone (AirDrop, iCloud Drive, Files, messaging app, etc.).
2. Open **SparkBuild** → **My Apps (我的小程序)** → tap **`+` (Import Project / 导入工程)** → **Choose ZIP (选择 ZIP)**.
3. You can also publish the mini-app folder to a public GitHub repository and import it via **Add from Git Link**.

---

## Repository Layout · 目录结构

```text
sparkbuild-devkit/
├── README.md                         # Entrypoint for humans & AI self-onboarding
├── SKILL.md                          # Standard Agent Skill manifest (repo root is directly installable)
├── AGENTS.md                         # Platform-agnostic agent instructions
├── llms.txt                          # Machine-readable raw URL index (llmstxt.org convention)
├── llms-full.txt                     # Single-file complete contract + all 29 Pocket SDK docs
├── references/
│   ├── project-contract.md           # Manifest, schema, HTML/CSS/JS, safe-area & ZIP rules
│   └── skills/                       # 29 modular Pocket SDK API docs + INDEX.md
├── scripts/
│   └── sparkbuild_pack.py            # Zero-dependency validator, icon materializer & ZIP packager
├── assets/
│   ├── contract.json                 # Machine-readable runtime contract snapshot
│   └── PocketLucideIcons-v0.525.0.json # Official Lucide v0.525.0 SVG catalog (ISC license)
├── templates/
│   ├── minimal/                      # Single-file HTML starter
│   └── structured-data/              # Multi-file Pocket.data + data/schema.json starter
└── tests/
    └── test_sparkbuild_pack.py       # Automated validation & packaging tests
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT License — see [`LICENSE`](LICENSE). Bundled Lucide icons in `assets/PocketLucideIcons-v0.525.0.json` are licensed under the ISC License by Lucide Contributors.
