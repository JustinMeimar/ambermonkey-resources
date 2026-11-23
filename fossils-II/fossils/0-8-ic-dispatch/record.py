#!/usr/bin/env python3
"""One Speedometer 3 launch of the AOT browser under one IC dispatch variant."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(os.environ.get('FIREFOX_ROOT', '/home/justin/spidermonkey/firefox'))
OBJDIR = ROOT / 'build-browser-release-aot'
BROWSER = OBJDIR / 'dist/bin/firefox'
RUNS = Path(__file__).resolve().parents[3] / 'oopsla-2027/artifacts/0-8-ic-dispatch/runs'
# Isolated content keeps the Spectre mitigations it starts with, so every
# process attaches stubs compiled under the context its guards name.
PREFS = ['javascript.options.spectre.disable_for_isolated_content=false']
IMAGE = {'JIT_OPTION_useAOTImage': 'true', 'JIT_OPTION_useAOTBaseline': 'false'}
VARIANTS = {
    'runtime': {},
    **{f'aot-{policy}': {**IMAGE, 'JIT_OPTION_aotICDispatch': policy}
       for policy in ('0', '1', '2', 'd')},
    'aot-d-max-8': {**IMAGE, 'JIT_OPTION_aotICDispatch': 'd8'},
    'aot-d-max-16': {**IMAGE, 'JIT_OPTION_aotICDispatch': 'd16'},
    **{f'aot-{policy}-site': {**IMAGE, 'JIT_OPTION_aotICDispatch': policy,
                              'JIT_OPTION_aotICDispatchPerSite': 'true'}
       for policy in ('1', '2', 'd')},
}


def raptor_command(environment):
    return ['./mach', 'raptor', '-t', 'speedometer3', '--app', 'firefox',
            '--binary', str(BROWSER), '--browser-cycles', '1', '--page-cycles', '1',
            *(arg for pref in PREFS for arg in ('--setpref', pref)),
            *(arg for key, value in {'MOZ_HEADLESS': '1', **environment}.items()
              for arg in ('--setenv', f'{key}={value}'))]


def run(command, directory, extra_env=None):
    directory.mkdir(parents=True)
    mozconfig = json.loads((OBJDIR / 'mozinfo.json').read_text())['mozconfig']
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('JIT_OPTION_')}
    env.update(MOZCONFIG=mozconfig, **(extra_env or {}))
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
    directory = RUNS / f'{time.time_ns()}-{args.variant}'
    command = raptor_command(VARIANTS[args.variant])
    if args.dry_run:
        print(json.dumps({'directory': str(directory), 'command': command}, indent=2))
        return
    status = run(command, directory)
    if status:
        sys.exit(f'raptor exited {status}; see {directory / "harness.log"}')
    print(json.dumps({'directory': str(directory), 'command': command,
                      'results': str(extract_perfherder_data(directory))}))


if __name__ == '__main__':
    main()
