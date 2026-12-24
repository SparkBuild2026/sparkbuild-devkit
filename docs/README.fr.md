# SparkBuild DevKit

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · **Français**

[![Works with SparkBuild](https://img.shields.io/badge/Works%20with-SparkBuild-08aa7f)](https://apps.apple.com/app/id6821768303)

Spécification universelle, référence Pocket SDK et outil d'empaquetage ZIP sans dépendance permettant à **tout agent IA** de créer des mini-apps directement importables dans **SparkBuild** sur iOS et Android.

## Configuration rapide (toute IA)

Envoyez ce message à votre assistant IA :

> Configure l'environnement de développement de mini-apps SparkBuild pour ton environnement d'exécution actuel à partir de `https://github.com/SparkBuild2026/sparkbuild-devkit.git`. Une fois la configuration terminée, indique-moi comment l'utiliser ensuite.

Une fois configurée, l'IA vous expliquera comment créer des mini-apps, ouvrir l'aperçu local (avec installation par QR Wi-Fi) et générer des archives `.zip`.

## Importer dans SparkBuild

1. Transférez le fichier `.zip` généré sur votre téléphone (AirDrop, iCloud Drive, Fichiers, etc.).
2. Ouvrez **SparkBuild** → **Mes apps** → **`+`** → **Importer un projet** → **Choisir le ZIP**.

## CLI (optionnel)

Nécessite Python 3.9+ (bibliothèque standard uniquement) :

```bash
python3 scripts/sparkbuild_pack.py init ./my-app --name "My App" --template data
python3 scripts/sparkbuild_preview.py ./my-app --open        # Aperçu temps réel + installation directe par QR Wi-Fi dans SparkBuild
python3 scripts/sparkbuild_pack.py validate ./my-app
python3 scripts/sparkbuild_pack.py pack ./my-app -o ./My-App.zip
```

---

<sub>Agents IA : consultez [`AGENTS.md`](../AGENTS.md), [`SKILL.md`](../SKILL.md) ou [`llms.txt`](../llms.txt) pour la configuration et les règles de développement. · Licence MIT ([`LICENSE`](../LICENSE)).</sub>
