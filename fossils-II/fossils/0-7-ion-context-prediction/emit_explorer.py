#!/usr/bin/env python3
"""Write the predictor explorer: the page beside this script, and one data
file per analyzed variant that the page loads by name."""
import json
from pathlib import Path
import shutil
import sys

PAGE = Path(__file__).resolve().parent / 'explorer.html'


def unwrap(node):
    """Fossil folds every number into a mean and deviation over iterations;
    with one iteration, the mean is the number."""
    if isinstance(node, dict):
        if node.keys() == {'mean', 'stddev'}:
            mean = node['mean']
            return int(mean) if float(mean).is_integer() else mean
        return {k: unwrap(v) for k, v in node.items()}
    if isinstance(node, list):
        return [unwrap(v) for v in node]
    return node


def main():
    analyzed = json.load(sys.stdin)
    if not analyzed:
        sys.exit('No analyzed variants')
    output = Path(sys.argv[1])
    data = output / 'data'
    data.mkdir(parents=True, exist_ok=True)
    for variant, analysis in sorted(analyzed.items()):
        experiments = unwrap(analysis)
        # Per-function tables are most of the data, so they go in a file of
        # their own: published files are limited to 16 MB each.
        functions = {name: {kind: e.pop('functions') for kind, e in kinds.items()
                            if 'functions' in e}
                     for name, kinds in experiments.items()}
        payload = {'variant': variant, 'experiments': experiments, 'functions_file': True}
        (data / f'{variant}.json').write_text(json.dumps(payload, separators=(',', ':')))
        (data / f'{variant}.functions.json').write_text(json.dumps(functions, separators=(',', ':')))
    variants = sorted(p.stem for p in data.glob('*.json')
                      if p.stem != 'index' and not p.stem.endswith('.functions'))
    # Data files from analyses that predate the narrowing counts.
    stale = [v for v in variants
             if '"population"' not in (data / f'{v}.json').read_text()]
    (data / 'index.json').write_text(json.dumps({'variants': variants, 'stale': stale}))
    shutil.copy(PAGE, output / 'index.html')


if __name__ == '__main__':
    main()
