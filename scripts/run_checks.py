#!/usr/bin/env python3
"""Execute a manifest verification suite and preserve versioned evidence."""
import argparse
from pathlib import Path
import re
import sys
from common import digest, execute, read_manifest, run_cli, write_json
from evidence import dependency_errors, snapshot
from accept_spec import acceptance_errors
from check_traces import check_trace
from run_tlc import DEFAULT_TLC_TIMEOUT, run_tlc

EXPECT = {'pass': 'PROPERTY_PASS', 'violation': 'PROPERTY_VIOLATION',
          'reached': 'WITNESSES_REACHED', 'accepted': 'CONFORMANT_OBSERVED',
          'rejected': 'TRACE_REJECTED', 'no_violation': 'SAMPLED_NO_VIOLATION', 'success': 'COMMAND_PASS'}

def meets_expectation(check, result):
    status = result.get('status')
    if check['kind'] == 'incident' or check['mode'] == 'incident':
        if check['kind'] != 'incident' or check['mode'] != 'incident' or check['expect'] != 'searched':
            return False
        if status == 'INCIDENT_MATCH':
            witness = Path(result.get('counterexample') or '')
            return (result.get('violated') == ['NoIncidentMatch'] and witness.is_file()
                    and digest(witness) == result.get('counterexample_sha256'))
        return status == 'NO_MATCH_WITHIN_BOUNDS' and result.get('exhaustive') is True and result.get('violated') == []
    if check['expect'] == 'violation':
        return (status == 'PROPERTY_VIOLATION' and bool(check.get('violates'))
                and result.get('violated') == [check['violates']])
    return check['expect'] in EXPECT and status == EXPECT[check['expect']]


def run_check(check, base, source, out, source_revision):
    out.mkdir(parents=True, exist_ok=True)
    mode = check['mode']
    if mode == 'trace':
        return check_trace(check, base, out, source_revision)
    timeout = check.get('timeout', 60 if mode == 'command' else DEFAULT_TLC_TIMEOUT)
    if timeout <= 0:
        raise ValueError('Check timeout must be positive')
    if mode == 'command':
        command = check['command']
        if not isinstance(command, list) or not command:
            raise ValueError('Command must be a nonempty argument array')
        rc, expired = execute(command, source, timeout, out / 'command.log')
        return dict(status='COMMAND_PASS' if rc == 0 and not expired else 'INCOMPLETE',
                    exit_code=0 if rc == 0 and not expired else 2, process_exit=rc,
                    timeout=expired, command=command, log=str(out / 'command.log'))
    return run_tlc(base / check['spec'], base / check['config'], mode, out, timeout, check.get('properties', []),
                   depth=check.get('depth', 100), samples=check.get('samples', 100),
                   state_contracts=check.get('state_contracts'))


def suite(path, out, incident_id=None):
    manifest, base = read_manifest(path), path.parent
    if not manifest.get('accepted') and (incident_id is not None or manifest['workflow'] == 'diagnose'):
        raise ValueError('Obtain user approval of the incident scope and record it with accept_spec.py')
    if (out / 'results.json').exists():
        raise ValueError('Use a fresh suite output directory to preserve evidence')
    before = snapshot(path, incident_id)
    errors = acceptance_errors(manifest, base, incident_id) + dependency_errors(manifest, base)
    if errors:
        raise ValueError('; '.join(errors))
    names = [c['id'] for c in manifest['checks']]
    if not names or len(names) != len(set(names)) or not all(re.fullmatch(r'[\w-]+', name) for name in names):
        raise ValueError('Checks need unique, nonempty filesystem-safe ids')
    checks = manifest['checks']
    if incident_id is not None:
        checks = [c for c in checks if c['id'] == incident_id and c['kind'] == c['mode'] == 'incident']
        if not checks:
            raise ValueError(f'No incident check named {incident_id}')
        out.mkdir(parents=True, exist_ok=False)
    results = []
    source = (base / manifest['source']['root']).resolve()
    for check in checks:
        try:
            result = run_check(check, base, source, out / check['id'], before['source'])
            result['as_expected'] = meets_expectation(check, result)
        except (OSError, ValueError, KeyError, TypeError) as error:
            result = dict(status='INCOMPLETE', exit_code=2, as_expected=False, error=str(error))
        result['id'] = check['id']
        if result.get('log'):
            result['log_sha256'] = digest(result['log'])
        write_json(out / check['id'] / 'result.json', result)
        results.append(result)
    report = dict(snapshot=before, unchanged=before == snapshot(path, incident_id), results=results,
                  all_as_expected=all(r['as_expected'] for r in results))
    write_json(out / 'results.json', report)
    return report


def main(args):
    report = suite(args.manifest, args.out, args.incident)
    if args.incident is not None:
        result = report['results'][0]
        if not report['unchanged'] or not result['as_expected']:
            return dict(status='INCOMPLETE', exit_code=2, results=str(args.out / 'results.json'),
                        error=result.get('error') or 'Check the raw verdict and input snapshot')
        verdict = dict(status=result['status'], search_status=result['status'], exit_code=result['exit_code'],
                       results=str(args.out / 'results.json'))
        if result['status'] == 'INCIDENT_MATCH':
            verdict.update(status=result['diagnosis'], first_divergence=result['first_divergence'],
                           counterexample=result['counterexample'])
        return verdict
    return dict(status='SUITE_COMPLETE', exit_code=0 if report['all_as_expected'] and report['unchanged'] else 1,
                results=str(args.out / 'results.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--incident', metavar='CHECK_ID', help='Run only this incident search and print its verdict')
    parser.add_argument('--out', type=Path, required=True)
    sys.exit(run_cli(parser, main))
