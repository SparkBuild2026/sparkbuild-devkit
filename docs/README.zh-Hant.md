# SparkBuild DevKit

[English](../README.md) · [简体中文](README.zh-Hans.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md)

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

適用於任意 AI 助理的 **SparkBuild** 通用開發規範、Pocket SDK 參考與零依賴打包工具，讓各類 AI 都能產出可直接匯入 iOS / Android 版 SparkBuild 的 `.zip` 工程包。

## 一句話設定（任意 AI）

把下面這句話傳給你正在使用的 AI：

> 請根據 `https://github.com/SparkBuild2026/sparkbuild-devkit.git` 為你的目前執行環境設定 SparkBuild 小程式開發環境，完成後告訴我接下來怎麼使用。

設定完成後，AI 會告訴你接下來如何用它製作小程式、開啟本機預覽（支援區網掃碼直裝）與打包 `.zip`。

## 匯入到 SparkBuild

1. 將產生的 `.zip` 傳送到手機（AirDrop、iCloud Drive、檔案傳輸等）。
2. 開啟 **SparkBuild** → **我的程式** → **`+`** → **匯入工程** → **選擇 ZIP**。

## 命令列（可選）

需要 Python 3.9+（僅使用標準函式庫，無第三方依賴）：

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "我的工具" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # 即時熱重載預覽工作台 + 同區網掃碼直裝到 SparkBuild
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./我的工具.zip
```

---

<sub>AI 助理請閱讀 [`AGENTS.md`](../AGENTS.md)、[`SKILL.md`](../SKILL.md) 或 [`llms.txt`](../llms.txt) 以進行環境設定與開發。· MIT 授權（[`LICENSE`](../LICENSE)）。</sub>
