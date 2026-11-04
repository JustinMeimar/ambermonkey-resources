#!/usr/bin/env python3
"""Capture two profiled, independent launches of Speedometer 3 with every Ion
compilation's template, lifecycle and unlink."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture

BRANCH = 'justin/ion-recurrence/0-6-implied-template-savings'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_template_savings.py')]
LOG = 'ionRecurrence:3'
LAUNCHES = 2
WORKLOAD = 'speedometer3'
# Template contexts include profiler instrumentation, so every launch is profiled alike.
PROFILER = {
    'MOZ_PROFILER_STARTUP': '1',
    'MOZ_PROFILER_STARTUP_FEATURES': 'js,cpu',
    'MOZ_PROFILER_STARTUP_FILTERS': 'GeckoMain,DOM Worker',
    'MOZ_PROFILER_STARTUP_INTERVAL': '1',
    'MOZ_PROFILER_STARTUP_ENTRIES': '1GiB',
}
# Gathers the profile from live processes at the end of the workload.
GATHER = Path(__file__).resolve().parent / 'gather_profile.cjs'
GATHER_TIMEOUT_MS = 1_200_000
PREFS = {'speedometer3': {'javascript.options.jithints': 'true'},
         'speedometer3-hints-off': {'javascript.options.jithints': 'false'}}


def launch_directory(directory, launch):
    return directory / f'launch-{launch}'


def command(variant, directory):
    extra = {**PROFILER, 'ION_WARMUP_PROFILE': str(directory / 'profile.json'),
             'MOZ_HEADLESS': '1'}
    invocation = capture.browser_command(WORKLOAD, None, directory, LOG, extra, PREFS[variant])
    return [*invocation, '--browsertime-arg', f'postScript={GATHER}',
            '--browsertime-arg', f'timeouts.script={GATHER_TIMEOUT_MS}']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=PREFS)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = (capture.ROOT / 'artifacts/ion-template-savings'
                 / f'{time.time_ns()}-{args.variant}')
    commands = {n: command(args.variant, launch_directory(directory, n))
                for n in range(1, LAUNCHES + 1)}
    if args.dry_run:
        print(json.dumps({'commands': commands, 'prefs': PREFS[args.variant]}, indent=2))
        return
    for path in ANALYZERS:
        if not path.exists():
            sys.exit(f'{path} is missing; check out {BRANCH}.')
    recurrence = capture.load(ANALYZERS[0])
    if not capture.contains(capture.LIBXUL, b'IONREC {"schema":%d,"event":"request"'
                            % recurrence.SCHEMA):
        sys.exit(f'Rebuild the release browser from {BRANCH} '
                 f'(IONREC schema {recurrence.SCHEMA}).')
    if not capture.contains(capture.LIBXUL, b'last_ic_stub_us'):
        sys.exit(f'libxul.so lacks the last IC stub fields; rebuild from {BRANCH}.')
    directory.mkdir(parents=True)
    metadata = {
        'variant': args.variant, 'directory': str(directory), 'commands': commands,
        'profiler': PROFILER, 'prefs': PREFS[args.variant], 'log': LOG,
        **capture.provenance(directory, capture.LIBXUL, [*ANALYZERS, GATHER], __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(None, drop=(*PROFILER, 'ION_WARMUP_PROFILE'))
    for launch, invocation in commands.items():
        capture_dir = launch_directory(directory, launch)
        error = capture.run_browser(invocation, capture_dir, env, None, PREFS[args.variant])
        if error:
            sys.exit(f'launch {launch}: {error}')
        if not (capture_dir / 'profile.json').exists():
            sys.exit(f'launch {launch}: no gathered profile')
        records, _ = recurrence.read_traces(sorted(capture_dir.glob('trace*.moz_log')))
        if not any(r['key_valid'] and r['outcome'] == 'installed' and recurrence.guest(r)
                   for r in records):
            sys.exit(f'launch {launch}: no guest Ion compilation installed a valid template')
    if capture.digest(capture.LIBXUL) != metadata['binary_sha256']:
        sys.exit('Browser changed during capture; discard this observation.')
    result = {**metadata, 'completed_ns': time.time_ns()}
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
