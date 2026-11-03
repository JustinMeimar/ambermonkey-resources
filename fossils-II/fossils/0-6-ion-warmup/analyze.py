#!/usr/bin/env python3
"""Attribute sampled lower-tier execution to what each instance of the inference
run installed, by how the templates recorded for it relate to what it installed."""
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record

recurrence = record.capture.load(record.ANALYZERS[0])
warmup = record.capture.load(record.ANALYZERS[-1])

# Recording runs and the inference run, by launch number.
EXPERIMENTS = {'record 1, infer 2': ([1], 2)}
ONLINE = ('runtime', 'process', 'run')
SPEEDUPS = (3, 10)


def guest(directory, n):
    records, _ = recurrence.read_traces(
        sorted(record.launch_directory(directory, n).glob('trace*.moz_log')))
    records = [r for r in records if recurrence.guest(r)]
    return [r for r in records if r['key_valid']], sum(not r['key_valid'] for r in records)


def total(parts):
    result = defaultdict(float)
    for part in parts:
        for key, value in part.items():
            result[key] += value
    return dict(result)


def lower(instance):
    return total(instance['lower'][tier] for tier in warmup.LOWER_TIERS)


def breakdown(chosen):
    return {
        'instances': len(chosen),
        'lower': total(lower(i) for i in chosen),
        'tiers': {tier: total(i['lower'][tier] for i in chosen)
                  for tier in warmup.LOWER_TIERS},
        'phases': {phase: total(i['phases'][phase] for i in chosen)
                   for phase in warmup.PHASES},
    }


# Ion speeds up only the JS itself; native callees run the same either way.
def by_class(instances, pool):
    result = {c: breakdown([i for i in instances if i['classes'][pool] == c])
              for c in recurrence.CLASSES}
    served = result['served']['lower'].get('js_code_ms', 0)
    result['scaled_served_js_code_ms'] = {f'speedup_{s}': served * (1 - 1 / s)
                                          for s in SPEEDUPS}
    return result


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    runs = {n: guest(directory, n) for n in range(1, record.LAUNCHES + 1)}
    _, inferred = EXPERIMENTS['record 1, infer 2']
    inference, invalid = runs[inferred]
    installs = recurrence.installed(inference)
    pools = {name: recurrence.classify(
                 installs, recurrence.installed([r for n in recorded for r in runs[n][0]]))
             for name, (recorded, _) in EXPERIMENTS.items()}
    for scope in ONLINE:
        pools[f'online ({scope})'] = recurrence.classify(installs, scope=scope)
    default = max(r['ion_threshold'] for r in inference)
    hinted = sum(r['ion_threshold'] != default for r in inference)
    threads = warmup.read_profile(record.launch_directory(directory, inferred) / 'profile.json')
    result = warmup.warmup(inference, threads, pools)
    instances = result['functions']
    tiers = defaultdict(list)
    for thread in result['threads'].values():
        for tier, totals in thread['tiers'].items():
            tiers[tier].append(totals)
    metrics = {
        'instances': len(instances),
        'invalid_template_requests': invalid,
        'ion_threshold': default,
        'hinted_threshold_requests': hinted,
        'excluded_instances': result['excluded'],
        'max_process_start_skew_us': result['max_process_start_skew_us'],
        'thread_tiers': {tier: total(parts) for tier, parts in tiers.items()},
        'no_realm_js_ms': sum(t['no_realm_js_ms'] for t in result['threads'].values()),
        'attributed_lower': total(lower(i) for i in instances),
        'inlined_in_ion': total(i['inlined_in_ion'] for i in instances),
        'after_install_lower': total(i['after_install']['lower'] for i in instances),
        'pools': {pool: by_class(instances, pool) for pool in pools},
        # Hints lower an instance's Ion threshold below the default.
        'by_threshold': {
            'hinted': {pool: by_class([i for i in instances if i['ion_threshold'] != default],
                                      pool) for pool in pools},
            'default': {pool: by_class([i for i in instances if i['ion_threshold'] == default],
                                       pool) for pool in pools}},
        'instance_rows': instances,
    }
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
