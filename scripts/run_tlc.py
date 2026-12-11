#!/usr/bin/env python3
"""Run TLC and interpret complete verification results."""
import argparse
import os
from pathlib import Path
import re
import sys
from common import digest, execute, java_command, run_cli, write_json
from incident import first_divergence

DEFAULT_TLC_TIMEOUT = 15 * 60

ERROR = re.compile(r"Semantic errors|Fatal errors|Parsing or semantic analysis failed|"
                   r"Parse Error|Could not parse|Unknown operator|Error: (?!Invariant |"
                   r"Temporal propert|Action property |Deadlock reached|The behavior up to|"
                   r"The following behavior)")
VIOLATION = re.compile(r"(?:Invariant|Action property|Temporal property) (\w+) (?:is|was) violated")
CFG_KEYS = set('CONSTANT CONSTANTS INIT NEXT SPECIFICATION INVARIANT INVARIANTS PROPERTY PROPERTIES CONSTRAINT CONSTRAINTS ACTION_CONSTRAINT ACTION_CONSTRAINTS SYMMETRY VIEW ALIAS CHECK_DEADLOCK POSTCONDITION'.split())

def cfg_sections(path):
    sections = {}
    section = None
    nesting = 0
    # Quoted values and nested comments cannot enable properties.
    for token in re.findall(r'\(\*|\*\)|\\\*[^\n]*|"(?:\\.|[^"\\])*"|[A-Za-z_][A-Za-z_0-9]*|\S', Path(path).read_text()):
        if token == '(*':
            nesting += 1
        elif token == '*)' and nesting:
            nesting -= 1
        elif nesting or token.startswith(('"', '\\*')):
            continue
        elif token in CFG_KEYS:
            section = token
            sections.setdefault(section, [])
        elif section:
            sections[section].append(token)
    if nesting:
        raise ValueError('Unterminated configuration comment')
    return sections


def enabled_properties(config):
    sections = cfg_sections(config)
    return set(sum((sections.get(k, []) for k in ('INVARIANT', 'INVARIANTS', 'PROPERTY', 'PROPERTIES')), []))


