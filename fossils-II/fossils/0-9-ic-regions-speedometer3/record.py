#!/usr/bin/env python3
"""One Speedometer 3 launch of the release browser with Ion off, with or
without IC region versioning, and with a cap on the versions per region."""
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
OBJDIR = ROOT / 'build-browser-release'
BROWSER = OBJDIR / 'dist/bin/firefox'
PREFS = ['javascript.options.ion=false']
REGIONS = {'JIT_OPTION_baselineICRegions': 'true'}


def variant_environment(variant):
    if variant == 'baseline':
        return {}
    if variant == 'regions-counted':
        # Content processes write their counters only outside the sandbox.
        return {**REGIONS, 'MOZ_DISABLE_CONTENT_SANDBOX': '1'}
    environment = {**REGIONS,
                   'JIT_OPTION_baselineICRegionMaxVersions': str(VERSION_CAPS[variant])}
    if variant in MONOMORPHIC:
        environment['JIT_OPTION_baselineICRegionRequireMonomorphic'] = 'true'
    return environment


def raptor_command(environment):
    return ['./mach', 'raptor', '-t', 'speedometer3', '--app', 'firefox',
            '--binary', str(BROWSER), '--browser-cycles', '1', '--page-cycles', '1',
            *(arg for pref in PREFS for arg in ('--setpref', pref)),
            *(arg for key, value in {'MOZ_HEADLESS': '1', **environment}.items()
              for arg in ('--setenv', f'{key}={value}'))]


def run(command, directory):
    mozconfig = json.loads((OBJDIR / 'mozinfo.json').read_text())['mozconfig']
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('JIT_OPTION_') and key != 'JS_IC_REGION_STATS'}
    env['MOZCONFIG'] = mozconfig
    with (directory / 'harness.log').open('w') as log:
        return subprocess.run(command, cwd=ROOT, env=env, stdout=log,
                              stderr=subprocess.STDOUT).returncode


def extract_perfherder_data(directory):
    marker = 'PERFHERDER_DATA: '
    with (directory / 'harness.log').open() as log:
        line = next(line for line in log if marker in line)
    results = directory / 'perfherder-data.json'
    results.write_text(line.split(marker, 1)[1])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=VARIANTS)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = (ROOT / 'artifacts/ic-regions-speedometer3' /
                 f'{time.time_ns()}-{args.variant}')
    environment = variant_environment(args.variant)
    report = {'directory': str(directory)}
    if args.variant == 'regions-counted':
        report['stats'] = str(directory / 'stats')
        environment['JS_IC_REGION_STATS'] = report['stats']
    command = raptor_command(environment)
    report['command'] = command
    if args.dry_run:
        print(json.dumps(report, indent=2))
        return
    directory.mkdir(parents=True)
    if 'stats' in report:
        Path(report['stats']).mkdir()
    if status := run(command, directory):
        sys.exit(f'raptor exited {status}; see {directory / "harness.log"}')
    report['results'] = str(extract_perfherder_data(directory))
    print(json.dumps(report))


if __name__ == '__main__':
    main()
