#!/usr/bin/env python3
"""Prepare a new MC-version build of THIS resource-pack repo.

Reads pack.mcmeta version from src/, bumps pack_format/max_format to PF,
rebuilds dist/*.zip with the new version in the filename. Safety check:
texture bytes and file paths must match the previous release (only pack.mcmeta
format may differ), otherwise abort.

Used by .github/workflows/auto-publish.yml as scripts/auto_version.py.
"""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

def snapshot(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(d).rglob('*')) if p.is_file()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new-version', required=True)
    ap.add_argument('--pack-format', type=int, required=True)
    args = ap.parse_args()

    root = Path.cwd()
    src = root / 'src'
    dist = root / 'dist'
    dist.mkdir(exist_ok=True)

    # Safety: compare against previous built zips (if any)
    old_zips = sorted(dist.glob('*.zip'))
    if old_zips:
        with zipfile.ZipFile(old_zips[-1]) as z:
            baseline = {n: hashlib.sha256(z.read(n)).hexdigest()
                        for n in z.namelist() if not n.endswith('/')}
        current = snapshot(src)
        for path in sorted(set(baseline) | set(current)):
            if path == 'pack.mcmeta':
                continue
            if baseline.get(path) != current.get(path):
                raise SystemExit(f'SAFETY: content changed: {path} (only pack.mcmeta may change)')

    pm = src / 'pack.mcmeta'
    data = json.loads(pm.read_text())
    data['pack']['pack_format'] = args.pack_format
    data['pack']['max_format'] = [args.pack_format]
    pm.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')

    # Build zip named <repo>_<version>.zip (one per repo; variants in src handled by build.sh)
    out = dist / f'{root.name}_{args.new_version}.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(src))
    print(f'Built {out}')

if __name__ == '__main__':
    main()
