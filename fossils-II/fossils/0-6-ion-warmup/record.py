#!/usr/bin/env python3
"""Capture profiled training and evaluation browser runs for Ion warmup replay."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture
import navbench_routes

BRANCH = 'justin/ion-recurrence/warmup-savings'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_recurrence_warmup.py')]
LOG = 'ionRecurrence:3'
# Template contexts include profiler instrumentation, so both phases are profiled alike.
PROFILER = {
    'MOZ_PROFILER_STARTUP': '1',
    'MOZ_PROFILER_STARTUP_FEATURES': 'js,cpu',
    'MOZ_PROFILER_STARTUP_FILTERS': 'GeckoMain,DOM Worker',
    'MOZ_PROFILER_STARTUP_INTERVAL': '1',
    'MOZ_PROFILER_STARTUP_ENTRIES': '1GiB',
}
# Hints lower Ion thresholds within a runtime; the analysis derives their effect.
PREFS = {'javascript.options.jithints': 'false'}


def command(variant, plan, directory):
    extra = {**PROFILER, 'MOZ_PROFILER_SHUTDOWN': str(directory / 'profile.json'),
             'MOZ_HEADLESS': '1'}
    return capture.browser_command(variant, plan, directory, LOG, extra, PREFS)


def check_coverage(warmup, records, profile):
    if not profile.exists():
        raise ValueError(f'no shutdown profile at {profile}')
    valid = [r for r in records if r['key_valid']]
    result = warmup.warmup(valid, warmup.read_profile(profile), {})
    return {'profiled_threads': len(result['threads']),
            'attributed_functions': len(result['functions']),
            'excluded': result['excluded'],
            'max_process_start_skew_us': result['max_process_start_skew_us']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=('speedometer3', 'jetstream3',
                                            *navbench_routes.routes()))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = capture.ROOT / 'artifacts/ion-warmup' / f'{time.time_ns()}-{args.variant}'
    plan = capture.plan_for(args.variant)
    commands = {phase: command(args.variant, plan, directory / phase)
                for phase in ('training', 'evaluation')}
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
        'workload': plan, 'commands': commands, 'profiler': PROFILER, 'prefs': PREFS,
        **capture.provenance(directory, capture.LIBXUL, ANALYZERS, __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(plan, drop=(*PROFILER, 'MOZ_PROFILER_SHUTDOWN'))
    phases = {}
    for phase, invocation in commands.items():
        phase_dir = directory / phase
        error = capture.run_browser(invocation, phase_dir, env, plan, PREFS)
        if error:
            sys.exit(f'{phase}: {error}')
        records, unfinished = replay.read_traces(sorted(phase_dir.glob('trace*.moz_log')))
        guest = [r for r in records if not r['self_hosted'] and not r['system']]
        if not any(r['key_valid'] and r['outcome'] == 'installed' for r in guest):
            sys.exit(f'{phase}: no installed guest compilations with valid keys')
        try:
            coverage = check_coverage(warmup, guest, phase_dir / 'profile.json')
        except (OSError, KeyError, ValueError) as error:
            sys.exit(f'{phase}: {error}')
        phases[phase] = (guest, unfinished, len(records) - len(guest), coverage)
    if capture.digest(capture.LIBXUL) != metadata['binary_sha256']:
        sys.exit('Browser changed during capture; discard this pair.')
    training, training_unfinished, training_excluded, training_coverage = phases['training']
    evaluation, unfinished, excluded, coverage = phases['evaluation']
    result = {
        **metadata,
        'profile_coverage': coverage,
        'training_profile_coverage': training_coverage,
        'unfinished_requests': unfinished,
        'unfinished_training_requests': training_unfinished,
        'excluded_system_or_self_hosted': excluded,
        'training_excluded_system_or_self_hosted': training_excluded,
        'training_finished_guest_requests': len(training),
        'completed_ns': time.time_ns(),
    }
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
