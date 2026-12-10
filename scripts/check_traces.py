#!/usr/bin/env python3
"""Generate TLA+ trace adapters and check complete execution conformance."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from common import digest, read_json, read_manifest, run_cli, write_json
from evidence import snapshot
from run_tlc import DEFAULT_TLC_TIMEOUT, cfg_sections, run_tlc

IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

def tla_value(value):
    if isinstance(value, bool):
        return 'TRUE' if value else 'FALSE'
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        if not value.isascii():
            raise ValueError('Trace strings must be ASCII; document an abstraction for other values')
        return json.dumps(value)
    if isinstance(value, list):
        return '<<' + ', '.join(map(tla_value, value)) + '>>'
    if isinstance(value, dict) and value and all(IDENT.fullmatch(k) for k in value):
        return '[' + ', '.join(k + ' |-> ' + tla_value(v) for k, v in sorted(value.items())) + ']'
    raise ValueError(f'Unsupported TLA+ trace value: {value!r}')


def prepare_trace(spec, config, trace, mapping, out):
    """Produce a checking module, never a competing model. No hidden transitions."""
    data = read_json(mapping)
    variables, actions = data['variables'], data['actions']
    if not variables or not actions or not all(IDENT.fullmatch(v) for v in variables):
        raise ValueError('Mapping needs variables and named actions')
    if not all(IDENT.fullmatch(a) for a in actions):
        raise ValueError('Invalid action name')
    events = [json.loads(line) for line in trace.read_text().splitlines() if line.strip()]
    if len(events) < 2:
        raise ValueError('Trace needs initial state and at least one observed transition')
    for i, event in enumerate(events):
        if event.get('seq') != i or not all(k in event for k in ('action', 'state', 'operation', 'thread', 'outcome', 'params')):
            raise ValueError(f'Malformed or unordered trace event {i + 1}')
        if set(event['state']) != set(variables):
            raise ValueError(f'Event {i + 1} must record every mapped variable')
        if (i == 0 and event['action'] != 'Init') or (i > 0 and event['action'] not in actions):
            raise ValueError(f'Unknown action at event {i + 1}')
    # Empty params are encoded as a sequence; actions without parameters do not read it.
    for event in events:
        if event['params'] == {}:
            event['params'] = []
    stage = out / 'model'
    stage.mkdir(parents=True, exist_ok=True)
    for module in spec.parent.glob('*.tla'):
        if module.stem not in ('Trace', 'TraceData'):
            shutil.copy2(module, stage / module.name)
    (stage / 'TraceData.tla').write_text('---- MODULE TraceData ----\nEXTENDS Integers, Sequences\nEvents == ' + tla_value(events) + '\n====\n')
    initial = ' /\\ '.join(f'{v} = Events[1].state.{v}' for v in variables)
    observed = ' /\\ '.join(f"{v}' = event.state.{v}" for v in variables)
    branches = ' \\/ '.join(f'(event.action = {json.dumps(name)} /\\ ({expression}))' for name, expression in actions.items())
    (stage / 'Trace.tla').write_text(f'''---- MODULE Trace ----
EXTENDS {spec.stem}, TraceData
VARIABLE fvCursor
TraceInit == /\\ Init
             /\\ {initial}
             /\\ fvCursor = 1
TraceNext == IF fvCursor < Len(Events)
             THEN LET event == Events[fvCursor + 1] IN
                  /\\ ({branches})
                  /\\ {observed}
                  /\\ fvCursor' = fvCursor + 1
             ELSE FALSE
TraceNotFullyMatched == fvCursor < Len(Events)
====
''')
    # Constants/overrides are explicit; no baseline constraints or symmetry carried over.
    (stage / 'Trace.cfg').write_text(config.read_text() + '\nINIT TraceInit\nNEXT TraceNext\nINVARIANT TraceNotFullyMatched\nCHECK_DEADLOCK FALSE\n')
    forbidden = set(cfg_sections(config)) - {'CONSTANT', 'CONSTANTS'}
    if forbidden:
        raise ValueError(f'Trace constants config may contain only CONSTANT(S), got {sorted(forbidden)}')
    return stage / 'Trace.tla', stage / 'Trace.cfg', sorted({e['action'] for e in events[1:]})


def check_trace(check, base, out, source_revision):
    timeout = check.get('timeout', DEFAULT_TLC_TIMEOUT)
    if timeout <= 0:
        raise ValueError('Check timeout must be positive')
    trace = base / check['trace']
    if check['kind'] == 'trace':
        provenance = read_json(base / check['provenance'])
        if provenance['source'] != source_revision or provenance['trace_sha256'] != digest(trace) or provenance['status'] != 'COLLECTED':
            raise ValueError('Trace provenance is stale or incomplete; recollect from real code')
    spec, config, actions = prepare_trace(base / check['spec'], base / check['config'],
                                          trace, base / check['mapping'], out)
    result = run_tlc(spec, config, 'trace', out, timeout, trace=trace)
    result['observed_actions'] = actions if result['status'] == 'CONFORMANT_OBSERVED' else []
    return result


def main(args):
    manifest = read_manifest(args.manifest)
    check = next((c for c in manifest['checks'] if c['id'] == args.check_id), None)
    if check is None or check['mode'] != 'trace':
        raise ValueError('Select a trace check from the manifest')
    before = snapshot(args.manifest)
    result = check_trace(check, args.manifest.parent, args.out, before['source'])
    result['snapshot'] = before
    if before != snapshot(args.manifest):
        result.update(status='INCOMPLETE', exit_code=2, error='Inputs changed during trace checking')
    write_json(args.out / 'result.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('check_id')
    parser.add_argument('--out', type=Path, required=True)
    sys.exit(run_cli(parser, main))
