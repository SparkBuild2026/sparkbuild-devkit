# SparkBuild DevKit

**English** · [简体中文](docs/README.zh-Hans.md) · [繁體中文](docs/README.zh-Hant.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Deutsch](docs/README.de.md) · [Français](docs/README.fr.md)

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

Universal specification, Pocket SDK reference, and zero-dependency ZIP packager that lets **any AI agent** build mini-apps ready to import directly into **SparkBuild** on iOS and Android.

## Quick Setup (Any AI)

Send this message to your AI assistant:

> Configure the SparkBuild mini-app development environment for your current runtime using `https://github.com/SparkBuild2026/sparkbuild-devkit.git`. Once setup is complete, tell me how to use it next.

After setup finishes, your AI will tell you how to start building mini-apps, previewing them locally (with Wi-Fi QR install), and exporting `.zip` packages.

## Import into SparkBuild

1. Send the generated `.zip` file to your phone (AirDrop, iCloud Drive, Files, etc.).
2. Open **SparkBuild** → **My Apps** → **`+`** → **Import Project** → **Choose ZIP**.

## CLI (Optional)

Requires Python 3.9+ (standard library only):

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "My App" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # Live-reload workbench + Wi-Fi QR install into SparkBuild
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./My-App.zip
```

---

<sub>AI agents: read [`AGENTS.md`](AGENTS.md), [`SKILL.md`](SKILL.md), or [`llms.txt`](llms.txt) for setup and development rules. · MIT License ([`LICENSE`](LICENSE)).</sub>
