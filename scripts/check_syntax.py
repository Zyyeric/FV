#!/usr/bin/env python3
"""Parse and semantically check a TLA+ module with SANY."""
import argparse
from pathlib import Path
import re
import sys
from common import digest, execute, java_command, run_cli, write_json

def sany(spec, out, timeout):
    if (out / 'sany.log').exists():
        raise ValueError('Use a fresh output directory to preserve evidence')
    command, tool_hashes = java_command()
    command += ['tla2sany.SANY', spec.name]
    rc, expired = execute(command, spec.parent, timeout, out / 'sany.log')
    text = (out / 'sany.log').read_text(errors='replace')
    ok = rc == 0 and not expired and not re.search(r'\*\*\* Errors|Fatal errors|Could not parse|Parse Error|Semantic errors', text) and f'Semantic processing of module {spec.stem}' in text
    return dict(status='SYNTAX_PASS' if ok else 'INCOMPLETE', exit_code=0 if ok else 2,
                command=command, tool_hashes=tool_hashes, log=str(out / 'sany.log'), process_exit=rc, timeout=expired)


def main(args):
    args.out.mkdir(parents=True, exist_ok=True)
    result = sany(args.spec, args.out, args.timeout)
    result['inputs'] = {str(args.spec): digest(args.spec)}
    write_json(args.out / 'result.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout', type=float, default=60)
    sys.exit(run_cli(parser, main))
