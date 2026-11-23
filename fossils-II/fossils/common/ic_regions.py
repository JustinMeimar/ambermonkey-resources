"""Variants and counts shared by the IC region versioning fossils."""
from collections import Counter
import json
from pathlib import Path
import struct

# Version caps of the timed region variants. A cap of 0 gives up at each
# site's first fallback call, so the site costs only its analysis, its
# Baseline code and that call. The counted variant uses the
# default cap, 4.
VERSION_CAPS = {'regions-v0': 0, 'regions-v1': 1, 'regions-v2': 2, 'regions-v4': 4,
                'regions-mono-v1': 1, 'regions-mono-v2': 2, 'regions-mono-v4': 4}
# Variants that compile a region site only if every IC op of the region has
# exactly one stub and no failed attaches when Baseline compiles the script.
MONOMORPHIC = {'regions-mono-v1', 'regions-mono-v2', 'regions-mono-v4'}
VARIANTS = ['baseline', *VERSION_CAPS, 'regions-counted']

MAX_EXITS = 20
COUNTERS = struct.Struct('<64I')


def read_counters(path, index):
    with open(path, 'rb') as f:
        f.seek(index * COUNTERS.size)
        values = COUNTERS.unpack(f.read(COUNTERS.size))
    return values[0], values[1:1 + MAX_EXITS], values[1 + MAX_EXITS:1 + 2 * MAX_EXITS]


def regions(stats):
    """Counts of the region sites, versions and exits that the processes of
    one launch wrote to the directory stats."""
    m = Counter()
    results = Counter()
    versions_per_site = Counter()
    exits_by_index = Counter()
    side_exits_by_index = Counter()
    for events in sorted(Path(stats).glob('regions-*.events')):
        m['processes'] += 1
        counters_path = events.with_suffix('.counters')
        sites = {}
        codes = set()
        for line in events.open(errors='replace'):
            event = json.loads(line)
            if event['ev'] == 'sites':
                m['region_sites'] += event['sites']
                m['scripts_with_regions'] += event['sites'] > 0
                continue
            if event['ev'] == 'baseline':
                continue
            site = sites.setdefault((event['icscript'], event['head']), Counter())
            results[event['result']] += 1
            m['fallback_ns'] += int(event['ns'])
            if event['counters'] < 0:
                if event['result'] in ('attached', 'giveup'):
                    m['uncounted_stubs'] += 1
                continue
            entries, exits, sides = read_counters(counters_path, event['counters'])
            if event['result'] == 'giveup':
                site['giveup'] = 1
                m['giveup_entries'] += entries
                continue
            site['versions'] += 1
            m['version_stubs_spliced'] += event['stubs']
            m['version_guards_hoisted'] += event.get('hoisted', 0)
            m['version_guards_deduped'] += event.get('deduped', 0)
            m['versions_committed'] += event.get('committed', 0)
            if 'code' in event and event['code'] not in codes:
                codes.add(event['code'])
                m['version_code_distinct'] += 1
                m['version_code_bytes'] += event['bytes']
            m['versions_ending_early'] += event['exit'] != event['exits'] - 1
            m['version_entries'] += entries
            m['version_exits'] += sum(exits)
            m['version_side_exits'] += sum(sides)
            m['version_misses'] += entries - sum(exits) - sum(sides)
            m['version_end_exits'] += exits[event['exits'] - 1]
            for i in range(MAX_EXITS):
                exits_by_index[str(i)] += exits[i]
                side_exits_by_index[str(i)] += sides[i]
        for site in sites.values():
            m['sites_entered'] += 1
            m['sites_given_up'] += site['giveup']
            versions_per_site[str(site['versions'])] += 1
    m['fallback_entries'] = sum(results.values())
    return {
        **m,
        'fallback_results': dict(results),
        'versions_per_site': dict(versions_per_site),
        'exits_by_index': {k: v for k, v in exits_by_index.items() if v},
        'side_exits_by_index': {k: v for k, v in side_exits_by_index.items() if v},
    }


SIGNAL_CLASSES = ['mono', 'poly', 'nostub', 'mega']


def signal_class(ops):
    """The class of a region from the [stubs, mode, failures, entered] of each
    of its IC ops when Baseline compiled its script."""
    if any(op[1] != 0 for op in ops):
        return 'mega'
    if any(op[0] == 0 for op in ops):
        return 'nostub'
    if all(op[0] == 1 and not op[2] for op in ops):
        return 'mono'
    return 'poly'


def regions_by_signal(stats):
    """Region counts of one launch per class of the IC state of the region's
    ops when Baseline compiled its script."""
    m = {c: Counter() for c in SIGNAL_CLASSES}
    for events in sorted(Path(stats).glob('regions-*.events')):
        counters_path = events.with_suffix('.counters')
        classes = {}
        entered = set()
        codes = set()
        for line in events.open(errors='replace'):
            event = json.loads(line)
            if event['ev'] == 'compile':
                key = (event['icscript'], event['head'])
                if key not in classes:
                    classes[key] = signal_class(event['ops'])
                    m[classes[key]]['regions'] += 1
                    m[classes[key]]['sites'] += event['site']
                continue
            if event['ev'] != 'fallback':
                continue
            key = (event['icscript'], event['head'])
            if key not in classes:
                continue
            c = m[classes[key]]
            if key not in entered:
                entered.add(key)
                c['sites_entered'] += 1
            if event['counters'] < 0:
                continue
            entries, exits, sides = read_counters(counters_path, event['counters'])
            if event['result'] == 'giveup':
                c['giveups'] += 1
                c['giveup_entries'] += entries
                continue
            c['versions'] += 1
            if 'code' in event and event['code'] not in codes:
                codes.add(event['code'])
                c['version_code_bytes'] += event['bytes']
            c['version_entries'] += entries
            c['version_end_exits'] += exits[event['exits'] - 1]
            c['version_side_exits'] += sum(sides)
            c['version_misses'] += entries - sum(exits) - sum(sides)
    return m
