#!/usr/bin/env python3
"""Capture independent browser launches for the backend work of what instances
installed."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture
import navbench_routes

BRANCH = 'justin/ion-recurrence/0-5-backend-savings'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_recurrence_replay.py')]
LOG = 'ionRecurrence:3'
LAUNCHES = 2


def launch_directory(directory, launch):
    return directory / f'launch-{launch}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=('speedometer3', 'jetstream3',
                                            *navbench_routes.routes()))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    directory = capture.ROOT / 'artifacts/ion-templates' / f'{time.time_ns()}-{args.variant}'
    plan = capture.plan_for(args.variant)
    commands = {n: capture.browser_command(args.variant, plan, launch_directory(directory, n), LOG)
                for n in range(1, LAUNCHES + 1)}
    if args.dry_run:
        print(json.dumps({'workload': plan, 'commands': commands}, indent=2))
        return
    schema = capture.load(ANALYZERS[0]).SCHEMA
    if not capture.contains(capture.LIBXUL, b'IONREC {"schema":%d,"event":"template"' % schema):
        sys.exit(f'Rebuild the release browser from {BRANCH} '
                 f'(schema {schema} Ion recurrence logging).')
    if not ANALYZERS[-1].exists():
        sys.exit(f'{ANALYZERS[-1]} is missing; check out {BRANCH}.')
    recurrence = capture.load(ANALYZERS[0])
    directory.mkdir(parents=True)
    metadata = {
        'variant': args.variant, 'directory': str(directory),
        'workload': plan, 'commands': commands,
        **capture.provenance(directory, capture.LIBXUL, ANALYZERS, __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(plan)
    for launch, invocation in commands.items():
        capture_dir = launch_directory(directory, launch)
        error = capture.run_browser(invocation, capture_dir, env, plan)
        if error:
            sys.exit(f'launch {launch}: {error}')
        records, _ = recurrence.read_traces(sorted(capture_dir.glob('trace*.moz_log')))
        if not recurrence.installed([r for r in records if recurrence.guest(r)]):
            sys.exit(f'launch {launch}: no guest instance installed a valid template')
    if capture.digest(capture.LIBXUL) != metadata['binary_sha256']:
        sys.exit('Browser changed during capture; discard this observation.')
    result = {**metadata, 'completed_ns': time.time_ns()}
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
