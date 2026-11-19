#!/usr/bin/env python3
"""Download and check FV's TLA+ tools, then install the /fv skill."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
import urllib.request

from common import community_modules_path, digest, run_cli, tla_tools_path
from doctor import diagnose, evidence_path, runtime_errors

# Official release asset digest: https://github.com/tlaplus/tlaplus/releases/tag/v1.8.0
TLA_URL = 'https://github.com/tlaplus/tlaplus/releases/download/v1.8.0/tla2tools.jar'
TLA_SHA256 = '7e53aa636dac8a3cb0533f343115c0548e03fc0ce5edc7739becf58d3d0fb84f'
# Official release: https://github.com/tlaplus/CommunityModules/releases/tag/202611060952
COMMUNITY_URL = 'https://github.com/tlaplus/CommunityModules/releases/download/202611060952/CommunityModules-deps.jar'
COMMUNITY_SHA256 = 'a3b27c40f1fb5085f30c6ead37e918457f8cfc62c1e50a1dc668ef592ad2b5fb'


def setup(args):
    root = Path(__file__).resolve().parents[1]
    skill = Path(os.environ.get('CLAUDE_CONFIG_DIR', Path.home() / '.claude')).expanduser() / 'skills' / 'fv'
    if (skill.exists() or skill.is_symlink()) and skill.resolve() != root:
        raise ValueError(f'{skill} already exists and does not point to {root}; move it before installing FV')
    errors = runtime_errors()
    if errors:
        return dict(status='BLOCKED', errors=errors, exit_code=2)
    tools = ((tla_tools_path(), TLA_URL, TLA_SHA256),
             (community_modules_path(), COMMUNITY_URL, COMMUNITY_SHA256))
    for jar, url, checksum in tools:
        if jar.exists():
            continue
        jar.parent.mkdir(parents=True, exist_ok=True)
        # Never leave a partial download at the path used by verification commands.
        with tempfile.TemporaryDirectory(prefix='.fv-download-', dir=jar.parent) as directory:
            download = Path(directory) / jar.name
            with urllib.request.urlopen(url, timeout=60) as response, download.open('wb') as output:
                shutil.copyfileobj(response, output)
            if digest(download) != checksum:
                raise ValueError(f'{jar.name} download SHA-256 mismatch; file not installed')
            download.replace(jar)
    result = diagnose(args.out or evidence_path())
    if result['status'] == 'READY':
        if not skill.exists():
            skill.parent.mkdir(parents=True, exist_ok=True)
            skill.symlink_to(root, target_is_directory=True)
        result['skill'] = str(skill)
    result['tla2tools'] = str(tla_tools_path())
    result['community_modules'] = str(community_modules_path())
    result['tool_hashes'] = {str(jar): digest(jar) for jar, _, _ in tools}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Fresh directory for doctor evidence')
    sys.exit(run_cli(parser, setup))
