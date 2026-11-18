#!/usr/bin/env python3
"""Package a project-specific verification skill and verify the copied artifacts."""
import argparse
import os
from pathlib import Path
import re
import shutil
import sys
from common import read_manifest, run_cli, write_json
from evidence import ROOT, artifact_paths
from run_checks import suite
from check_convergence import gate

def package(path, results, out):
    verdict = gate(path, results)
    if verdict['exit_code']:
        raise ValueError('Cannot package incomplete evidence: ' + '; '.join(verdict['errors']))
    if out.exists():
        raise ValueError('Package destination already exists; choose a new version')
    manifest, base = read_manifest(path), path.parent
    project = manifest['project']
    if not re.fullmatch(r'[a-z0-9-]+', project):
        raise ValueError('Project name must be lowercase letters, digits and hyphens')
    artifacts = out / 'artifacts'
    artifacts.mkdir(parents=True)
    for item in artifact_paths(manifest, base):
        target = artifacts / item
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base / item, target)
    manifest['source']['root'] = os.path.relpath((base / manifest['source']['root']).resolve(), artifacts)
    write_json(artifacts / 'manifest.json', manifest)
    shutil.copytree(ROOT, out / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    (out / 'SKILL.md').write_text(f'''---
name: verify-{project}
description: Verify changes to {project} using its accepted specification, TLC model and real execution traces.
---

Read artifacts/spec.md, artifacts/manifest.json and its source/atomicity audits for
requirements, bounds, assumptions, source mappings and limitations. The source
scope is exactly manifest.source.files. Compare those files with the recorded
source snapshot in artifacts/evidence/packaged/results.json before accepting drift.

From this skill directory run:

```sh
run_dir="artifacts/evidence/run-$(date +%Y%m%d-%H%M%S)"
python3 scripts/check_convergence.py artifacts/manifest.json --out "$run_dir"
```

Needs Python 3.10+, Java 11+, and TLA2TOOLS. No MCP server. Commands and timeouts
for reproduction and regressions are in the manifest. Preserve original findings
and raw logs. Regenerate real traces after source changes using the recorded
collector commands; update source annotations and audit atomicity. Never edit traces
to match the model. A changed artifact invalidates prior results. Resolve model drift
versus code defects, rerun the full suite and gate, and retain the new report.
Do not weaken accepted properties or baseline bounds. Semantic changes in the
user-intent workflow require renewed explicit user approval. Model violations alone
do not confirm real bugs; reproduce through actual code paths. Repairs require the
original reproduction, regression tests, conformance and model checks. Do not merge
a repair automatically. Observed conformance and bounded TLC are limited evidence.
''')
    suite(artifacts / 'manifest.json', artifacts / 'evidence/packaged')
    verdict = gate(artifacts / 'manifest.json', artifacts / 'evidence/packaged/results.json')
    write_json(out / 'validation.json', verdict)
    return dict(status='PACKAGED' if verdict['exit_code'] == 0 else 'INCOMPLETE',
                path=str(out), exit_code=verdict['exit_code'], verification=verdict)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    sys.exit(run_cli(parser, lambda args: package(args.manifest, args.results, args.out)))
