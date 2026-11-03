#!/usr/bin/env python3
"""Attribute sampled lower-tier execution to what each instance of the inference
run installed, by how the templates recorded for it relate to what it installed,
over the whole run and, for benchmarks, within their measured windows."""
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
# Speedometer scores the sum of each test step's sync and async measures.
MEASURED = ('-sync', '-async')


def traces(directory, n):
    records, _ = recurrence.read_traces(
        sorted(record.launch_directory(directory, n).glob('trace*.moz_log')))
    return records


def guest(records):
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


# Keyed by function so that iterations aggregate the same function. A function
# key is source identity, so one key can carry several labels; none is kept.
def by_function(instances, pool):
    groups = defaultdict(list)
    for i in instances:
        groups[i['function']].append(i)
    return {function: {'served': sum(i['classes'][pool] == 'served' for i in chosen),
                       **breakdown(chosen)}
            for function, chosen in groups.items()}


def windows(threads):
    result = {}
    for key, thread in threads.items():
        spans = sorted((start, end) for name, start, end in thread['measures']
                       if name.endswith(MEASURED) and end > start)
        if spans:
            result[key] = spans
    return result


def union_ms(spans):
    covered, reach = 0.0, float('-inf')
    for start, end in spans:
        start = max(start, reach)
        if end > start:
            covered += end - start
            reach = end
    return covered


def metrics(result, pools, default):
    instances = result['functions']
    tiers = defaultdict(list)
    for thread in result['threads'].values():
        for tier, totals in thread['tiers'].items():
            tiers[tier].append(totals)
    pool = next(iter(EXPERIMENTS))
    return {
        'instances': len(instances),
        'excluded_instances': result['excluded'],
        'thread_tiers': {tier: total(parts) for tier, parts in tiers.items()},
        'no_realm_js_ms': sum(t['no_realm_js_ms'] for t in result['threads'].values()),
        'attributed_lower': total(lower(i) for i in instances),
        'inlined_in_ion': total(i['inlined_in_ion'] for i in instances),
        'after_install_lower': total(i['after_install']['lower'] for i in instances),
        'pools': {name: by_class(instances, name) for name in pools},
        # Hints lower an instance's Ion threshold below the default.
        'by_threshold': {
            'hinted': {name: by_class([i for i in instances if i['ion_threshold'] != default],
                                      name) for name in pools},
            'default': {name: by_class([i for i in instances if i['ion_threshold'] == default],
                                       name) for name in pools}},
        'by_function': by_function(instances, pool),
    }


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    raw = {n: traces(directory, n) for n in range(1, record.LAUNCHES + 1)}
    runs = {n: guest(records) for n, records in raw.items()}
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
    measured = windows(threads)
    in_window = warmup.within(measured)
    # Every request on a thread describes its snapshot there, guest or not.
    describing = warmup.within(warmup.description_intervals(raw[inferred]))
    measured_description = sum(
        thread['interval_ms'] for key, thread in threads.items()
        for s in thread['samples'] if describing(key, s) and in_window(key, s))
    described = warmup.drop(threads, describing)
    whole = warmup.warmup(inference, threads, pools)
    result = {
        'invalid_template_requests': invalid,
        'ion_threshold': default,
        'hinted_threshold_requests': hinted,
        'max_process_start_skew_us': whole['max_process_start_skew_us'],
        'description_dropped_ms': described,
        'run': metrics(whole, pools, default),
    }
    if measured:
        result['measured_windows'] = sum(len(spans) for spans in measured.values())
        result['measured_ms'] = sum(union_ms(spans) for spans in measured.values())
        result['measured_description_ms'] = measured_description
        result['measured'] = metrics(
            warmup.warmup(inference, threads, pools, keep=in_window),
            pools, default)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
