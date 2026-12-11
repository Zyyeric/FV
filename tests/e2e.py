#!/usr/bin/env python3
"""Run real CLI/TLC/implementation checks; keep all evidence under --out."""
import argparse
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / 'scripts'
FIXTURE = REPO / 'tests/fixtures/counter'
RESERVATION = REPO / 'tests/fixtures/reservation'


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def check_diagnosis_stages():
    workflow = REPO / 'workflows/diagnose.md'
    expected = ['evidence-collection', 'failure-formalization', 'causal-dependency-analysis', 'formal-modeling',
                'evidence-constrained-model-checking', 'diagnosis-refinement', 'root-cause-analysis']
    steps = re.findall(r'^\d+\.\s+(.+)$', workflow.read_text(), re.MULTILINE)
    assert len(steps) == len(expected), f'Expected seven diagnosis stages, found {len(steps)}'
    for step, name in zip(steps, expected):
        links = re.findall(r'\]\(([^)]+/SKILL\.md)\)', step)
        assert links == [f'../skills/{name}/SKILL.md'], (name, step)
        header = (workflow.parent / links[0]).read_text().split('---', 2)[1].splitlines()
        assert {f'name: {name}', 'user-invocable: false', 'disable-model-invocation: true'} <= set(header), name
    discovery = (workflow.parent / 'agent-driven.md').read_text()
    assert '../skills/dependency-analysis/SKILL.md' in discovery, 'Discovery needs its property-driven dependency analysis'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = out / 'source'
    source.mkdir()
    shutil.copy2(FIXTURE / 'counter.py', source / 'counter.py')
    shutil.copy2(RESERVATION / 'reservation.py', source / 'reservation.py')
    subprocess.run(['git', 'init', '-q', str(source)], check=True)
    subprocess.run(['git', 'add', 'counter.py', 'reservation.py'], cwd=source, check=True)
    subprocess.run(['git', '-c', 'user.name=FV test', '-c', 'user.email=fv@example.invalid', '-c', 'commit.gpgsign=false', 'commit', '-qm', 'counter fixture'], cwd=source, check=True)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip()
    artifacts = source / '.fv/counter'
    artifacts.mkdir(parents=True)
    for path in FIXTURE.iterdir():
        if path.suffix in ('.tla', '.cfg', '.json'):
            shutil.copy2(path, artifacts / path.name)
    model = artifacts / 'Counter.tla'
    model.write_text(model.read_text().replace('\\* Source annotations are generated with the fixture repository\'s real commit by e2e.py.', f'\\* Source: counter.py:13-24\n\\* Commit: {commit}\n\\* Operation: execute'))
    (artifacts / 'spec.md').write_text('# Counter\nSafe: capacity is two; decrement requires a positive count.\nLegal: 0 → 1 → 2 → 1. Illegal: 2 → 3. Serial execution only.\n')
    (artifacts / 'review.md').write_text('Agent review: capacity is specified as two and both operations preserve that bound.\n')
    (artifacts / 'audit.md').write_text('counter.py execute is serial. Increment and Decrement model its guarded updates. No hidden steps.\n')
    save(artifacts / 'dependencies.json', {
        'scope': 'Capacity across CLI dispatch and serial updates in counter.execute.',
        'contracts': [dict(caller='counter CLI', callee='execute', requires='Recognized operation name',
                           provides='Checks capacity on increment and underflow on decrement',
                           enforcement='execute checks both guards before updating value',
                           sources=['counter.py'], actions=['Increment', 'Decrement'])]})
    manifest_path = artifacts / 'manifest.json'
    manifest = dict(version=1, project='counter', workflow='agent-driven', stage='model-convergence', model='Counter.tla',
                    source=dict(root='../..', files=['counter.py']), inputs=['spec.md', 'mapping.json'],
                    required_actions=['Increment', 'Decrement'], required_scenarios=['normal'],
                    audits=dict(source='audit.md', atomicity='audit.md', dependencies='dependencies.json'), discrepancies=[], classifications=[],
                    limitations=['Serial bounded counter; no concurrent scheduling or liveness claim.'], checks=[
        dict(id='baseline', kind='baseline', mode='check', spec='Counter.tla', config='MC.cfg', expect='pass', properties=['Safe']),
        dict(id='reachability', kind='witness', mode='witness', spec='Counter.tla', config='Witness.cfg', expect='reached', witnesses={'Witness_Increment':'Increment', 'Witness_Decrement':'Decrement'}),
        dict(id='mutation', kind='mutation', mode='check', spec='Mutant.tla', config='Mutant.cfg', expect='violation', violates='Safe', properties=['Safe']),
        dict(id='normal', kind='trace', mode='trace', spec='Counter.tla', config='TraceConstants.cfg', mapping='mapping.json', trace='normal.ndjson', provenance='normal.provenance.json', scenario='normal', expect='accepted'),
        dict(id='corrupt', kind='negative-trace', mode='trace', spec='Counter.tla', config='TraceConstants.cfg', mapping='mapping.json', trace='corrupt.ndjson', expect='rejected')])
    save(manifest_path, manifest)
    check_diagnosis_stages()
    checks = [dict(name='diagnosis-stage-skills', status='PASS')]

    def cli(label, script, *arguments, expected=0, scripts=SCRIPTS):
        program = [str(scripts / script)] if script.endswith('.sh') else [sys.executable, str(scripts / script)]
        process = subprocess.run([*program, *map(str, arguments)], capture_output=True, text=True, timeout=120)
        (out / f'{label}.stdout.json').write_text(process.stdout)
        (out / f'{label}.stderr.log').write_text(process.stderr)
        assert process.returncode == expected, (label, process.returncode, process.stdout, process.stderr)
        result = json.loads(process.stdout)
        checks.append(dict(name=label, exit=process.returncode, status=result.get('status')))
        print(f'PASS {label}', flush=True)
        return result

    def collect(label='collect'):
        return cli(label, 'collect_traces.py', '--source', source, '--source-file', 'counter.py', '--out', artifacts / 'normal.ndjson', '--', sys.executable, 'counter.py')

    def suite(label):
        return cli(label, 'run_checks.py', manifest_path, '--out', out / label)

    def gate(label, results, expected=0):
        return cli(label, 'check_convergence.py', manifest_path, '--results', results, expected=expected)

    collect()
    events = [json.loads(line) for line in (artifacts / 'normal.ndjson').read_text().splitlines()]
    events[2]['state']['value'] = 99
    (artifacts / 'corrupt.ndjson').write_text(''.join(json.dumps(event) + '\n' for event in events))
    cli('accept', 'accept_spec.py', manifest_path, '--review', artifacts / 'review.md', '--by', 'agent', '--property', 'Safe')
    manifest = json.loads(manifest_path.read_text())
    cli('syntax', 'check_syntax.py', '--spec', model, '--out', out / 'syntax')
    suite('converged')
    good_results = out / 'converged/results.json'
    verdict = gate('gate-converged', good_results)
    assert verdict['conformance'] == 'CONFORMANT_OBSERVED' and verdict['calibration'] == 'MODEL_CALIBRATED'
    legacy = json.loads(manifest_path.read_text())
    del legacy['audits']['dependencies']
    save(manifest_path, legacy)
    assert any('audits.dependencies' in e for e in gate('legacy-needs-dependency-review', good_results, 1)['errors'])
    save(manifest_path, manifest)

    # Results must be checked independently of their editable success flags.
    for case in ('false-success', 'missing-result', 'duplicate-result'):
        report = json.loads(good_results.read_text())
        if case == 'false-success':
            report['results'][0].update(status='INCOMPLETE', as_expected=True)
        elif case == 'missing-result':
            report['results'].pop()
        else:
            report['results'].append(report['results'][0].copy())
        edited = out / f'{case}.json'
        save(edited, report)
        rejected = gate(case, edited, 1)
        assert rejected['status'] == 'INCOMPLETE', rejected
        assert not any('Stale evidence' in error for error in rejected['errors']), rejected

    report = json.loads(good_results.read_text())
    log = Path(report['results'][0]['log'])
    original_log = log.read_bytes()
    try:
        log.write_bytes(original_log + b'\nchanged after verification\n')
        rejected = gate('changed-raw-log', good_results, 1)
        assert rejected['status'] == 'INCOMPLETE', rejected
        assert any('Missing or changed raw log' in error for error in rejected['errors']), rejected
    finally:
        log.write_bytes(original_log)
    gate('restored-evidence', good_results)

    # A refused rerun must preserve the complete previous evidence directory.
    evidence = {p: p.read_bytes() for p in (out / 'converged').rglob('*') if p.is_file()}
    refused = cli('preserve-existing-evidence', 'run_checks.py', manifest_path, '--out', out / 'converged', expected=2)
    assert refused['status'] == 'INCOMPLETE', refused
    assert evidence == {p: p.read_bytes() for p in (out / 'converged').rglob('*') if p.is_file()}
    trace_run = cli('standalone-trace', 'check_traces.py', manifest_path, 'normal', '--out', out / 'standalone-trace')
    assert trace_run['timeout_seconds'] == 900
    cli('standalone-corrupt-trace', 'check_traces.py', manifest_path, 'corrupt', '--out', out / 'standalone-corrupt-trace', expected=1)
    cli('fresh-convergence', 'check_convergence.py', manifest_path, '--out', out / 'fresh-convergence')
    report = json.loads(good_results.read_text())
    rejected = next(r for r in report['results'] if r['id'] == 'corrupt')
    assert rejected['first_divergence'] == 3, rejected
    corrupted = artifacts / 'corrupt.ndjson'
    original_corruption = corrupted.read_text()
    initial_mismatch = [json.loads(line) for line in (artifacts / 'normal.ndjson').read_text().splitlines()]
    initial_mismatch[0]['state']['value'] = 99
    corrupted.write_text(''.join(json.dumps(event) + '\n' for event in initial_mismatch))
    suite('initial-mismatch')
    initial_result = json.loads((out / 'initial-mismatch/corrupt/result.json').read_text())
    assert initial_result['first_divergence'] == 1, initial_result
    corrupted.write_text(original_corruption)

    # Translate a real TLC counterexample to calls through the implementation API.
    counterexample = json.loads((out / 'converged/mutation/cex.json').read_text())
    schedule = [state['last'] for _, state in counterexample['counterexample']['state'][1:]]
    save(out / 'model-generated-schedule.json', schedule)
    buggy = subprocess.run([sys.executable, str(source / 'counter.py'), '--buggy', '--schedule', json.dumps(schedule)], capture_output=True, text=True, check=True)
    (out / 'original-reproduction.ndjson').write_text(buggy.stdout)
    assert json.loads(buggy.stdout.splitlines()[-1])['state']['value'] == 3
    repaired = subprocess.run([sys.executable, str(source / 'counter.py'), '--schedule', json.dumps(schedule)], capture_output=True, text=True)
    (out / 'repair-reproduction.log').write_text(repaired.stdout + repaired.stderr)
    assert repaired.returncode != 0 and 'counter full' in repaired.stderr
    checks.append(dict(name='model-generated-real-code-reproduction-and-repair', status='PASS'))

    package = out / 'verify-counter'
    cli('package', 'package_regression.py', manifest_path, '--results', good_results, '--out', package)
    cli('packaged-rerun', 'run_checks.py', package / 'artifacts/manifest.json', '--out', package / 'artifacts/evidence/fresh', scripts=package / 'scripts')
    cli('packaged-gate', 'check_convergence.py', package / 'artifacts/manifest.json', '--results', package / 'artifacts/evidence/fresh/results.json', scripts=package / 'scripts')
    cli('generated-skill-command', 'check_convergence.py', package / 'artifacts/manifest.json', '--out', package / 'artifacts/evidence/skill-command', scripts=package / 'scripts')
    helper = package / 'scripts/common.py'
    original_helper = helper.read_text()
    helper.write_text(original_helper + '\n# Changed verifier dependency.\n')
    cli('changed-helper-invalidates-evidence', 'check_convergence.py', package / 'artifacts/manifest.json', '--results', package / 'artifacts/evidence/skill-command/results.json', expected=1, scripts=package / 'scripts')
    helper.write_text(original_helper)

    # Exercise the generated skill on an actual source defect, then restore and rerun.
    implementation = source / 'counter.py'
    original_code = implementation.read_text()
    implementation.write_text(original_code.replace('value < 2 or', 'value <= 2 or'))
    cli('packaged-collect-bug', 'collect_traces.py', '--source', source, '--source-file', 'counter.py', '--out', package / 'artifacts/normal.ndjson', '--', sys.executable, 'counter.py', '--schedule', json.dumps(schedule), scripts=package / 'scripts')
    cli('packaged-detects-code-bug', 'run_checks.py', package / 'artifacts/manifest.json', '--out', package / 'artifacts/evidence/code-bug', expected=1, scripts=package / 'scripts')
    implementation.write_text(original_code)
    cli('packaged-collect-repaired', 'collect_traces.py', '--source', source, '--source-file', 'counter.py', '--out', package / 'artifacts/normal.ndjson', '--', sys.executable, 'counter.py', scripts=package / 'scripts')
    cli('packaged-repair-rerun', 'run_checks.py', package / 'artifacts/manifest.json', '--out', package / 'artifacts/evidence/repaired', scripts=package / 'scripts')
    cli('packaged-repair-gate', 'check_convergence.py', package / 'artifacts/manifest.json', '--results', package / 'artifacts/evidence/repaired/results.json', scripts=package / 'scripts')

    # Changed source cannot reuse old provenance even if the caller runs the suite again.
    implementation = source / 'counter.py'
    original_code = implementation.read_text()
    implementation.write_text(original_code.replace('value < 2 or', 'value < 1 or'))
    gate('stale-source', good_results, 1)
    cli('stale-trace-provenance', 'run_checks.py', manifest_path, '--out', out / 'stale-provenance', expected=1)
    implementation.write_text(original_code)

    # Defined but disabled properties are rejected, even if their names appear in comments.
    cfg = artifacts / 'MC.cfg'
    cfg_text = cfg.read_text()
    cfg.write_text('INIT Init\nNEXT Next\n\\* INVARIANT Safe\n(* outer (* nested *) INVARIANT Safe *)\nCONSTANT Tag = "INVARIANT Safe"\n')
    disabled = cli('disabled-property', 'run_tlc.py', '--spec', model, '--config', cfg, '--out', out / 'disabled-property', '--require-property', 'Safe', expected=2)
    assert 'Properties not enabled' in disabled['error'], disabled
    gate('stale-config', good_results, 1)
    cfg.write_text(cfg_text)

    # Missing evidence cannot be replaced by an empty or reduced suite.
    manifest['required_actions'].append('Unexercised')
    save(manifest_path, manifest)
    suite('missing-action')
    gate('uncovered-action', out / 'missing-action/results.json', 1)
    manifest['required_actions'].remove('Unexercised')
    mutation = manifest['checks'].pop(2)
    save(manifest_path, manifest)
    suite('missing-mutation')
    gate('missing-mutation-gate', out / 'missing-mutation/results.json', 1)
    manifest['checks'].insert(2, mutation)
    save(manifest_path, manifest)
    trace_text = (artifacts / 'normal.ndjson').read_text()
    (artifacts / 'normal.ndjson').unlink()
    cli('missing-trace', 'run_checks.py', manifest_path, '--out', out / 'missing-trace', expected=2)
    (artifacts / 'normal.ndjson').write_text(trace_text)
    cli('empty-trace-collection', 'collect_traces.py', '--source', source, '--source-file', 'counter.py', '--out', artifacts / 'normal.ndjson', '--', sys.executable, '-c', 'pass')
    cli('empty-trace-rejected', 'run_checks.py', manifest_path, '--out', out / 'empty-trace', expected=1)
    collect('recollect')

    original_model = model.read_text()
    model.write_text(original_model.replace('Safe == value \\in 0..2', 'Safe == TRUE'))
    gate('weakened-property', good_results, 1)
    model.write_text(original_model)
    (artifacts / 'spec.md').write_text('# Counter\nCapacity is now unconstrained.\n')
    gate('changed-requirements', good_results, 1)
    (artifacts / 'spec.md').write_text('# Counter\nSafe: capacity is two; decrement requires a positive count.\nLegal: 0 → 1 → 2 → 1. Illegal: 2 → 3. Serial execution only.\n')

    # Fresh evidence can show faithful modeling AND a real property violation.
    model.write_text(original_model.replace('value < 2', 'value <= 2'))
    (artifacts / 'triage.md').write_text('C: off-by-one permits value 3; reproduced through counter.py --buggy. See original-reproduction.ndjson.\n')
    manifest['classifications'] = [dict(check='baseline', property='Safe', **{'class':'C'}, evidence='triage.md')]
    manifest['checks'][0].update(expect='violation', violates='Safe')
    save(manifest_path, manifest)
    suite('faithful-bug')
    verdict = gate('converged-with-bug', out / 'faithful-bug/results.json')
    assert verdict['properties'] == 'PROPERTY_VIOLATION'
    manifest['classifications'] = []
    save(manifest_path, manifest)
    suite('unclassified')
    gate('unclassified-violation', out / 'unclassified/results.json', 1)
    model.write_text(original_model)
    manifest['checks'][0].update(expect='pass')
    manifest['checks'][0].pop('violates')

    # A timeout is incomplete, not a successful simulation or a useful negative trace.
    cli('timeout', 'run_tlc.py', '--spec', model, '--config', cfg, '--out', out / 'timeout', '--timeout', '0.001', expected=2)
    cli('simulation', 'run_tlc.py', '--spec', model, '--config', cfg, '--mode', 'simulate', '--samples', '5', '--depth', '10', '--out', out / 'simulation')
    live = artifacts / 'Liveness.tla'
    live.write_text('---- MODULE Liveness ----\nEXTENDS Counter\nEventuallyTwo == <> (value = 2)\nNoIncidentMatch == EventuallyTwo\n====\n')
    live_cfg = artifacts / 'Liveness.cfg'
    live_cfg.write_text('SPECIFICATION Spec\nPROPERTY EventuallyTwo\n')
    liveness = cli('liveness-violation', 'run_tlc.py', '--spec', live, '--config', live_cfg, '--require-property', 'EventuallyTwo', '--out', out / 'liveness', expected=1)
    assert liveness['violated'] == ['EventuallyTwo'], liveness
    live_cfg.write_text('SPECIFICATION Spec\nPROPERTY NoIncidentMatch\n')
    symptom_only = cli('description-only-liveness', 'run_tlc.py', '--mode', 'incident', '--spec', live,
                       '--config', live_cfg, '--out', out / 'description-only-liveness')
    assert symptom_only['status'] == 'INCIDENT_MATCH' and Path(symptom_only['counterexample']).is_file()
    loop = symptom_only['first_divergence']
    assert loop['cycle_to'] <= loop['cycle_from'] and 'state' not in loop
    live.unlink()
    live_cfg.unlink()
    broken = artifacts / 'Broken.tla'
    broken.write_text('---- MODULE Broken ----\nInit == (\n====\n')
    cli('invalid-syntax', 'check_syntax.py', '--spec', broken, '--out', out / 'invalid-syntax', expected=2)
    broken.unlink()

    # A repair is accepted only with model, code regression, conformance and reversal evidence.
    repair_dir = artifacts / 'bugs/F1/original'
    repair_dir.mkdir(parents=True)
    shutil.copy2(artifacts / 'Mutant.tla', repair_dir / 'Mutant.tla')
    shutil.copy2(model, repair_dir / 'Counter.tla')
    shutil.copy2(out / 'converged/mutation/cex.json', repair_dir / 'cex.json')
    (artifacts / 'bugs/F1/root-cause.md').write_text('The <= capacity guard permits one extra increment. Use < capacity, then replay the three-increment schedule.\n')
    (artifacts / 'bugs/F1/patch.diff').write_text(''.join(difflib.unified_diff(original_code.replace('value < 2 or', 'value <= 2 or').splitlines(True), original_code.splitlines(True), fromfile='a/counter.py', tofile='b/counter.py')))
    manifest['inputs'] += ['bugs/F1/original/Counter.tla', 'bugs/F1/original/Mutant.tla', 'bugs/F1/original/cex.json', 'bugs/F1/root-cause.md', 'bugs/F1/patch.diff']
    manifest['checks'] += [
        dict(id='reproduction', kind='reproduction', mode='command', expect='success', command=[sys.executable, '-c', "from counter import execute\ntry:\n execute(['Increment'] * 3)\nexcept ValueError as error:\n assert str(error) == 'counter full'\nelse:\n raise AssertionError('capacity violation')"]),
        dict(id='regression', kind='regression', mode='command', expect='success', command=[sys.executable, '-c', "from counter import execute; assert execute(['Increment', 'Decrement'])[-1]['state']['value'] == 0"])]
    manifest['repairs'] = [dict(original_model='bugs/F1/original/Mutant.tla', counterexample='bugs/F1/original/cex.json', patch='bugs/F1/patch.diff', root_cause='bugs/F1/root-cause.md', candidate_checks=['baseline'], reproduction_checks=['reproduction'], regression_checks=['regression'], conformance_checks=['normal'], mutation_checks=['mutation'], reversal_check='mutation')]
    save(manifest_path, manifest)
    suite('repair')
    gate('repair-validated', out / 'repair/results.json')

    # A real subprocess can print success and still fail; repair packaging must stop.
    manifest['checks'].append(dict(id='integration', kind='regression', mode='command', expect='success',
                                   command=[sys.executable, '-c', "print('PASS', flush=True); raise SystemExit(7)"]))
    manifest['repairs'][0]['regression_checks'].append('integration')
    save(manifest_path, manifest)
    cli('failed-integration', 'run_checks.py', manifest_path, '--out', out / 'failed-integration', expected=1)
    failed_results = out / 'failed-integration/results.json'
    report = json.loads(failed_results.read_text())
    failed = next(r for r in report['results'] if r['id'] == 'integration')
    assert report['unchanged'] and not report['all_as_expected'], report
    assert failed['status'] == 'INCOMPLETE' and failed['process_exit'] == 7 and not failed['timeout'], failed
    assert Path(failed['log']).read_text().strip() == 'PASS'
    assert gate('failed-integration-gate', failed_results, 1)['status'] == 'INCOMPLETE'
    cli('failed-integration-package', 'package_regression.py', manifest_path,
        '--results', failed_results, '--out', out / 'rejected-integration-package', expected=2)
    assert not (out / 'rejected-integration-package').exists()
    manifest['checks'].pop()
    manifest['repairs'][0]['regression_checks'].remove('integration')

    # Green checks cannot override a separately recorded integration discrepancy.
    manifest['discrepancies'] = ['Older pipeline work stalled during the integration run.']
    save(manifest_path, manifest)
    suite('unresolved-integration')
    discrepancy_results = out / 'unresolved-integration/results.json'
    rejected = gate('unresolved-integration-gate', discrepancy_results, 1)
    assert rejected['status'] == 'INCOMPLETE' and 'Unresolved fidelity discrepancies' in rejected['errors'], rejected
    cli('unresolved-integration-package', 'package_regression.py', manifest_path,
        '--results', discrepancy_results, '--out', out / 'rejected-discrepancy-package', expected=2)
    assert not (out / 'rejected-discrepancy-package').exists()
    manifest['discrepancies'] = []

    # Change a declared source file inside a real check, after the TLC checks passed.
    manifest['checks'].append(dict(id='source-change', kind='regression', mode='command', expect='success',
                                   command=[sys.executable, '-c', "from pathlib import Path; p = Path('counter.py'); p.write_text(p.read_text() + '\\n# changed during verification\\n')"]))
    save(manifest_path, manifest)
    try:
        cli('source-change-during-run', 'run_checks.py', manifest_path, '--out', out / 'source-change-during-run', expected=1)
        changed_results = out / 'source-change-during-run/results.json'
        report = json.loads(changed_results.read_text())
        assert report['all_as_expected'] and not report['unchanged'], report
        assert gate('source-change-during-run-gate', changed_results, 1)['status'] == 'INCOMPLETE'
        cli('source-change-during-run-package', 'package_regression.py', manifest_path,
            '--results', changed_results, '--out', out / 'rejected-source-change-package', expected=2)
        assert not (out / 'rejected-source-change-package').exists()
    finally:
        implementation.write_text(original_code)
        manifest['checks'].pop()
        save(manifest_path, manifest)
    suite('restored-repair')
    assert gate('restored-repair-gate', out / 'restored-repair/results.json')['status'] == 'CONVERGED'

    manifest['repairs'][0]['regression_checks'] = []
    save(manifest_path, manifest)
    suite('repair-without-regression')
    gate('incomplete-repair', out / 'repair-without-regression/results.json', 1)
    manifest['repairs'][0]['regression_checks'] = ['regression']

    manifest['workflow'] = 'user-intent-driven'
    save(manifest_path, manifest)
    cli('agent-cannot-approve-intent', 'accept_spec.py', manifest_path, '--review', artifacts / 'review.md', '--by', 'agent', '--property', 'Safe', expected=2)
    (artifacts / 'user-review.md').write_text('TEST FIXTURE ONLY: explicit approval of the serial capacity-two requirements.\n')
    cli('record-user-approval', 'accept_spec.py', manifest_path, '--review', artifacts / 'user-review.md', '--by', 'user', '--property', 'Safe')
    suite('user-intent')
    gate('user-intent-converged', out / 'user-intent/results.json')
    # The same allocator is checked through discovery, case search and its real API.
    case = source / '.fv/reservation'
    case.mkdir()
    for item in RESERVATION.iterdir():
        if item.suffix in ('.tla', '.cfg', '.json', '.md'):
            shutil.copy2(item, case / item.name)
    shutil.copy2(REPO / 'templates/IncidentSearch.tla', case)
    case_manifest = case / 'manifest.json'
    review_note = case / 'scope-review.md'
    review_note.write_text('TEST FIXTURE ONLY: user approved the reservation scope, controls and ownership contract.\n')
    cli('diagnosis-requires-user', 'accept_spec.py', case_manifest, '--review', review_note,
        '--by', 'agent', '--property', 'KeepsB', expected=2)
    cli('spec-is-not-user-review', 'accept_spec.py', case_manifest, '--review', case / 'spec.md',
        '--by', 'user', '--property', 'KeepsB', expected=2)
    cli('accept-reservation', 'accept_spec.py', case_manifest, '--review', review_note, '--by', 'user', '--property', 'KeepsB')
    reused = json.loads(case_manifest.read_text())
    reused['workflow'] = 'agent-driven'
    del reused['accepted']['incident_scopes']
    reuse_path = case / 'previous-approval.json'
    save(reuse_path, reused)
    blocked = cli('reuse-needs-incident-scope', 'check-incident.sh', reuse_path, 'queued', out / 'missing-scope', expected=2)
    assert 'user approval' in blocked['error']
    paired = out / 'contract-controls'
    cli('contract-controls', 'run_checks.py', case_manifest, '--out', paired)
    results = {r['id']: r for r in json.loads((paired / 'results.json').read_text())['results']}
    assert all(r['timeout_seconds'] == 900 for r in results.values())
    assert results['hunt-queued']['violated'] == ['KeepsB'] and results['hunt-drained']['status'] == 'PROPERTY_PASS'
    assert results['queued']['status'] == 'INCIDENT_MATCH' and results['drained']['status'] == 'NO_MATCH_WITHIN_BOUNDS'
    verdict = cli('incident-is-not-conformance', 'check_convergence.py', case_manifest, '--results', paired / 'results.json', expected=1)
    assert verdict['conformance'] == 'INCOMPLETE'
    states = json.loads(Path(results['queued']['counterexample']).read_text())['counterexample']['state']
    actual = json.loads(subprocess.check_output([sys.executable, source / 'reservation.py']))
    assert [s['owner'] for _, s in states] == actual == ['A', 'A', 'free', 'B', 'free', 'free']
    point = results['queued']['first_divergence']
    assert (point['previous_state'], point['state']) == (4, 5)
    assert 'B owns the slot' in point['contracts']['KeepsB']
    assert states[3][1]['fvContracts']['KeepsB'] and not states[4][1]['fvContracts']['KeepsB']
    assert not states[4][1]['emptyLookup'] and states[5][1]['emptyLookup']
    initial_point = results['already-lost']['first_divergence']
    assert initial_point['previous_state'] is None and initial_point['state'] == 1
    assert results['already-lost']['diagnosis'] == 'CAUSE_NOT_DIAGNOSED'
    assert json.loads(subprocess.check_output([sys.executable, source / 'reservation.py', '--drain']))[-1] == 'B'
    localized = cli('breach-before-observation', 'check-incident.sh', case_manifest, 'queued', out / 'localized')
    assert localized['first_divergence'] == point and localized['status'] == 'CAUSE_NOT_DIAGNOSED'
    conditional = cli('injected-is-conditional', 'check-incident.sh', case_manifest, 'injected', out / 'conditional')
    assert conditional['status'] == 'CAUSE_NOT_DIAGNOSED' and conditional['search_status'] == 'INCIDENT_MATCH'
    assert 'KeepsB' in conditional['first_divergence']['contracts']
    assert results['queued']['diagnosis'] == results['injected']['diagnosis'] == 'CAUSE_NOT_DIAGNOSED'
    selected = out / 'one-incident'
    assert cli('one-incident', 'check-incident.sh', case_manifest, 'drained', selected, expected=1)['status'] == 'NO_MATCH_WITHIN_BOUNDS'
    assert [r['id'] for r in json.loads((selected / 'results.json').read_text())['results']] == ['drained']
    unordered = cli('unordered-observations', 'run_tlc.py', '--mode', 'incident', '--spec', case / 'ReservationIncident.tla',
                    '--config', case / 'Unordered.cfg', '--out', out / 'unordered')
    assert unordered['status'] == 'INCIDENT_MATCH' and unordered['timeout_seconds'] == 900
    cli('preserve-incident-run', 'check-incident.sh', case_manifest, 'drained', selected, expected=2)
    cli('incident-requires-its-property', 'run_tlc.py', '--mode', 'incident', '--spec', case / 'ReservationIncident.tla',
        '--config', case / 'HuntQueued.cfg', '--out', out / 'wrong-incident-property', expected=2)
    expired = cli('incident-timeout', 'run_tlc.py', '--mode', 'incident', '--spec', case / 'ReservationIncident.tla',
                  '--config', case / 'Queued.cfg', '--timeout', '0.001', '--out', out / 'incident-timeout', expected=2)
    assert expired['status'] == 'INCOMPLETE' and expired['timeout'] and expired['timeout_seconds'] == 0.001
    limited = json.loads(case_manifest.read_text())
    # A packaged manifest can express the same source root relative to a different directory.
    limited['source']['root'] += '/.'
    queued_check = next(check for check in limited['checks'] if check['id'] == 'queued')
    queued_check['timeout'] = 0.001
    limited_manifest = case / 'short-run.json'
    save(limited_manifest, limited)
    limited_out = out / 'manifest-timeout'
    cli('manifest-timeout', 'check-incident.sh', limited_manifest, 'queued', limited_out, expected=2)
    expired = json.loads((limited_out / 'queued/result.json').read_text())
    assert expired['status'] == 'INCOMPLETE' and expired['timeout'] and expired['timeout_seconds'] == 0.001
    queued_check['state_contracts']['KeepsB'] = 'A different interpretation of the obligation.'
    save(limited_manifest, limited)
    changed_scope = cli('changed-contract-needs-review', 'check-incident.sh', limited_manifest, 'queued',
                        out / 'changed-scope', expected=2)
    assert 'user approval' in changed_scope['error']
    audit = case / 'dependencies.json'
    review = json.loads(audit.read_text())
    review['contracts'][0]['actions'] = ['UnmodeledCallback']
    save(audit, review)
    invalid = cli('unmapped-contract', 'check-incident.sh', case_manifest, 'queued', out / 'unmapped-contract', expected=2)
    assert 'scoped actions' in invalid['error'], invalid
    final = dict(status='PASS', checks=checks, count=len(checks), tool='real TLC; no mocked model-checker verdicts', artifacts=str(out))
    save(out / 'report.json', final)
    print(json.dumps(dict(status='PASS', count=len(checks), report=str(out / 'report.json')), indent=2))


if __name__ == '__main__':
    main()
