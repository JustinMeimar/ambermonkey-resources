#!/usr/bin/env python3
"""Capture profiled, independent browser launches for the warmup of what
instances installed."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture
import navbench_routes

BRANCH = 'justin/ion-recurrence/0-6-warmup-savings'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_recurrence_warmup.py')]
LOG = 'ionRecurrence:3'
LAUNCHES = 2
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
WORKLOADS = ('speedometer3', 'jetstream3', *navbench_routes.routes())
# Each workload runs as shipped, with JIT hints, and as a control without them.
HINTS_OFF = '-hints-off'


def workload(variant):
    return variant.removesuffix(HINTS_OFF)


def prefs(variant):
    return {'javascript.options.jithints': 'false'} if variant.endswith(HINTS_OFF) else {}


def launch_directory(directory, launch):
    return directory / f'launch-{launch}'


def command(variant, plan, directory):
    extra = {**PROFILER, 'ION_WARMUP_PROFILE': str(directory / 'profile.json'),
             'MOZ_HEADLESS': '1'}
    invocation = capture.browser_command(workload(variant), plan, directory, LOG, extra,
                                         prefs(variant))
    if plan:
        return [*invocation, '--postScript', str(GATHER)]
    return [*invocation, '--browsertime-arg', f'postScript={GATHER}',
            '--browsertime-arg', f'timeouts.script={GATHER_TIMEOUT_MS}']


def check_coverage(warmup, records, profile):
    if not profile.exists():
        raise ValueError(f'no gathered profile at {profile}')
    valid = [r for r in records if r['key_valid']]
    result = warmup.warmup(valid, warmup.read_profile(profile), {})
    return {'profiled_threads': len(result['threads']),
            'attributed_instances': len(result['functions']),
            'excluded': result['excluded'],
            'max_process_start_skew_us': result['max_process_start_skew_us']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=(*WORKLOADS, *(w + HINTS_OFF for w in WORKLOADS)))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = capture.ROOT / 'artifacts/ion-warmup' / f'{time.time_ns()}-{args.variant}'
    plan = capture.plan_for(workload(args.variant))
    commands = {n: command(args.variant, plan, launch_directory(directory, n))
                for n in range(1, LAUNCHES + 1)}
    if args.dry_run:
        print(json.dumps({'workload': plan, 'commands': commands}, indent=2))
        return
    schema = capture.load(ANALYZERS[0]).SCHEMA
    if not capture.contains(capture.LIBXUL, b'IONREC {"schema":%d,"event":"template"' % schema):
        sys.exit(f'Rebuild the release browser from {BRANCH} '
                 f'(schema {schema} Ion recurrence logging).')
    if not capture.contains(capture.LIBXUL, b'last_ic_stub_us'):
        sys.exit(f'libxul.so lacks last IC stub fields; rebuild from {BRANCH}.')
    if not ANALYZERS[-1].exists():
        sys.exit(f'{ANALYZERS[-1]} is missing; check out {BRANCH}.')
    replay, warmup = (capture.load(path) for path in ANALYZERS)
    directory.mkdir(parents=True)
    metadata = {
        'variant': args.variant, 'directory': str(directory),
        'workload': plan, 'commands': commands, 'profiler': PROFILER, 'prefs': prefs(args.variant),
        **capture.provenance(directory, capture.LIBXUL, [*ANALYZERS, GATHER], __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(plan, drop=(*PROFILER, 'ION_WARMUP_PROFILE'))
    coverage = {}
    for launch, invocation in commands.items():
        capture_dir = launch_directory(directory, launch)
        error = capture.run_browser(invocation, capture_dir, env, plan, prefs(args.variant))
        if error:
            sys.exit(f'launch {launch}: {error}')
        records, _ = replay.read_traces(sorted(capture_dir.glob('trace*.moz_log')))
        guest = [r for r in records if replay.guest(r)]
        if not replay.installed(guest):
            sys.exit(f'launch {launch}: no guest instance installed a valid template')
        try:
            coverage[launch] = check_coverage(warmup, guest, capture_dir / 'profile.json')
        except (OSError, KeyError, ValueError) as error:
            sys.exit(f'launch {launch}: {error}')
    if capture.digest(capture.LIBXUL) != metadata['binary_sha256']:
        sys.exit('Browser changed during capture; discard this observation.')
    result = {**metadata, 'profile_coverage': coverage, 'completed_ns': time.time_ns()}
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
