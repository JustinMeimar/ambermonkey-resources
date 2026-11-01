#!/usr/bin/env python3
"""Attribute sampled lower-tier execution to Ion compilations and template sets."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import capture

replay = capture.load(capture.ROOT / 'js/src/jit/ion_recurrence.py')
warmup = capture.load(capture.ROOT / 'js/src/jit/ion_recurrence_warmup.py')

SPEEDUPS = (3, 10)
CLASSES = ('exact', 'served', 'function', 'new')


def guest(directory, phase):
    records, _ = replay.read_traces(sorted((directory / phase).glob('trace*.moz_log')))
    records = [r for r in records if not r['system'] and not r['self_hosted']]
    return [r for r in records if r['key_valid']], sum(not r['key_valid'] for r in records)


def predictions(training):
    counts = Counter(replay.template(r) for r in training if r['outcome'] == 'installed')
    ranked = defaultdict(list)
    for (function, context, feedback), _ in counts.most_common():
        ranked[function].append({'function': function, 'context': context,
                                 'feedback': feedback})
    return ranked


def total(parts):
    result = defaultdict(float)
    for part in parts:
        for key, value in part.items():
            result[key] += value
    return dict(result)


def lower(function):
    return total(function['lower'][tier] for tier in warmup.LOWER_TIERS)


def breakdown(chosen):
    return {
        'functions': len(chosen),
        'lower': total(lower(f) for f in chosen),
        'tiers': {tier: total(f['lower'][tier] for f in chosen)
                  for tier in warmup.LOWER_TIERS},
        'phases': {phase: total(f['phases'][phase] for f in chosen)
                   for phase in warmup.PHASES},
    }


# Ion speeds up only the JS itself; native callees run the same either way.
def by_class(functions, pool):
    result = {cls: breakdown([f for f in functions if f['classes'][pool] == cls])
              for cls in CLASSES}
    hit = sum(result[cls]['lower'].get('js_code_ms', 0) for cls in ('exact', 'served'))
    result['scaled_hit_js_code_ms'] = {f'speedup_{s}': hit * (1 - 1 / s)
                                       for s in SPEEDUPS}
    return result


# Feedback-phase time is removable only if the template is chosen at first sight,
# before any feedback: from the training session's k most frequent templates.
def predicted(functions, ranked):
    result = {}
    for k in (1, 2):
        chosen = [f for f in functions
                  if any(replay.serves(t, {**f, 'feedback': frozenset(f['feedback'])})
                         for t in ranked[f['function']][:k])]
        result[f'top{k}'] = breakdown(chosen)
    return result


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    if report['schema'] != 9:
        raise ValueError('Expected a schema 9 capture')
    directory = Path(report['directory'])
    evaluation, invalid = guest(directory, 'evaluation')
    training, _ = guest(directory, 'training')
    pools = {
        'runtime': replay.classify(evaluation, scope='runtime'),
        'session': replay.classify(evaluation, scope='shared'),
        'training': replay.classify(evaluation, training=training, scope='shared'),
    }
    default = max(r['ion_threshold'] for r in evaluation)
    hinted = sum(r['ion_threshold'] != default for r in evaluation)
    threads = warmup.read_profile(directory / 'evaluation/profile.json')
    result = warmup.warmup(evaluation, threads, pools)
    functions = result['functions']
    tiers = defaultdict(list)
    for thread in result['threads'].values():
        for tier, totals in thread['tiers'].items():
            tiers[tier].append(totals)
    metrics = {
        'functions': len(functions),
        'invalid_key_requests': invalid,
        'ion_threshold': default,
        'hinted_threshold_requests': hinted,
        'predicted': predicted(functions, predictions(training)),
        'excluded_requests': result['excluded'],
        'max_process_start_skew_us': result['max_process_start_skew_us'],
        'thread_tiers': {tier: total(parts) for tier, parts in tiers.items()},
        'no_realm_js_ms': sum(t['no_realm_js_ms'] for t in result['threads'].values()),
        'attributed_lower': total(lower(f) for f in functions),
        'inlined_in_ion': total(f['inlined_in_ion'] for f in functions),
        'after_install_lower': total(f['after_install']['lower'] for f in functions),
        'pools': {pool: by_class(functions, pool) for pool in pools},
        'function_rows': functions,
    }
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
