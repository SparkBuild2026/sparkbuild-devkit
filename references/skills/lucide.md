# lucide

Use local assets/lucide/name.svg; the host provides official SVGs and license. Common names: plus, save, pencil, trash-2, image, camera, mic, house, search, calendar, clock, chevron-left, check, x. CSS mask URLs in a stylesheet resolve relative to its directory. No icon CDN or icon JS is necessary.

> **External packaging note**: Do not hand-write SVG files under `assets/lucide/`. Write complete literal paths like `assets/lucide/plus.svg` in HTML/CSS/JS, then run `python3 scripts/sparkbuild_pack.py pack <dir>` to materialize the exact ISC-licensed official SVGs.
