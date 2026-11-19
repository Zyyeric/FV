#!/usr/bin/env python3
"""Exercise setup and doctor from an installed copy; retain all CLI evidence."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    checkout = out / 'FV checkout'
    for directory in ('skills', 'scripts', 'workflows', 'templates'):
        shutil.copytree(REPO / directory, checkout / directory, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(REPO / 'SKILL.md', checkout / 'SKILL.md')
    config = out / 'Claude config'
    skill = config / 'skills' / 'fv'
    entry = checkout
    target = out / 'target repository'
    target.mkdir()
    env = dict(os.environ, XDG_CACHE_HOME=str(out / 'tool cache'), CLAUDE_CONFIG_DIR=str(config))
    for key in ('TLA2TOOLS', 'COMMUNITY_MODULES'):
        env.pop(key, None)
    checks = []

    def cli(label, script, expected=0, overrides=None):
        command = [sys.executable, str(entry / 'scripts' / script), '--out', str(out / label)]
        process = subprocess.run(command, cwd=target, env=env | (overrides or {}),
                                 capture_output=True, text=True, timeout=180)
        (out / f'{label}.stdout.json').write_text(process.stdout)
        (out / f'{label}.stderr.log').write_text(process.stderr)
        assert process.returncode == expected, (label, process.stdout, process.stderr)
        result = json.loads(process.stdout)
        checks.append(dict(name=label, command=command, exit=process.returncode, status=result['status']))
        print(f'PASS {label}', flush=True)
        return result

    assert cli('missing-tools', 'doctor.py', 2)['status'] == 'BLOCKED'
    jar = out / 'tool cache/fv/tla2tools.jar'
    community = out / 'tool cache/fv/community/CommunityModules-deps.jar'
    assert not jar.exists() and not community.exists(), 'doctor must not install tools'
    assert not skill.exists(), 'doctor must not install the skill'
    installed = cli('setup', 'setup.py')
    assert Path(installed['skill']) == skill and skill.is_symlink() and skill.resolve() == checkout
    # Follow the installed entry point's workflow and stage links, as the agent does.
    for document in [skill / 'SKILL.md', *list((skill / 'workflows').glob('*.md'))]:
        for link in re.findall(r'\]\(([^)]+)\)', document.read_text()):
            if not link.startswith(('https:', '#')):
                assert (document.parent / link).is_file(), (document, link)
    entry = skill
    assert installed['status'] == 'READY' and Path(installed['tla2tools']) == jar
    assert Path(installed['community_modules']) == community
    original = {str(p): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
                for p in (jar, community)}
    assert cli('setup-again', 'setup.py')['status'] == 'READY'
    assert skill.is_symlink() and skill.resolve() == checkout
    assert original == {str(p): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
                        for p in (jar, community)}
    ready = cli('doctor', 'doctor.py')
    states = json.loads(Path(ready['checks']['trace']['counterexample']).read_text())['counterexample']['state']
    assert [state[1]['x'] for state in states] == [0, 1]
    assert ready['checks']['trace']['tool_hashes'] == {p: value[0] for p, value in original.items()}
    custom = out / 'custom tools/tla2tools.jar'
    custom.parent.mkdir()
    shutil.copy2(jar, custom)
    custom_community = out / 'custom community/CommunityModules-deps.jar'
    overrides = {'TLA2TOOLS': str(custom), 'COMMUNITY_MODULES': str(custom_community)}
    assert cli('missing-community', 'doctor.py', 2, overrides)['status'] == 'BLOCKED'
    assert not custom_community.exists()
    custom_ready = cli('setup-overrides', 'setup.py', overrides=overrides)
    assert custom_ready['status'] == 'READY'
    assert custom_ready['checks']['trace']['tool_hashes'] == {
        str(custom): original[str(jar)][0], str(custom_community): original[str(community)][0]}
    # A readable JAR without community operators must not count as installed.
    shutil.copy2(jar, custom_community)
    assert cli('preserve-community', 'setup.py', 2, overrides)['status'] == 'BLOCKED'
    assert custom_community.read_bytes() == jar.read_bytes()
    shutil.copy2(community, custom_community)
    custom.write_text('not a JAR')
    assert cli('preserve-existing', 'setup.py', 2, overrides)['status'] == 'BLOCKED'
    assert custom.read_text() == 'not a JAR', 'setup must not overwrite user tools'
    broken_java = {'JAVA': str(out / 'missing-java')}
    assert cli('missing-java', 'doctor.py', 2, broken_java)['status'] == 'BLOCKED'
    empty_config = out / 'empty config'
    assert cli('setup-missing-java', 'setup.py', 2,
               broken_java | {'CLAUDE_CONFIG_DIR': str(empty_config)})['status'] == 'BLOCKED'
    assert not empty_config.exists()
    # Preserve both a user-owned skill directory and a dangling link.
    conflict_config = out / 'conflict config'
    occupied = conflict_config / 'skills' / 'fv'
    occupied.mkdir(parents=True)
    marker = occupied / 'SKILL.md'
    marker.write_text('user-owned skill')
    conflict = {'CLAUDE_CONFIG_DIR': str(conflict_config)}
    assert cli('existing-skill', 'setup.py', 2, conflict)['status'] == 'INCOMPLETE'
    assert marker.read_text() == 'user-owned skill'
    marker.unlink()
    occupied.rmdir()
    occupied.symlink_to(out / 'missing checkout', target_is_directory=True)
    assert cli('dangling-link', 'setup.py', 2, conflict)['status'] == 'INCOMPLETE'
    assert occupied.is_symlink() and occupied.readlink() == out / 'missing checkout'
    # A checkout cloned directly into skills/fv needs no symlink.
    skill.unlink()
    shutil.move(checkout, skill)
    assert cli('in-place-checkout', 'setup.py')['status'] == 'READY'
    assert skill.is_dir() and not skill.is_symlink()
    assert not list(target.iterdir()), 'skill commands must not write into the target repository'
    report = dict(status='PASS', checks=checks, tool_hashes={p: value[0] for p, value in original.items()})
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Evidence: {out / "report.json"}')


if __name__ == '__main__':
    main()
