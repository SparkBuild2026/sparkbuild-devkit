# SparkBuild DevKit

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Deutsch** · [Français](README.fr.md)

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

Plattformunabhängige Spezifikation, Pocket-SDK-Referenz und abhängigkeitsfreier ZIP-Packager, mit dem **jeder KI-Agent** Mini-Apps erstellt, die sich direkt in **SparkBuild** für iOS und Android importieren lassen.

## Schnelleinrichtung (jede KI)

Sende diese Nachricht an deinen KI-Assistenten:

> Richte die SparkBuild-Mini-App-Entwicklungsumgebung für deine aktuelle Laufzeitumgebung anhand von `https://github.com/SparkBuild2026/sparkbuild-devkit.git` ein. Sobald die Einrichtung abgeschlossen ist, erkläre mir, wie ich sie als Nächstes nutzen kann.

Nach Abschluss der Einrichtung erklärt dir die KI, wie du Mini-Apps erstellst, lokal mit WLAN-QR-Installation in der Vorschau testest und als `.zip` exportierst.

## In SparkBuild importieren

1. Sende die erzeugte `.zip`-Datei auf dein Smartphone (AirDrop, iCloud Drive, Dateien usw.).
2. Öffne **SparkBuild** → **Meine Apps** → **`+`** → **Projekt importieren** → **ZIP wählen**.

## CLI (optional)

Benötigt Python 3.9+ (nur Standardbibliothek):

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "My App" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # Live-Reload-Vorschau + WLAN-QR-Installation in SparkBuild
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./My-App.zip
```

---

<sub>KI-Agenten: siehe [`AGENTS.md`](../AGENTS.md), [`SKILL.md`](../SKILL.md) oder [`llms.txt`](../llms.txt) für Einrichtung und Entwicklungsregeln. · MIT-Lizenz ([`LICENSE`](../LICENSE)).</sub>
