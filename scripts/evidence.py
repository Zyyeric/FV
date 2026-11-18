#!/usr/bin/env python3
"""Artifact dependencies and source revision snapshots."""
import hashlib
from pathlib import Path
import re
import subprocess
from common import digest, java_command, read_manifest

ROOT = Path(__file__).resolve().parent

def source_state(root, files):
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    if not re.fullmatch(r'[0-9a-f]{40,64}', commit):
        raise ValueError('Source repository needs a real base commit')
    hashes = {f: digest(root / f) for f in files}
    diff = subprocess.check_output(['git', 'diff', '--binary', 'HEAD', '--', *files], cwd=root)
    return dict(commit=commit, files=hashes, diff_sha256=hashlib.sha256(diff).hexdigest())


def artifact_paths(manifest, base):
    paths = set(manifest['inputs']) | {'spec.md', manifest['model']}
    for check in manifest['checks']:
        for key in ('spec', 'config', 'trace', 'mapping', 'provenance'):
            if key in check:
                paths.add(check[key])
        if 'spec' in check:
            paths.update(str(p.relative_to(base)) for p in (base / check['spec']).parent.glob('*.tla'))
    paths.update(manifest['audits'].values())
    paths.add(manifest['accepted']['review']['path'])
    for finding in manifest.get('classifications', []):
        paths.add(finding['evidence'])
    for value in paths:
        if not (base / value).resolve().is_relative_to(base):
            raise ValueError(f'Artifact must be inside manifest directory: {value}')
    return sorted(paths)


def snapshot(path):
    manifest, base = read_manifest(path), path.parent
    files = artifact_paths(manifest, base)
    source = manifest['source']
    return dict(manifest=digest(path), engine={p.name: digest(p) for p in sorted(ROOT.iterdir()) if p.suffix in ('.py', '.sh')}, tools=java_command()[1],
                artifacts={f: digest(base / f) for f in files},
                source=source_state((base / source['root']).resolve(), source['files']))
