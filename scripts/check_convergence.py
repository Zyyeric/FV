#!/usr/bin/env python3
"""Enforce model-convergence and repair gates, optionally running fresh checks first."""
import argparse
from pathlib import Path
import sys
from common import digest, read_json, read_manifest, run_cli, write_json
from evidence import snapshot
from accept_spec import acceptance_errors
from run_checks import EXPECT, suite

def gate(path, results_path):
    manifest, base = read_manifest(path), path.parent
    report = read_json(results_path)
    errors = acceptance_errors(manifest, base)
    if report['snapshot'] != snapshot(path) or not report['unchanged']:
        errors.append('Stale evidence: source, artifacts or manifest changed')
    checks = {c['id']: c for c in manifest['checks']}
    results = {r['id']: r for r in report['results']}
    if len(results) != len(report['results']) or set(checks) != set(results):
        errors.append('Missing, duplicate or unexpected check results')
    kinds = {c['kind'] for c in checks.values()}
    for kind in ('baseline', 'trace', 'negative-trace', 'witness', 'mutation'):
        if kind not in kinds:
            errors.append(f'Missing required check kind: {kind}')
    actions, scenarios, witnessed, mutated, baseline_properties, tlc_actions = set(), set(), set(), set(), set(), set()
    property_violation = False
    for name, check in checks.items():
        result = results.get(name, {})
        # Derive acceptance again; never trust an editable as_expected flag alone.
        expected = EXPECT.get(check['expect'])
        ok = result.get('status') == expected and result.get('as_expected') is True
        if check['expect'] == 'violation':
            ok &= bool(check.get('violates')) and result.get('violated') == [check['violates']]
        if not ok:
            errors.append(f'Check did not meet expected verdict: {name}')
        log = result.get('log')
        if not log or not Path(log).is_file() or digest(log) != result.get('log_sha256'):
            errors.append(f'Missing or changed raw log: {name}')
        if check['kind'] == 'baseline':
            if check['mode'] != 'check' or check['expect'] not in ('pass', 'violation'):
                errors.append(f'Baseline must use exhaustive checking: {name}')
            baseline_properties.update(result.get('enabled_properties', []))
            property_violation |= result.get('status') == 'PROPERTY_VIOLATION'
        if check['kind'] in ('baseline', 'hunt') and result.get('status') == 'PROPERTY_VIOLATION':
            for prop in result.get('violated', []):
                classified = [c for c in manifest.get('classifications', []) if c['check'] == name and c['property'] == prop and c['class'] == 'C' and (base / c['evidence']).read_text().strip()]
                if not classified:
                    errors.append(f'Unresolved violation: {name}/{prop}; classify A/B/C and resolve fidelity issues')
        if check['kind'] in ('baseline', 'witness'):
            tlc_actions.update(a for a, count in result.get('coverage', {}).items() if count > 0)
        if check['kind'] == 'trace':
            if result.get('status') != 'CONFORMANT_OBSERVED' or check['mode'] != 'trace':
                errors.append(f'Required trace not accepted: {name}')
            else:
                actions.update(result['observed_actions'])
                scenarios.add(check['scenario'])
        if check['kind'] == 'negative-trace' and (check['mode'] != 'trace' or result.get('status') != 'TRACE_REJECTED'):
            errors.append(f'Corrupted trace not rejected: {name}')
        if check['kind'] == 'witness':
            if check['mode'] != 'witness' or result.get('status') != 'WITNESSES_REACHED' or not result.get('exhaustive'):
                errors.append(f'Reachability incomplete: {name}')
            for witness, action in check.get('witnesses', {}).items():
                if witness in result.get('reached', []):
                    witnessed.add(action)
        if check['kind'] == 'mutation':
            if check['mode'] != 'check' or result.get('status') != 'PROPERTY_VIOLATION' or result.get('violated') != [check.get('violates')]:
                errors.append(f'Mutation did not expose its target: {name}')
            else:
                mutated.add(check['violates'])
    for required, actual, label in ((set(manifest['required_actions']), actions, 'observed actions'),
                                    (set(manifest['required_actions']), tlc_actions, 'TLC action coverage'),
                                    (set(manifest['required_actions']), witnessed, 'reachability witnesses'),
                                    (set(manifest['required_scenarios']), scenarios, 'scenarios'),
                                    (set(manifest['accepted']['properties']), mutated, 'property mutations'),
                                    (set(manifest['accepted']['properties']), baseline_properties, 'enabled baseline properties')):
        if not required or required - actual:
            errors.append(f'Missing required {label}: {sorted(required - actual)}')
    if manifest.get('discrepancies'):
        errors.append('Unresolved fidelity discrepancies')
    for audit in ('source', 'atomicity'):
        if not (base / manifest['audits'][audit]).read_text().strip():
            errors.append(f'Missing {audit} audit')
    for repair in manifest.get('repairs', []):
        for artifact in ('original_model', 'counterexample', 'patch', 'root_cause'):
            if repair.get(artifact) not in manifest['inputs'] or not (base / repair[artifact]).read_bytes():
                errors.append(f'Repair lacks preserved {artifact}')
        for field, status in (('candidate_checks', 'PROPERTY_PASS'),
                              ('reproduction_checks', 'COMMAND_PASS'),
                              ('regression_checks', 'COMMAND_PASS'),
                              ('conformance_checks', 'CONFORMANT_OBSERVED'),
                              ('mutation_checks', 'PROPERTY_VIOLATION')):
            if not repair.get(field) or any(results.get(c, {}).get('status') != status for c in repair[field]):
                errors.append(f'Repair has incomplete {field}')
        if not repair.get('reversal_check') and not repair.get('reversal_limitation'):
            errors.append('Repair needs reversal evidence or an explicit feasibility limitation')
        if repair.get('reversal_check') and results.get(repair['reversal_check'], {}).get('status') != 'PROPERTY_VIOLATION':
            errors.append('Removing the repair did not restore the violation')
    blocked = manifest.get('blocked')
    if blocked:
        errors.append(str(blocked))
    return dict(status='BLOCKED' if blocked else ('INCOMPLETE' if errors else 'CONVERGED'),
                conformance='INCOMPLETE' if errors else 'CONFORMANT_OBSERVED',
                calibration='INCOMPLETE' if errors else 'MODEL_CALIBRATED',
                properties='PROPERTY_VIOLATION' if property_violation else ('INCOMPLETE' if errors else 'PROPERTY_PASS'),
                errors=errors, exit_code=2 if blocked else (1 if errors else 0),
                limitations=manifest.get('limitations', []))


def main(args):
    results = args.results
    if args.out:
        suite(args.manifest, args.out)
        results = args.out / 'results.json'
    result = gate(args.manifest, results)
    if args.out:
        write_json(args.out / 'convergence.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--results', type=Path, help='Check recorded evidence')
    mode.add_argument('--out', type=Path, help='Run checks and gate in a fresh directory')
    sys.exit(run_cli(parser, main))
