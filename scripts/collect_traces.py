#!/usr/bin/env python3
"""Collect real implementation traces with source provenance and a wall timeout."""
import argparse
from pathlib import Path
import sys
from common import digest, execute, run_cli, write_json
from evidence import source_state

def collect(source, files, command, out, timeout):
    before = source_state(source, files)
    out.parent.mkdir(parents=True, exist_ok=True)
    rc, expired = execute(command, source, timeout, out)
    ok = rc == 0 and not expired and before == source_state(source, files)
    result = dict(status='COLLECTED' if ok else 'INCOMPLETE', source=before,
                  trace_sha256=digest(out), command=command, process_exit=rc,
                  timeout=expired, exit_code=0 if ok else 2)
    write_json(out.with_suffix('.provenance.json'), result)
    return result


def main(args):
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        raise ValueError('Collect requires a command')
    return collect(args.source, args.source_file, command, args.out, args.timeout)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--source-file', action='append', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout', type=float, default=60)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    sys.exit(run_cli(parser, main))
