# SparkBuild DevKit

[English](../README.md) · **简体中文** · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md)

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

面向任意 AI 智能体的 **SparkBuild** 通用开发规范、Pocket SDK 参考与零依赖打包工具，让各类 AI 都能产出可直接导入 iOS / Android 版 SparkBuild 的 `.zip` 工程包。

## 一句话配置（任意 AI）

把下面这句话发给你正在使用的 AI：

> 请根据 `https://github.com/SparkBuild2026/sparkbuild-devkit.git` 为你的当前运行环境配置 SparkBuild 小程序开发环境，完成后告诉我接下来怎么使用。

配置完成后，AI 会主动告诉你接下来如何用它制作小程序、打开本地预览（支持局域网扫码直装）以及打包 `.zip`。

## 导入到 SparkBuild

1. 将生成的 `.zip` 发送到手机（AirDrop、iCloud Drive、文件传输等）。
2. 打开 **SparkBuild** → **我的程序** → **`+`** → **导入工程** → **选择 ZIP**。

## 命令行（可选）

需要 Python 3.9+（仅使用标准库，零第三方依赖）：

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "我的工具" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # 实时热重载预览工作台 + 同局域网扫码直装到 SparkBuild
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./我的工具.zip
```

---

<sub>AI 智能体请阅读 [`AGENTS.md`](../AGENTS.md)、[`SKILL.md`](../SKILL.md) 或 [`llms.txt`](../llms.txt) 完成配置与开发。· MIT 许可（[`LICENSE`](../LICENSE)）。</sub>
