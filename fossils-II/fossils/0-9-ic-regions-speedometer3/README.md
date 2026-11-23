# IC region versioning on Speedometer 3

Whether running a region of Baseline IC ops as one spliced version beats
running its stubs one by one, and how many versions per region pay off, in
Speedometer 3 on the release browser (`super-stubs`), with Ion off so that
Baseline code carries the whole run. `0-9-ic-regions-octane` runs the same
variants on Octane in the shell. Related work is in `RELATED.md`.

## Variants

All variants set `javascript.options.ion` to false and run headless, one
launch per observation. Region settings other than the version cap keep
their defaults (3 IC ops per region, regions may end with their block's
branch).

- `baseline`: Baseline Interpreter and Baseline Compiler, per-op ICs.
- `regions-v1`, `regions-v2`, `regions-v4`: as `baseline`, with
  `JIT_OPTION_baselineICRegions=true` and at most 1, 2 or 4 versions per
  region (`JIT_OPTION_baselineICRegionMaxVersions`).
- `regions-counted`: as `regions-v4`, with every region version counting its
  entries, exits and side exits, and the content sandbox off so that content
  processes can write them. Its score is not comparable to the others.

## Counts

With `JS_IC_REGION_STATS=DIR`, each process writes `regions-PID.events`, one
JSON line per region fallback call and per JitScript with region sites, and
`regions-PID.counters`, the counters of each attached version or give-up stub,
indexed by the event's `counters` field. A fallback call that returns without
a version runs the region per op once; a give-up stub runs it per op on every
entry. A version's entries less its exits and side exits are misses, which go
on to the next version. `common/ic_regions.py` reads both files.

## Running

```sh
just build build-browser-release
for v in baseline regions-v1 regions-v2 regions-v4; do
  fossil bury 0-9-ic-regions-speedometer3 --project ambermonkey-oopsla --variant $v
done
fossil bury 0-9-ic-regions-speedometer3 --project ambermonkey-oopsla --variant regions-counted --iterations 1
```

`analyze.py` reports the score, the total and each workload's total, and for
`regions-counted`, the region counts under `regions`.

## Caveats

Sites are keyed by ICScript address and head pc within a process. A site
whose stubs are discarded, or an address reused by a later ICScript, counts
its versions together, so some sites report more versions than the cap.
