#!/usr/bin/env python3
"""Capture independent launches with IONCTX contexts and IONREC compilations."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture
import navbench_routes

BRANCH = 'justin/ion-recurrence/0-7-predictive-signal'
ANALYZERS = [capture.ROOT / 'js/src/jit' / name
             for name in ('ion_recurrence.py', 'ion_context.py')]
# The default predictors the context analyzer scores.
PREDICTORS = capture.ROOT / 'js/src/jit/ion_context_predictors.py'
WORKLOAD = Path(__file__).resolve().parent / 'workloads/context.js'
LOG = 'ionRecurrence:3,ionContext:3'
LAUNCHES = 2
# Routes already revisit pages, so one pass per launch.
PASSES = 1
REALMS = 200
SHELL_FLAGS = ['--ion-offthread-compile=off', '--baseline-warmup-threshold=10',
               '--ion-warmup-threshold=100']
SHELL_VARIANTS = ('call-context', 'identity')
BROWSER_VARIANTS = ('speedometer3', 'jetstream3', *navbench_routes.routes())
# Headed sessions browsed by hand, until the browser is closed or for a fixed
# number of seconds.
BROWSE = {'browse': None, 'browse-1m': 60}


def markers():
    """The schemas the analyzers read, and the format strings a binary that
    writes them contains."""
    recurrence, context = (capture.load(path).SCHEMA for path in ANALYZERS)
    return recurrence, context, (
        f'IONREC {{"schema":{recurrence},"event":"template"'.encode(),
        f'{{"schema":{context},"event":"'.encode())


def launches(variant):
    return 1 if variant in BROWSE else LAUNCHES


def launch_directory(directory, launch):
    return directory / f'launch-{launch}'


def profile_directory(capture_dir):
    return capture_dir.with_name(f'{capture_dir.name}-profile')


def command(variant, plan, capture_dir, launch):
    if variant in SHELL_VARIANTS:
        return [str(capture.SHELL), *SHELL_FLAGS, str(WORKLOAD), str(launch),
                str(REALMS), variant]
    if variant in BROWSE:
        return [str(capture.BROWSER), '-no-remote', '-profile', str(profile_directory(capture_dir))]
    return capture.browser_command(variant, plan, capture_dir, LOG)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=(*SHELL_VARIANTS, *BROWSER_VARIANTS, *BROWSE))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    shell = args.variant in SHELL_VARIANTS
    plan = None if shell else capture.plan_for(args.variant, PASSES)
    directory = capture.ROOT / 'artifacts/ion-context' / f'{time.time_ns()}-{args.variant}'
    commands = {n: command(args.variant, plan, launch_directory(directory, n), n)
                for n in range(1, launches(args.variant) + 1)}
    if args.dry_run:
        print(json.dumps({'workload': plan, 'commands': commands}, indent=2))
        return
    for path in (*ANALYZERS, PREDICTORS):
        if not path.exists():
            sys.exit(f'{path} is missing; check out {BRANCH}.')
    binary = capture.SHELL if shell else capture.LIBXUL
    recurrence, context, needles = markers()
    if not capture.contains(binary, *needles):
        kind = 'shell' if shell else 'browser'
        sys.exit(f'Rebuild the release {kind} from {BRANCH} '
                 f'(IONREC schema {recurrence} and IONCTX schema {context}).')
    directory.mkdir(parents=True)
    files = [*ANALYZERS, PREDICTORS, WORKLOAD] if shell else [*ANALYZERS, PREDICTORS]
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
        if args.variant in BROWSE:
            profile_directory(capture_dir).mkdir(parents=True)
            capture.write_prefs(profile_directory(capture_dir), capture.TRACE_PREFS)
            env = {**env, 'MOZ_LOG': f'{LOG},sync',
                   'MOZ_LOG_FILE': str(capture_dir / 'trace%PID')}
        error = (capture.run_shell(invocation, capture_dir, env, LOG) if shell
                 else capture.run_browser(invocation, capture_dir, env, plan,
                                          duration=BROWSE.get(args.variant)))
        if error:
            sys.exit(f'launch {launch}: {error}')
    if capture.digest(binary) != metadata['binary_sha256']:
        sys.exit('Binary changed during capture; discard this observation.')
    result = {**metadata, 'completed_ns': time.time_ns()}
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
