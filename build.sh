#!/usr/bin/env sh
# Package the unpacked source in src/ as a Minecraft resource pack.
set -eu
cd "$(dirname "$0")"
VERSION="${1:-$(basename "$(find src -mindepth 1 -maxdepth 1 -type d | head -1)")}"
mkdir -p dist
rm -f "dist/$VERSION.zip"
python3 - "$VERSION" <<'PY'
import sys, zipfile
from pathlib import Path
name = sys.argv[1]
root = Path('src') / name
out = Path('dist') / f'{name}.zip'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to(root))
print(out)
PY
