#!/usr/bin/env python3
"""Capture training and evaluation browser runs for Ion candidate-cache replay."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture
import navbench_routes

BRANCH = 'justin/ion-recurrence/backend-savings'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_recurrence_replay.py')]
LOG = 'ionRecurrence:3'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=('speedometer3', 'jetstream3',
                                            *navbench_routes.routes()))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = capture.ROOT / 'artifacts/ion-templates' / f'{time.time_ns()}-{args.variant}'
    plan = capture.plan_for(args.variant)
    commands = {phase: capture.browser_command(args.variant, plan, directory / phase, LOG)
                for phase in ('training', 'evaluation')}
    if args.dry_run:
        print(json.dumps({'workload': plan, 'commands': commands}, indent=2))
        return
    schema = capture.load(ANALYZERS[0]).SCHEMA
    if not capture.contains(capture.LIBXUL, b'IONREC {"schema":%d,"event":"template"' % schema):
        sys.exit(f'Rebuild the release browser from {BRANCH} '
                 f'(schema {schema} Ion recurrence logging).')
    if not ANALYZERS[-1].exists():
        sys.exit(f'{ANALYZERS[-1]} is missing; check out {BRANCH}.')
    replay = capture.load(ANALYZERS[-1])
    directory.mkdir(parents=True)
    metadata = {
        'variant': args.variant, 'directory': str(directory),
        'workload': plan, 'commands': commands,
        **capture.provenance(directory, capture.LIBXUL, ANALYZERS, __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(plan)
    phases = {}
    for phase, invocation in commands.items():
        error = capture.run_browser(invocation, directory / phase, env, plan)
        if error:
            sys.exit(f'{phase}: {error}')
        records, unfinished = replay.read_traces(
            sorted((directory / phase).glob('trace*.moz_log')))
        guest = [r for r in records if not r['self_hosted'] and not r['system']]
        if not any(r['key_valid'] and r['outcome'] == 'installed' for r in guest):
            sys.exit(f'{phase}: no installed guest compilations with valid keys')
        phases[phase] = (guest, unfinished, len(records) - len(guest))
    if capture.digest(capture.LIBXUL) != metadata['binary_sha256']:
        sys.exit('Browser changed during capture; discard this pair.')
    training, training_unfinished, training_excluded = phases['training']
    evaluation, unfinished, excluded = phases['evaluation']
    reports = {scope: replay.analyze(evaluation, scope=scope)
               for scope in ('runtime', 'process', 'shared')}
    reports['prepopulated'] = replay.analyze(evaluation, training=training, scope='shared')
    result = {
        **metadata, 'reports': reports,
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
