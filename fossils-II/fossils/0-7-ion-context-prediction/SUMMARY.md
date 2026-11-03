# 0-7 session summary, 2026-11-01

Question: does what is known when a function instance is first called (and
later, its IC state) predict which recorded Ion template it will install, and
how early does that signal arrive? Scored as true/false dispatches and
deferrals; costs are applied later.

Branch: `justin/ion-recurrence/0-7-predictive-signal` (head `a0ad2f9c`).

## Framing agreed today

- What matters is predictive signal and when it arrives. A perfect predictor
  that arrives late (at or after the engine's own Ion request) is useless.
- JIT hints already compile hinted scripts early (Ion request at a median
  warm-up of 43 in Speedometer, versus 1500 unhinted), but only for scripts
  seen earlier in the same process: the hints map is an in-process cache.
  Templates matter where hints don't reach (fresh processes) and where hinted
  early compiles are immature.
- Engine instrumentation logs every change generically; decision points and
  policies live only in the analysis (grid modules, fossil scripts).

## Instrumentation (IONCTX schema 7)

- `ic` events: one per IC change (`attach`, `fold`, `inline`, `transition`,
  first `failure`), describing that IC afterwards, stamped with `calls` and
  `warm_up_count`. Trial-inlined copies of a script's ICs carry `inlined`
  (depth and root script identity).
- JitScripts count calls entering Baseline code (`calls`); Baseline code logs
  the entry context at calls 1, 2, 4, 8, ..., which also dates call points.
- `profile` (`hook: request`) remains: the IC state Warp reads.
- Removed: the profile at trial inlining (warm-up 500, an arbitrary point)
  and the first-entry dedup set.
- During incremental GC, stubs are now described by code hash with a null
  fields hash instead of being dropped (`49ec731c`, not yet built or
  recorded; about 10% of Speedometer IC events were lost before it).

## Analysis (`js/src/jit/ion_context.py`, `ion_context_grid.py`)

- `arrivals`: per installed instance, the earliest decision point from which
  every reached point dispatches a template serving its truth, plus lead in
  warm-up counts over its own Ion request. Works online and across launches
  (record launches 1-2, infer 3).
- Decision points: `entry`, `calls:k` for k in `grid.calls` (default
  2..128), `request`. A call point's profile is rebuilt from the instance's
  `ic` events before its k-th call.
- New policies: `stable(n)` (dispatch only if the last n compiles agreed),
  `inlined(caller, fallback)` (re-rooted subtrees of templates that inlined
  the function).
- `grows`: whether ICs that may still change could become ICs admitting a
  template. Rules out a template only where it bails at an IC already
  entered, or transpiles a stub its IC already replaced. Used at call
  points; Warp's `admits` at the request (`matches`, `Situation.final`).

## Results

Recordings (schema 7, 3 launches each), traces under
`firefox/artifacts/ion-context/`: speedometer3 (2.5 GB/launch),
headline-hop (1.1 GB), compiler-coffee (220 MB, too small: 28 installs).
Old-schema traces were deleted (about 8 GB freed).

Across launches, at the first call (correct / wrong / never hot):

| | headline-hop | Speedometer 3 |
|---|---|---|
| installs | 1,137 (none hinted) | 9,173 (8,152 hinted) |
| perfect hindsight | 1,109 | 8,686 |
| reuse last template | 1,022 / 115 / 270 | 7,734 / 1,390 / 1,050 |
| + callers' tiers, callers, hinted or not | 1,022 / 115 / 270 | 8,474 / 650 / 1,050 |
| last two compiles agreed | 986 / 24 / 196 | 7,428 / 735 / 826 |

- Every history-based arrival happens at the first call; nothing new
  arrives at calls 2-128 or the request. Headline-hop lead is about 1,560
  warm-up counts.
- Hinted compiles are immature: median 3 bailout sites versus 1, 26% versus
  17% of op sites cold; for functions installed both ways, 623 of 859
  template pairs conflict. Recompile rates are similar (16% vs 14%), so the
  cost would be steady-state code quality, not measured here.
- On Speedometer's 1,021 unhinted installs, keying on whether the instance
  was hinted lifts correct dispatches from 371 to 971 (oracle 974).
- Early IC state differs from compile-time IC state (headline-hop: 1,317 of
  about 3,200 installs have a different stub at call 2), so Warp's matching
  vetoes many correct templates early. `grows` fixes that: it keeps the true
  template 99.9% of the time at every call point. Its power to rule out
  wrong templates: about 0 on headline-hop (the deciding ICs are still
  cold), about 10% at call 2 and 19% by call 128 on Speedometer (mostly
  immature hinted templates bailing where the IC is already entered).
- Reaching calls 2-128 barely predicts getting hot: never-hot dispatches
  only fall from 270 to 186 by call 128 on headline-hop.
- Call-count points miss loop compiles and fast hinted compiles that request
  Ion before their second call (205 of 3,432 in headline-hop).

## Next

1. Rescore headline-hop and Speedometer with `grows` in the policies (was
   about to run: `analyze_runs.py` with `grid6.py`, one variant at a
   time under `ulimit -v 16000000`; Speedometer peaks at about 9 GB).
2. Rebuild with the GC fix and re-record if the lost events matter.
3. Model "will this instance get hot" as its own predictor (the largest
   false-dispatch term).
4. Second instrumentation pair still pending: the caller's call-site IC at
   entry, and use of trial-inlined IC events (already logged, only counted).

Research scripts (copied from the session scratchpad) are in
`~/spidermonkey/scripts/0-7-research/`: `analyze_runs.py` (load three
launches, score online and across launches), `arrtab2.py` (tables),
`grid.py` and `grid6.py` (research grids), `power.py` (`grows` recall and
rejections), `evolve.py`, `hinted.py`, `recompile.py`. Run them one at a
time under `ulimit -v`.
