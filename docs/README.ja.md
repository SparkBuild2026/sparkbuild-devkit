# SparkBuild DevKit

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · **日本語** · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md)

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

あらゆる AI エージェント向けの **SparkBuild** 共通開発仕様・Pocket SDK リファレンス・依存関係ゼロの ZIP パッケージャーです。iOS / Android 版 SparkBuild にそのまま読み込める `.zip` プロジェクトを作成できます。

## かんたんセットアップ（任意の AI）

お使いの AI アシスタントに次のメッセージを送ってください：

> `https://github.com/SparkBuild2026/sparkbuild-devkit.git` をもとに、現在の実行環境に合わせて SparkBuild ミニアプリの開発環境を設定してください。設定が完了したら、次の使い方を教えてください。

設定が完了すると、AI からミニアプリの作成方法、ローカルプレビュー（同一Wi-FiのQR導入対応）、`.zip` の書き出し手順が案内されます。

## SparkBuild への読み込み

1. 生成された `.zip` をスマートフォンへ送ります（AirDrop、iCloud Drive、ファイル転送など）。
2. **SparkBuild** を開き、**マイアプリ** → **`+`** → **プロジェクトを読み込む** → **ZIP を選択** をタップします。

## CLI（任意）

Python 3.9 以上が必要です（標準ライブラリのみ）：

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "My App" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # ライブリロードプレビュー＋Wi-Fi QR で SparkBuild へ直接インストール
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./My-App.zip
```

---

<sub>AI エージェントは [`AGENTS.md`](../AGENTS.md)、[`SKILL.md`](../SKILL.md)、または [`llms.txt`](../llms.txt) を参照してください。· MIT License（[`LICENSE`](../LICENSE)）。</sub>
