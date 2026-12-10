#!/usr/bin/env python3
"""Artifact dependencies and source revision snapshots."""
import hashlib
from pathlib import Path
import re
import subprocess
from common import digest, java_command, read_json, read_manifest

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


def dependency_errors(manifest, base):
    """Check declared caller/callee evidence; finding the relevant boundaries is a source audit."""
    audit = manifest.get('audits', {}).get('dependencies')
    if not audit:
        return ['Review caller/callee contracts and add audits.dependencies to the manifest']
    path = (base / audit).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        return ['Dependency audit must be a project artifact inside the manifest directory']
    review = read_json(path)
    if not isinstance(review, dict) or not isinstance(review.get('contracts'), list):
        return ['Dependency audit needs a contracts list']
    if not isinstance(review.get('scope'), str) or not review['scope'].strip():
        return ['Dependency audit needs the property or symptom and reviewed scope']
    if not review['contracts']:
        reason = review.get('no_boundaries')
        return [] if isinstance(reason, str) and reason.strip() else ['Explain why the reviewed scope has no relevant boundaries']
    errors = []
    for index, contract in enumerate(review['contracts'], 1):
        if not isinstance(contract, dict):
            errors.append(f'Contract {index} must be an object')
            continue
        for field in ('caller', 'callee', 'requires', 'provides', 'enforcement'):
            value = contract.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f'Contract {index} needs {field}')
        for field, declared in (('sources', manifest['source']['files']), ('actions', manifest['required_actions'])):
            names = contract.get(field)
            if not isinstance(names, list) or not names or any(name not in declared for name in names):
                errors.append(f'Contract {index} must link to scoped {field}')
    return errors


def snapshot(path, check_id=None):
    manifest, base = read_manifest(path), path.parent
    if check_id is not None:
        manifest['checks'] = [c for c in manifest['checks'] if c['id'] == check_id]
    files = artifact_paths(manifest, base)
    source = manifest['source']
    return dict(manifest=digest(path), engine={p.name: digest(p) for p in sorted(ROOT.iterdir()) if p.suffix in ('.py', '.sh')}, tools=java_command()[1],
                artifacts={f: digest(base / f) for f in files},
                source=source_state((base / source['root']).resolve(), source['files']))
