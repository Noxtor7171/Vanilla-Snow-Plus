#!/usr/bin/env python3
"""Prepare a new MC-version build of THIS resource-pack repo.

GitHub repo layout: src/<existing-version>/pack.mcmeta (one dir per variant).
Copies each variant dir to src/<variant>_<new-version>, bumps pack_format,
builds dist/<repo>_<variant>_<new-version>.zip. Safety: texture bytes and
paths must match the previous version (only pack.mcmeta may change).

Used by .github/workflows/auto-publish.yml as scripts/auto_version.py.
"""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

def snap(d):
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

    # Each existing version dir is a template (e.g. 1.1_1.21.9-26.3 or Balanced_1.21.9-26.3)
    templates = [p for p in src.iterdir() if p.is_dir() and (p / 'pack.mcmeta').exists()]
    if not templates:
        raise SystemExit('No source variant dirs with pack.mcmeta found in src/')

    for tpl in templates:
        # variant name = everything before the last '_' + game range; we replace
        # the trailing game range (1.21.9-26.3) with the new MC version.
        parts = tpl.name.rsplit('_', 1)
        variant = parts[0] if len(parts) == 2 else tpl.name
        new_name = f'{variant}_1.21.9-{args.new_version}'
        dst = src / new_name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(tpl, dst)

        # Safety: compare against template (only pack.mcmeta may change)
        a, b = snap(tpl), snap(dst)
        for k in set(a) | set(b):
            if k == 'pack.mcmeta':
                continue
            if a.get(k) != b.get(k):
                raise SystemExit(f'SAFETY: {tpl.name}: unexpected change in {k}')

        pm = dst / 'pack.mcmeta'
        data = json.loads(pm.read_text())
        data['pack']['pack_format'] = args.pack_format
        data['pack']['max_format'] = [args.pack_format]
        pm.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')

        out = dist / f'{root.name}_{new_name}.zip'
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(dst.rglob('*')):
                if p.is_file():
                    z.write(p, p.relative_to(dst))
        print(f'Built {out}')

if __name__ == '__main__':
    main()
