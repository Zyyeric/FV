#!/usr/bin/env python3
"""Execute a manifest verification suite and preserve versioned evidence."""
import argparse
from pathlib import Path
import re
import sys
from common import digest, execute, read_manifest, run_cli, write_json
from evidence import snapshot
from accept_spec import acceptance_errors
from check_traces import check_trace
from run_tlc import run_tlc

EXPECT = {'pass': 'PROPERTY_PASS', 'violation': 'PROPERTY_VIOLATION',
          'reached': 'WITNESSES_REACHED', 'accepted': 'CONFORMANT_OBSERVED',
          'rejected': 'TRACE_REJECTED', 'no_violation': 'SAMPLED_NO_VIOLATION', 'success': 'COMMAND_PASS'}

def run_check(check, base, source, out, source_revision):
    out.mkdir(parents=True, exist_ok=True)
    if check.get('timeout', 60) <= 0:
        raise ValueError('Check timeout must be positive')
    if check['mode'] == 'command':
        command = check['command']
        if not isinstance(command, list) or not command:
            raise ValueError('Command must be a nonempty argument array')
        rc, expired = execute(command, source, check.get('timeout', 60), out / 'command.log')
        return dict(status='COMMAND_PASS' if rc == 0 and not expired else 'INCOMPLETE',
                    exit_code=0 if rc == 0 and not expired else 2, process_exit=rc,
                    timeout=expired, command=command, log=str(out / 'command.log'))
    if check['mode'] == 'trace':
        return check_trace(check, base, out, source_revision)
    return run_tlc(base / check['spec'], base / check['config'], check['mode'], out,
                   check.get('timeout', 60), check.get('properties', []),
                   depth=check.get('depth', 100), samples=check.get('samples', 100))


def suite(path, out):
    manifest, base = read_manifest(path), path.parent
    if (out / 'results.json').exists():
        raise ValueError('Use a fresh suite output directory to preserve evidence')
    before = snapshot(path)
    errors = acceptance_errors(manifest, base)
    if errors:
        raise ValueError('; '.join(errors))
    names = [c['id'] for c in manifest['checks']]
    if not names or len(names) != len(set(names)) or not all(re.fullmatch(r'[\w-]+', name) for name in names):
        raise ValueError('Checks need unique, nonempty filesystem-safe ids')
    results = []
    source = (base / manifest['source']['root']).resolve()
    for check in manifest['checks']:
        try:
            result = run_check(check, base, source, out / check['id'], before['source'])
            expected = EXPECT[check['expect']]
            result['as_expected'] = result['status'] == expected
            if check['expect'] == 'violation':
                result['as_expected'] &= bool(check.get('violates')) and result['violated'] == [check['violates']]
        except (OSError, ValueError, KeyError, TypeError) as error:
            result = dict(status='INCOMPLETE', exit_code=2, as_expected=False, error=str(error))
        result['id'] = check['id']
        if result.get('log'):
            result['log_sha256'] = digest(result['log'])
        write_json(out / check['id'] / 'result.json', result)
        results.append(result)
    report = dict(snapshot=before, unchanged=before == snapshot(path), results=results,
                  all_as_expected=all(r['as_expected'] for r in results))
    write_json(out / 'results.json', report)
    return report


def main(args):
    report = suite(args.manifest, args.out)
    return dict(status='SUITE_COMPLETE', exit_code=0 if report['all_as_expected'] and report['unchanged'] else 1,
                results=str(args.out / 'results.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    sys.exit(run_cli(parser, main))
