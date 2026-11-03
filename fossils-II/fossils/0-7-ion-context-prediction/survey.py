#!/usr/bin/env python3
"""Capture and analyze variants one at a time, so that each variant's results
are ready as soon as its own capture is: bury it, analyze the new record,
keep the analysis beside the record, print its counts at the first call,
and rewrite the explorer from the newest analysis of every variant."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import resource
import subprocess
import sys
import tomllib

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'common'))
import navbench_routes  # noqa: E402

ANALYSIS = 'analysis.json'
# Address space for one analysis; Speedometer peaks near 9 GB resident.
MEMORY_LIMIT = 22 << 30
OUTCOMES = ('true_dispatch', 'false_dispatch', 'false_deferral', 'true_deferral',
            'never_ion_compiled_dispatch', 'never_ion_compiled_deferral')


def records(variant):
    """The variant's record directories, oldest first."""
    out = []
    for manifest in sorted((HERE / 'records').glob('*/manifest.json')):
        if json.loads(manifest.read_text())['variant'] == variant:
            out.append(manifest.parent)
    return out


def bury(project, variant):
    return subprocess.run(['fossil', '--project', project, 'bury', HERE.name,
                           '--variant', variant], cwd=PROJECT).returncode == 0


def limit_memory():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))


def analyze(record, variant):
    """Runs the fossil's analysis on the record's one observation, as fossil
    analyze would, and keeps its output beside the record."""
    results = json.loads((record / 'results.json').read_text())
    observation = json.dumps(results['observations'][0])
    done = subprocess.run([str(HERE / 'analyze.py'), variant, str(record)], cwd=HERE,
                          input=observation, capture_output=True, text=True,
                          preexec_fn=limit_memory)
    if done.returncode:
        print(done.stderr, file=sys.stderr)
        return None
    (record / ANALYSIS).write_text(done.stdout)
    return json.loads(done.stdout)


def summarize(variant, analysis):
    """Per experiment, kind of script and policy, each outcome's range over
    descriptors at the first call, summed over every group of scripts."""
    print(f'\n{variant}')
    for name, experiment in ((f'{n}, {kind}', e) for n, kinds in analysis.items()
                             for kind, e in kinds.items()):
        cells = defaultdict(lambda: defaultdict(float))
        for row in experiment['decisions']:
            if row['point'] == 'first_call':
                for o in OUTCOMES:
                    cells[row['policy'], row['descriptor']][o] += row[o]
        policies = list(dict.fromkeys(p for p, _ in cells))
        print(f'  {name}')
        print(f"    {'policy':<18}" + ''.join(f'{o:>26}' for o in OUTCOMES))
        for policy in policies:
            values = [c for (p, _), c in cells.items() if p == policy]
            ranges = [f'{min(v[o] for v in values):g}-{max(v[o] for v in values):g}'
                      for o in OUTCOMES]
            print(f'    {policy:<18}' + ''.join(f'{r:>26}' for r in ranges))


def emit(artifact_dir):
    """Rewrites the explorer from the newest analyzed record of each variant."""
    analyzed = {}
    for manifest in sorted((HERE / 'records').glob('*/manifest.json')):
        if (manifest.parent / ANALYSIS).exists():
            variant = json.loads(manifest.read_text())['variant']
            analyzed[variant] = json.loads((manifest.parent / ANALYSIS).read_text())
    if analyzed:
        subprocess.run([str(HERE / 'emit_explorer.py'), str(artifact_dir)],
                       input=json.dumps(analyzed), text=True, check=True)
        print(f'\nexplorer: {artifact_dir} ({", ".join(sorted(analyzed))})')


def main():
    sys.stdout.reconfigure(line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variants', nargs='*', help='default: every nav-bench route')
    parser.add_argument('--no-bury', action='store_true',
                        help="analyze each variant's newest record instead of capturing")
    args = parser.parse_args()
    project = tomllib.loads((PROJECT / 'project.toml').read_text())
    artifact_dir = (PROJECT / project['artifact_dir'] / HERE.name / 'explorer').resolve()
    failed = []
    for variant in args.variants or navbench_routes.routes():
        before = set(records(variant))
        if not args.no_bury and not bury(project['name'], variant):
            failed.append(f'{variant}: capture failed')
            continue
        new = [r for r in records(variant) if args.no_bury or r not in before]
        if not new:
            failed.append(f'{variant}: no record')
            continue
        analysis = analyze(new[-1], variant)
        if analysis is None:
            failed.append(f'{variant}: analysis failed')
            continue
        summarize(variant, analysis)
        emit(artifact_dir)
    for failure in failed:
        print(failure, file=sys.stderr)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
