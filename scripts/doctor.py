#!/usr/bin/env python3
"""Check FV prerequisites and TLC's JSON counterexample export."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from common import read_json, run_cli, write_json
from run_tlc import run_tlc


def runtime_errors():
    errors = []
    if sys.version_info < (3, 10):
        errors.append('Install Python 3.10+ and run with that interpreter.')
    for name, command, remedy in (
        ('Git', ['git', '--version'], 'Install Git and put it on PATH.'),
        ('Bash', ['bash', '--version'], 'Install Bash and put it on PATH.'),
        ('Java', [os.environ.get('JAVA', 'java'), '-version'],
         'Install Java 11+ (macOS: brew install openjdk; Debian/Ubuntu: sudo apt install default-jre) or set JAVA to its executable.'),
    ):
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=10)
            if result.returncode:
                raise ValueError(result.stderr.strip() or result.stdout.strip())
            if name == 'Java':
                version = re.search(r'version "(\d+)(?:\.(\d+))?', result.stdout + result.stderr)
                major = int(version[2] if version and version[1] == '1' else version[1]) if version else 0
                if major < 11:
                    raise ValueError('Java 11+ is required')
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            errors.append(f'{name}: {error}. {remedy}')
    return errors


def diagnose(out):
    out.mkdir(parents=True, exist_ok=False)
    errors = runtime_errors()
    checks = {}
    if not errors:
        # One expected violation exercises CommunityModules, TLC and JSON export.
        spec = out / 'Doctor.tla'
        spec.write_text('---- MODULE Doctor ----\nEXTENDS FiniteSetsExt\nVARIABLE x\n'
                        'Init == x = 0\nNext == x\' = SumSet({1}) - x\n'
                        'InitialOnly == x = 0\n====\n')
        config = out / 'Doctor.cfg'
        config.write_text('INIT Init\nNEXT Next\nINVARIANT InitialOnly\n')
        try:
            checks['trace'] = run_tlc(spec, config, 'check', out / 'trace', timeout=30, required=['InitialOnly'])
            trace = checks['trace']
            if (trace['status'] != 'PROPERTY_VIOLATION' or trace['violated'] != ['InitialOnly']
                    or not trace.get('counterexample') or not read_json(trace['counterexample'])):
                errors.append('Check the TLC log: CommunityModules and JSON trace export must work. Run scripts/setup.py; use fresh TLA2TOOLS/COMMUNITY_MODULES paths to replace incompatible tools.')
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            errors.append(str(error))
    result = dict(status='READY' if not errors else 'BLOCKED', exit_code=0 if not errors else 2,
                  errors=errors, checks=checks, evidence=str(out))
    write_json(out / 'report.json', result)
    return result


def evidence_path():
    # Reserve a unique parent; diagnose owns the fresh evidence directory.
    return Path(tempfile.mkdtemp(prefix='fv-doctor-')) / 'evidence'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Fresh directory for report.json, model and raw logs')
    sys.exit(run_cli(parser, lambda args: diagnose(args.out or evidence_path())))
