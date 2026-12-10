#!/usr/bin/env python3
"""Shared JSON, process and Java helpers; verification lives in the task scripts."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def read_manifest(path):
    manifest = read_json(path)
    if manifest.get('version') != 1 or manifest.get('workflow') not in ('agent-driven', 'user-intent-driven', 'diagnose'):
        raise ValueError('Manifest requires version 1 and a supported FV workflow')
    if not manifest['source']['files']:
        raise ValueError('Source scope must contain relevant implementation files')
    return manifest


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def execute(command, cwd, timeout, log, env=None):
    """Bound the entire process group, including children of test commands."""
    with Path(log).open('w') as output:
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdout=output,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            return proc.wait(timeout=timeout), False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            # A parent may exit while a child ignores SIGTERM.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            return proc.returncode, True


def tla_tools_path():
    cache = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache'))
    return Path(os.environ.get('TLA2TOOLS', cache / 'fv/tla2tools.jar')).expanduser().resolve()


def community_modules_path():
    cache = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache'))
    # Keep it outside TLC's directory to avoid its manifest's implicit classpath.
    return Path(os.environ.get('COMMUNITY_MODULES', cache / 'fv/community/CommunityModules-deps.jar')).expanduser().resolve()


def java_command():
    jar = tla_tools_path()
    if not jar.is_file():
        raise ValueError('Run scripts/setup.py or set TLA2TOOLS to an official tla2tools.jar')
    jars = [str(jar)]
    community = community_modules_path()
    if community.is_file() or os.environ.get('COMMUNITY_MODULES'):
        jars.append(str(community))
    return [os.environ.get('JAVA', 'java'), '-XX:+UseParallelGC', '-cp', os.pathsep.join(jars)], {p: digest(p) for p in jars}


def run_cli(parser, operation):
    args = parser.parse_args()
    for key, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, key, value.resolve())
    try:
        if hasattr(args, 'timeout') and args.timeout <= 0:
            raise ValueError('Timeout must be positive')
        result = operation(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result = dict(status='INCOMPLETE', error=str(error), exit_code=2)
    print(json.dumps(result, indent=2, sort_keys=True))
    return result.get('exit_code', 0)
