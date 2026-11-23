#!/usr/bin/env python3
"""One run of the Octane benchmarks that regions barely move, on the release
shell with Ion off, each benchmark in its own process, with or without IC
region versioning, and with a cap on the versions per region."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
from ic_regions import MONOMORPHIC, VARIANTS, VERSION_CAPS

ROOT = Path(os.environ.get('FIREFOX_ROOT', '/home/justin/spidermonkey/firefox'))
SHELL = ROOT / 'build-shell-release/dist/bin/js'
OCTANE = ROOT / 'js/src/octane'
BENCHMARKS = ['typescript', 'code-load', 'raytrace', 'earley-boyer', 'splay',
              'deltablue']


def variant_flags(variant):
    if variant == 'baseline':
        return ['--no-ion']
    if variant == 'regions-counted':
        return ['--no-ion', '--baseline-ic-regions']
    flags = ['--no-ion', '--baseline-ic-regions',
             f'--baseline-ic-region-max-versions={VERSION_CAPS[variant]}']
    if variant in MONOMORPHIC:
        flags.append('--baseline-ic-region-require-monomorphic')
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=VARIANTS)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = ROOT / 'artifacts/ic-regions-octane' / f'{time.time_ns()}-{args.variant}'
    command = [str(SHELL), *variant_flags(args.variant)]
    report = {'directory': str(directory), 'command': command, 'cwd': str(OCTANE)}
    counted = args.variant == 'regions-counted'
    if counted:
        report['stats'] = str(directory / 'stats')
    if args.dry_run:
        print(json.dumps(report, indent=2))
        return
    directory.mkdir(parents=True)
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('JIT_OPTION_') and key != 'JS_IC_REGION_STATS'}
    report['logs'] = {}
    for benchmark in BENCHMARKS:
        if counted:
            stats = directory / 'stats' / benchmark
            stats.mkdir(parents=True)
            env['JS_IC_REGION_STATS'] = str(stats)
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
