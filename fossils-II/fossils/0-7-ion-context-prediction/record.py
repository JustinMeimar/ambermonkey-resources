#!/usr/bin/env python3
"""Capture independent launches with ionContext sights and IONREC compilations,
then score context descriptors across launches."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture
import navbench_routes

BRANCH = 'justin/ion-recurrence/predictive-signal'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_context.py')]
WORKLOAD = Path(__file__).resolve().parent / 'workloads/context.js'
LOG = 'ionRecurrence:3,ionContext:3'
MARKERS = (b'IONREC {"schema":8,', (b'"event":"sight"', b'"event\\":\\"sight\\"'))
LAUNCHES = 3
REALMS = 200
SHELL_FLAGS = ['--ion-offthread-compile=off', '--baseline-warmup-threshold=10',
               '--ion-warmup-threshold=100']
SHELL_VARIANTS = ('call-context', 'identity')
BROWSER_VARIANTS = ('speedometer3', 'jetstream3', *navbench_routes.routes())
# Training launches -> evaluation launch, by launch number.
SPLITS = {'1->2': ([1], 2), '12->3': ([1, 2], 3)}


def launch_directory(directory, launch):
    return directory / f'launch-{launch}'


def command(variant, plan, capture_dir, launch):
    if variant in SHELL_VARIANTS:
        return [str(capture.SHELL), *SHELL_FLAGS, str(WORKLOAD), str(launch),
                str(REALMS), variant]
    return capture.browser_command(variant, plan, capture_dir, LOG)


def score(context, directory):
    runs = {n: context.Run(sorted(launch_directory(directory, n).glob('trace*.moz_log')))
            for n in range(1, LAUNCHES + 1)}
    return {name: context.tournament([runs[n] for n in train], runs[test])
            for name, (train, test) in SPLITS.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=(*SHELL_VARIANTS, *BROWSER_VARIANTS))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    shell = args.variant in SHELL_VARIANTS
    plan = None if shell else capture.plan_for(args.variant)
    directory = capture.ROOT / 'artifacts/ion-context' / f'{time.time_ns()}-{args.variant}'
    commands = {n: command(args.variant, plan, launch_directory(directory, n), n)
                for n in range(1, LAUNCHES + 1)}
    if args.dry_run:
        print(json.dumps({'workload': plan, 'commands': commands}, indent=2))
        return
    binary = capture.SHELL if shell else capture.LIBXUL
    if not capture.contains(binary, *MARKERS):
        kind = 'shell' if shell else 'browser'
        sys.exit(f'Rebuild the release {kind} from {BRANCH} (IONREC schema 8 and IONCTX sights).')
    for path in ANALYZERS:
        if not path.exists():
            sys.exit(f'{path} is missing; check out {BRANCH}.')
    context = capture.load(ANALYZERS[-1])
    directory.mkdir(parents=True)
    files = [*ANALYZERS, WORKLOAD] if shell else ANALYZERS
    metadata = {
        'variant': args.variant, 'directory': str(directory), 'workload': plan,
        'commands': commands, 'realms': REALMS if shell else None,
        **capture.provenance(directory, binary, files, __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(plan, browser=not shell)
    for launch, invocation in commands.items():
        capture_dir = launch_directory(directory, launch)
        error = (capture.run_shell(invocation, capture_dir, env, LOG) if shell
                 else capture.run_browser(invocation, capture_dir, env, plan))
        if error:
            sys.exit(f'launch {launch}: {error}')
    if capture.digest(binary) != metadata['binary_sha256']:
        sys.exit('Binary changed during capture; discard this observation.')
    result = {**metadata, 'splits': score(context, directory),
              'completed_ns': time.time_ns()}
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
