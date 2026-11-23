# IC region versioning on Octane

Whether running a region of Baseline IC ops as one spliced version beats
running its stubs one by one, and how many versions per region pay off, in
the Octane benchmarks that regions barely move (Typescript, CodeLoad,
RayTrace, EarleyBoyer, Splay, DeltaBlue) on the release shell (`super-stubs`), with Ion off so that Baseline
code carries the whole run. `0-9-ic-regions-speedometer3` runs the same
variants on Speedometer 3 in the browser, and has the related work in
`RELATED.md`.

## Variants

All variants pass `--no-ion` and run each benchmark's `run-NAME.js` in its own
shell process, one Octane run per observation. Region settings other than the
version cap keep their defaults (3 IC ops per region, regions may end with
their block's branch).

- `baseline`: Baseline Interpreter and Baseline Compiler, per-op ICs.
- `regions-v0`: as `baseline`, with `--baseline-ic-regions` and
  `--baseline-ic-region-max-versions=0`. Each site gives up at its first
  fallback call, so regions cost only their analysis, their sites' Baseline
  code and that call.
- `regions-v1`, `regions-v2`, `regions-v4`: as `baseline`, with
  `--baseline-ic-regions` and at most 1, 2 or 4 versions per region
  (`--baseline-ic-region-max-versions`).
- `regions-mono-v1`, `regions-mono-v2`, `regions-mono-v4`: as `regions-v1`,
  `regions-v2` and `regions-v4`, with
  `--baseline-ic-region-require-monomorphic`. Baseline compiles a region's
  site only if every IC op of the region has exactly one stub and no failed
  attaches, which the Baseline Interpreter's runs have decided by then.
- `regions-counted`: as `regions-v4`, with every region version counting its
  entries, exits and side exits. Its score is not comparable to the others.

## Counts

With `JS_IC_REGION_STATS=DIR`, each process writes `regions-PID.events`, one
JSON line per region fallback call and per JitScript with region sites, and
`regions-PID.counters`, the counters of each attached version or give-up stub,
indexed by the event's `counters` field. When Baseline compiles a script,
it writes one `compile` line per region with the `[stubs, mode, failures,
entered]` of each of the region's IC ops and whether the region got a site.
`regions_by_signal` sorts regions by that state into `mono` (every op one
stub, no failures), `poly` (every op a stub, some op more or a failure),
`nostub` (some op without a stub) and `mega` (some op megamorphic or
generic), and reports `signal` per benchmark for the counted run. A fallback call that returns without
a version runs the region per op once; a give-up stub runs it per op on every
entry. A version's entries less its exits and side exits are misses, which go
on to the next version. `common/ic_regions.py` reads both files. Each
benchmark writes to its own directory.

## Running

```sh
just build build-shell-release
fossil bury 0-9-ic-regions-octane --project ambermonkey-oopsla --variant baseline,regions-v0,regions-v1,regions-v2,regions-v4
fossil bury 0-9-ic-regions-octane --project ambermonkey-oopsla --variant regions-counted --iterations 1
```

`analyze.py` reports the score (the geometric mean of the benchmark
scores) and each benchmark's score, and for `regions-counted`, the region
counts of each benchmark under `regions`.

## Caveats

Each variant's observations run back to back, so drift between variants is
not averaged out the way interleaving benchmarks across variants would.
Sites are keyed by ICScript address and head pc within a process, so a site
whose stubs are discarded, or an address reused by a later ICScript, counts
its versions together.
