#!/usr/bin/env python3
"""One run of the Octane benchmarks of 0-9-ic-regions-octane, on the release
shell with Ion and JIT hints off, each benchmark in its own process, with or
without monomorphic Baseline code."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(os.environ.get('FIREFOX_ROOT', '/home/justin/spidermonkey/firefox'))
SHELL = ROOT / 'build-shell-release/dist/bin/js'
OCTANE = ROOT / 'js/src/octane'
BENCHMARKS = ['typescript', 'code-load', 'raytrace', 'earley-boyer', 'splay',
              'deltablue']
VARIANTS = {
    'baseline': ['--no-ion', '--disable-jithints'],
    'mono': ['--no-ion', '--disable-jithints', '--baseline-mono'],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=VARIANTS)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = ROOT / 'artifacts/mono-baseline-octane' / f'{time.time_ns()}-{args.variant}'
    command = [str(SHELL), *VARIANTS[args.variant]]
    report = {'directory': str(directory), 'command': command, 'cwd': str(OCTANE)}
    if args.dry_run:
        print(json.dumps(report, indent=2))
        return
    directory.mkdir(parents=True)
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('JIT_OPTION_')}
    report['logs'] = {}
    for benchmark in BENCHMARKS:
        log = directory / f'{benchmark}.log'
        with log.open('w') as out:
            status = subprocess.run([*command, f'run-{benchmark}.js'], cwd=OCTANE,
                                    env=env, stdout=out,
                                    stderr=subprocess.STDOUT).returncode
        if status:
            sys.exit(f'{benchmark} exited {status}; see {log}')
        report['logs'][benchmark] = str(log)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
