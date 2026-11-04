#!/usr/bin/env python3
"""Capture two independent launches of a workload with every Ion compilation's
template, profile, readable form and unlink."""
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
             for name in ('ion_recurrence.py', 'ion_templates.py')]
WORKLOAD = Path(__file__).resolve().parent / 'workloads/context.js'
LOG = 'ionRecurrence:3'
LAUNCHES = 2
# Every setting that changes what Ion compiles, pinned and recorded.
PASSES = 2
PREFS = {'javascript.options.jithints': 'true'}
REALMS = 200
SHELL_FLAGS = ['--ion-offthread-compile=off', '--baseline-warmup-threshold=10',
               '--ion-warmup-threshold=100']
# Shell controls: the same seed in both launches must give the same
# templates; callers that decide the argument types must give each kernel
# one template per caller.
SHELL_VARIANTS = {'determinism': ('call-context', lambda launch: 1),
                  'separation': ('call-context', lambda launch: launch)}
BROWSER_VARIANTS = ('speedometer3', *navbench_routes.routes())


def launch_directory(directory, launch):
    return directory / f'launch-{launch}'


def any_valid_template(capture_dir):
    """Whether a trace holds a valid template, read a line at a time, since
    traces with profiles and forms can be large."""
    for path in sorted(capture_dir.glob('trace*.moz_log')):
        with path.open(encoding='utf-8', errors='replace') as trace:
            if any('"event":"template"' in line and '"key_failure_mask":0,' in line
                   for line in trace):
                return True
    return False


def command(variant, plan, capture_dir, launch):
    if variant in SHELL_VARIANTS:
        mode, seed = SHELL_VARIANTS[variant]
        return [str(capture.SHELL), *SHELL_FLAGS, str(WORKLOAD),
                str(seed(launch)), str(REALMS), mode]
    return capture.browser_command(variant, plan, capture_dir, LOG, prefs=PREFS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=(*SHELL_VARIANTS, *BROWSER_VARIANTS))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    shell = args.variant in SHELL_VARIANTS
    plan = None if shell else capture.plan_for(args.variant, PASSES)
    directory = capture.ROOT / 'artifacts/ion-templates' / f'{time.time_ns()}-{args.variant}'
    commands = {n: command(args.variant, plan, launch_directory(directory, n), n)
                for n in range(1, LAUNCHES + 1)}
    settings = {'passes': PASSES if plan else None, 'prefs': None if shell else PREFS,
                'shell_flags': SHELL_FLAGS if shell else None,
                'realms': REALMS if shell else None,
                'headless': not shell and plan is None, 'log': LOG}
    if args.dry_run:
        print(json.dumps({'workload': plan, 'commands': commands,
                          'settings': settings}, indent=2))
        return
    for path in ANALYZERS:
        if not path.exists():
            sys.exit(f'{path} is missing; check out {BRANCH}.')
    schema = capture.load(ANALYZERS[0]).SCHEMA
    binary = capture.SHELL if shell else capture.LIBXUL
    if not capture.contains(binary, b'IONREC {"schema":%d,"event":"form"' % schema):
        kind = 'shell' if shell else 'browser'
        sys.exit(f'Rebuild the release {kind} from {BRANCH} '
                 f'(IONREC schema {schema} with forms).')
    directory.mkdir(parents=True)
    files = [*ANALYZERS, WORKLOAD] if shell else ANALYZERS
    metadata = {
        'variant': args.variant, 'directory': str(directory), 'workload': plan,
        'commands': commands, 'settings': settings,
        **capture.provenance(directory, binary, files, __file__),
        'started_ns': time.time_ns(),
    }
    (directory / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
    env = capture.environment(plan, browser=not shell)
    for launch, invocation in commands.items():
        capture_dir = launch_directory(directory, launch)
        error = (capture.run_shell(invocation, capture_dir, env, LOG) if shell
                 else capture.run_browser(invocation, capture_dir, env, plan, prefs=PREFS))
        if error:
            sys.exit(f'launch {launch}: {error}')
        if not any_valid_template(capture_dir):
            sys.exit(f'launch {launch}: no Ion compilation with a valid template')
    if capture.digest(binary) != metadata['binary_sha256']:
        sys.exit('Binary changed during capture; discard this observation.')
    result = {**metadata, 'completed_ns': time.time_ns()}
    (directory / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