def run_tlc(spec, config, mode, out, timeout=DEFAULT_TLC_TIMEOUT, required=(), trace=None, depth=100, samples=100,
            state_contracts=None):
    """Check for violations before TLC's success message."""
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'tlc.log').exists():
        raise ValueError('Use a fresh output directory to preserve evidence')
    if mode not in ('check', 'witness', 'simulate', 'trace', 'incident') or depth <= 0 or samples <= 0:
        raise ValueError('Use a supported mode and positive simulation depth/sample count')
    enabled = enabled_properties(config)
    missing = set(required) - enabled
    if missing:
        raise ValueError(f'Properties not enabled in {config}: {sorted(missing)}')
    witnesses = sorted(p for p in enabled if p.startswith('Witness_'))
    if mode == 'witness' and not witnesses:
        raise ValueError('Witness mode requires enabled Witness_* invariants')
    if mode == 'trace' and enabled != {'TraceNotFullyMatched'}:
        raise ValueError('Trace mode checks only TraceNotFullyMatched; check correctness separately')
    if mode == 'incident' and enabled != {'NoIncidentMatch'}:
        raise ValueError('Incident search requires exactly one enabled property: NoIncidentMatch')
    command, tool_hashes = java_command()
    command += ['tlc2.TLC', '-config', str(config), '-workers', '1', '-coverage', '1',
                '-metadir', str(out / 'states'), '-noGenerateSpecTE']
    if mode == 'witness':
        command += ['-continue']
    else:
        command += ['-dumpTrace', 'json', str(out / 'cex.json')]
    if mode in ('trace', 'incident'):
        command += ['-deadlock']
    if mode == 'simulate':
        command += ['-simulate', f'num={samples}', '-depth', str(depth)]
    command += [spec.stem]
    env = dict(os.environ, FV_TRACE=str(trace or ''))
    rc, expired = execute(command, spec.parent, timeout, out / 'tlc.log', env)
    text = (out / 'tlc.log').read_text(errors='replace')
    violated = sorted(set(VIOLATION.findall(text)))
    if 'Temporal properties were violated' in text:
        sections = cfg_sections(config)
        temporal = sections.get('PROPERTY', []) + sections.get('PROPERTIES', [])
        violated.append(temporal[0] if len(temporal) == 1 else 'TEMPORAL')
    if 'Deadlock reached' in text:
        violated.append('DEADLOCK')
    finished = bool(re.search(r'^Finished in ', text, re.M))
    explored = finished and bool(re.search(r'\b0 states left on queue', text))
    complete = explored and bool(re.search(r'Model checking completed\. No error has been found', text))
    coverage = {}
    for name, distinct, total in re.findall(r'^<([\w]+)(?:\([^\n]*?\))? line \d+,[^\n]*>: (\d+):(\d+)\s*$', text, re.M):
        coverage[name] = coverage.get(name, 0) + int(total)
    result = dict(status='INCOMPLETE', exit_code=2, mode=mode, process_exit=rc,
                  timeout=expired, timeout_seconds=timeout, command=command, tool_hashes=tool_hashes,
                  log=str(out / 'tlc.log'), violated=violated, enabled_properties=sorted(enabled),
                  coverage=coverage, exhaustive=False)
    if expired or ERROR.search(text) or not finished:
        return result
    # Known TLC findings use exits 10 (deadlock), 11/12 (safety) and 13 (liveness).
    # With -continue some releases return 0 despite violations.
    if rc not in (0, 10, 11, 12, 13):
        return result
    if mode == 'incident':
        if violated == ['NoIncidentMatch'] and (out / 'cex.json').is_file():
            result.update(status='INCIDENT_MATCH', diagnosis='CAUSE_NOT_DIAGNOSED', exit_code=0)
        elif complete and rc == 0 and not violated:
            result.update(status='NO_MATCH_WITHIN_BOUNDS', exhaustive=True, exit_code=1)
    elif mode == 'trace':
        if violated == ['TraceNotFullyMatched']:
            result.update(status='CONFORMANT_OBSERVED', exit_code=0)
        elif complete and rc == 0 and not violated:
            depth_match = re.search(r'depth of the complete state graph search is (\d+)', text)
            # Generated adapters consume exactly one event per transition, no hidden steps.
            matched = int(depth_match[1]) if depth_match else 0
            result.update(status='TRACE_REJECTED', exit_code=1, matched_events=matched,
                          first_divergence=matched + 1)
    elif mode == 'witness':
        result['reached'] = sorted(set(violated) & set(witnesses))
        result['not_reached'] = sorted(set(witnesses) - set(violated))
        if explored and not (set(violated) - set(witnesses)):
            ok = not result['not_reached']
            result.update(status='WITNESSES_REACHED' if ok else 'WITNESS_MISSING', exit_code=0 if ok else 1, exhaustive=True)
    elif violated:
        result.update(status='PROPERTY_VIOLATION', exit_code=1)
    elif mode == 'check' and complete and rc == 0:
        result.update(status='PROPERTY_PASS', exit_code=0, exhaustive=True)
    elif mode == 'simulate' and rc == 0 and re.search(r'[1-9]\d* traces generated', text):
        result.update(status='SAMPLED_NO_VIOLATION', exit_code=0)
    if (out / 'cex.json').exists():
        result['counterexample'] = str(out / 'cex.json')
        if mode == 'incident':
            result['counterexample_sha256'] = digest(out / 'cex.json')
            if result['status'] == 'INCIDENT_MATCH':
                temporal = bool({'PROPERTY', 'PROPERTIES'} & cfg_sections(config).keys())
                result['first_divergence'] = first_divergence(out / 'cex.json', state_contracts or {}, temporal)
    return result


def main(args):
    result = run_tlc(args.spec, args.config, args.mode, args.out, args.timeout,
                     args.require_property, args.trace, args.depth, args.samples)
    result['inputs'] = {str(p): digest(p) for p in (args.spec, args.config)}
    write_json(args.out / 'result.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout', type=float, default=DEFAULT_TLC_TIMEOUT,
                        help='Wall-clock limit in seconds (default: %(default)s)')
    parser.add_argument('--mode', choices=['check', 'witness', 'simulate', 'trace', 'incident'], default='check')
    parser.add_argument('--require-property', action='append', default=[])
    parser.add_argument('--trace', type=Path)
    parser.add_argument('--depth', type=int, default=100)
    parser.add_argument('--samples', type=int, default=100)
    sys.exit(run_cli(parser, main))
