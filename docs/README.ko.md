# SparkBuild DevKit

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · **한국어** · [Deutsch](README.de.md) · [Français](README.fr.md)

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

모든 AI 에이전트가 iOS 및 Android용 **SparkBuild**에 바로 가져올 수 있는 `.zip` 미니앱 프로젝트를 만들 수 있도록 제공하는 공통 개발 규격, Pocket SDK 레퍼런스, 무의존성 패키징 도구입니다.

## 빠른 설정 (모든 AI 지원)

사용 중인 AI 어시스턴트에 아래 문장을 그대로 보내세요:

> `https://github.com/SparkBuild2026/sparkbuild-devkit.git` 을 기반으로 현재 실행 환경에 맞게 SparkBuild 미니앱 개발 환경을 구성해 주세요. 설정이 끝나면 앞으로 어떻게 사용하면 되는지 알려 주세요.

설정이 완료되면 AI가 미니앱 생성, 로컬 미리보기(Wi-Fi QR 설치 지원) 및 `.zip` 패키징 사용 방법을 안내해 줍니다.

## SparkBuild로 가져오기

1. 생성된 `.zip` 파일을 휴대폰으로 전송합니다 (AirDrop, iCloud Drive, 파일 전송 등).
2. **SparkBuild**를 열고 **내 앱** → **`+`** → **프로젝트 가져오기** → **ZIP 선택**을 누릅니다.

## CLI (선택 사항)

Python 3.9+ 필요 (표준 라이브러리만 사용):

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "My App" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # 실시간 라이브 프리뷰 + Wi-Fi QR로 SparkBuild에 바로 설치
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./My-App.zip
```

---

<sub>AI 에이전트는 [`AGENTS.md`](../AGENTS.md), [`SKILL.md`](../SKILL.md) 또는 [`llms.txt`](../llms.txt)를 참조하세요. · MIT 라이선스 ([`LICENSE`](../LICENSE)).</sub>
