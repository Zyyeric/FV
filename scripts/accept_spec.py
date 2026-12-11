#!/usr/bin/env python3
"""Record approval evidence and protect accepted requirements and formal properties."""
import argparse
import hashlib
from pathlib import Path
import re
import sys
from common import digest, read_manifest, run_cli, write_json
from incident import scope_digest

def property_definition(path, name):
    text = Path(path).read_text()
    # Properties must be top-level, non-parameterized definitions. Preserve their full body.
    match = re.search(r'^' + re.escape(name) + r'\s*==', text, re.M)
    if not match:
        raise ValueError(f'Missing top-level property {name} in {path}')
    end = re.search(r'^\w+(?:\([^\n]*\))?\s*==|^={4,}', text[match.end():], re.M)
    if not end:
        raise ValueError(f'Unterminated property {name}')
    return hashlib.sha256(text[match.start():match.end() + end.start()].strip().encode()).hexdigest()


def acceptance_errors(manifest, base, incident_id=None):
    accepted = manifest['accepted']
    errors = []
    if digest(base / 'spec.md') != accepted['spec_sha256']:
        errors.append('spec.md differs from accepted requirements; review and accept again')
    if not accepted['properties']:
        errors.append('No accepted properties')
    for name, definition in accepted['properties'].items():
        if property_definition(base / definition['file'], name) != definition['sha256']:
            errors.append(f'Accepted property changed: {name}')
    review = accepted['review']
    if not (base / review['path']).read_text().strip() or digest(base / review['path']) != review['sha256']:
        errors.append('Missing or changed approval/review evidence')
    if manifest['workflow'] == 'user-intent-driven' and review['by'] != 'user':
        errors.append('User-intent workflow requires recorded explicit user approval')
    if manifest['workflow'] == 'diagnose' and review['by'] != 'user':
        errors.append('Diagnosis requires explicit user approval of the causal scope')
    for check in manifest['checks']:
        if check['mode'] != 'incident' or (incident_id is not None and check['id'] != incident_id):
            continue
        previous = accepted.get('incident_scopes', {}).get(check['id'])
        if review['by'] != 'user' or previous != scope_digest(manifest, base, check):
            errors.append(f"Obtain user approval of the current incident scope for {check['id']} and record it with accept_spec.py")
    return errors


def accept(path, review, by, properties):
    manifest, base = read_manifest(path), path.parent
    if manifest['workflow'] == 'user-intent-driven' and by != 'user':
        raise ValueError('Record explicit user approval; an agent cannot approve user intent')
    if manifest['workflow'] == 'diagnose' and by != 'user':
        raise ValueError('Diagnosis requires explicit user approval of the causal scope')
    if not review.read_text().strip():
        raise ValueError('Review evidence is empty')
    manifest['accepted'] = dict(spec_sha256=digest(base / 'spec.md'),
        review=dict(path=str(review.relative_to(base)), sha256=digest(review), by=by),
        properties={name: dict(file=manifest['model'], sha256=property_definition(base / manifest['model'], name)) for name in properties})
    cases = [check for check in manifest['checks'] if check['mode'] == 'incident']
    if cases and by == 'user':
        manifest['accepted']['incident_scopes'] = {
            check['id']: scope_digest(manifest, base, check) for check in cases}
    write_json(path, manifest)
    return {'status': 'ACCEPTANCE_RECORDED', 'review': str(review)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--by', choices=['user', 'agent'], required=True)
    parser.add_argument('--property', action='append', required=True)
    sys.exit(run_cli(parser, lambda args: accept(args.manifest, args.review, args.by, args.property)))
