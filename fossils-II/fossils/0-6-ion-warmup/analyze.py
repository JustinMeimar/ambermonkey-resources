#!/usr/bin/env python3
"""Lower-tier execution of what each instance of the inference run installed,
in warm-up counts, by how the templates recorded for it relate to what it
installed."""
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


def guest(directory, n):
    records, _ = recurrence.read_traces(
        sorted(record.launch_directory(directory, n).glob('trace*.moz_log')))
    records = [r for r in records if recurrence.guest(r)]
    return [r for r in records if r['key_valid']], sum(not r['key_valid'] for r in records)


def breakdown(chosen):
    return {
        'instances': len(chosen),
        'lower': sum(i['lower'] for i in chosen),
        'phases': {phase: sum(i['phases'][phase] for i in chosen)
                   for phase in warmup.PHASES},
    }


# A served instance dispatched at its first entry elides all of its lower-tier
# execution; one dispatched once its feedback settled elides the rest.
def by_class(instances, pool):
    result = {c: breakdown([i for i in instances if i['classes'][pool] == c])
              for c in recurrence.CLASSES}
    served = result['served']
    result['elided'] = {
        'at_first_entry': served['lower'],
        'after_feedback': served['phases']['settled'] + served['phases']['compiling'],
    }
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
    result = warmup.warmup(inference, pools)
    instances = result['functions']
    metrics = {
        'instances': len(instances),
        'invalid_template_requests': invalid,
        'ion_threshold': default,
        'hinted_threshold_requests': hinted,
        'excluded_instances': result['excluded'],
        'instances_with_requests_on_earlier_jit_scripts':
            sum(bool(i['requests_on_earlier_jit_scripts']) for i in instances),
        'lower': breakdown(instances),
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
