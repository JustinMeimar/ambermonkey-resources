# Ion template candidate experiment

The benchmark variants `speedometer3` and `jetstream3`, and the ten live NavBench
route variants, capture schema 9 Ion compilation lifecycles using the release
browser from `justin/ion-recurrence/backend-savings`. Earlier observations are
not readable by the current analyzer; tag `fossil/0-5-ion-templates` pins the
build that produced them. Each Fossil observation
runs the selected workload twice, sequentially, in independent browser launches:
training, then evaluation. There is no actual Ion cache enabled.

Run from the Firefox development environment (`direnv`), after building with
`just build build-browser-release`:

```sh
fossil bury 0-5-ion-templates --project ambermonkey-oopsla --variant speedometer3 --iterations 1
fossil bury 0-5-ion-templates --project ambermonkey-oopsla --variant jetstream3 --iterations 1
fossil analyze 0-5-ion-templates:speedometer3 --project ambermonkey-oopsla --last 1
fossil analyze 0-5-ion-templates:jetstream3 --project ambermonkey-oopsla --last 1
```

Omitting `--variant` runs all twelve. Each iteration creates its own training/evaluation
pair; donors never leak between observations or benchmarks. `FIREFOX_ROOT` can
select another checkout, provided its release browser and analyzer match.
To inspect the commands without running a benchmark:

```sh
python3 fossils/0-5-ion-templates/record.py speedometer3 --dry-run
python3 fossils/0-5-ion-templates/record.py jetstream3 --dry-run
python3 fossils/0-5-ion-templates/record.py workspace-shuffle --dry-run
```

## Workloads and records

The shared `common/browser_workloads.py` launcher supplies one browser cycle and
one page cycle per phase. Speedometer uses the harness defaults. JetStream uses
the existing JS-only configuration, `tag=js&iterationCount=3&worstCaseCount=1`;
it is not the full default JetStream suite. Both run headless with normal
helper-thread Ion compilation. The harness's default startup delay is retained.

Raw traces, harness logs, commands, exit codes, source revision/diff, libxul hash,
and analyzer hash remain under
`$FIREFOX_ROOT/artifacts/ion-templates/<timestamp>-<variant>/`. The analyzer and
runner are archived there for provenance. `manifest.json` is written before
capture, and `report.json` only after both phases succeed. Fossil stores the
report in observation stdout. A failed phase or missing valid installed guest
compilations fails the observation; partial logs remain available.

The active replay implementation is imported directly from
`$FIREFOX_ROOT/js/src/jit/ion_recurrence_replay.py`, which builds on the shared
reader in `ion_recurrence.py`; this experiment does not maintain a second
implementation. `FIREFOX_ROOT` must have the branch checked out. The Fossil analyzer re-reads the raw traces named by the
report's `directory` and replays them with the current analyzer, so it ignores the
report's own metrics and works on any schema 9 record whose traces remain on disk.
System-realm compilations are excluded; guest and self-hosted compilations are
replayed separately. Compilations without a valid key are excluded from both
pools and counted in `invalid_key_requests`; on route runs these are a handful of
parent-process scripts whose source text was not retained.

## NavBench routes

The route variants (`workspace-shuffle`, `media-pinball`, `wiki-rabbit-hole`,
`cake-quest`, `compiler-coffee`, `debugging-detour`, `headline-hop`,
`comparison-cart`, `weekend-wayfinder`, `paper-trail`) run the visit sequences in
`../common/navbench_routes.toml` live, signed out, through Browsertime's
interactive driver. The launcher, profile and visit validation are shared with
`0-3-navbench-ion-recurrence` via `../common/navbench_routes.py`. Each phase runs
the route's two passes in one cold browser session, with a fresh profile built
from Raptor's base profile directories. Route runs are not headless.

Revisits inside a route (`docs-a` twice in `workspace-shuffle`, and every page
again in the second pass) appear in the `runtime` and `session` pools.
`training` measures what the training session offers the evaluation session.
Live content changes between phases, so unlike the benchmarks, the two runs do not
execute identical code. A phase fails if any visit is missing or reports an error;
inspect `browsertime/` in the phase directory for consent screens or challenges.

## Interpretation

Each evaluation compilation is replayed against three donor pools:

- `runtime`: installed earlier in the same runtime.
- `session`: installed earlier anywhere in the evaluation session, with the
  analyzer's 1 ms cross-process clock margin.
- `training`: every installation from the training session, all available at
  evaluation startup.

Per pool, guest compilations report:

- `*_hit_fraction`: share of requests served by a donor, exactly or by
  subsumption.
- `*_served_fraction`: the part of those hits whose donor template differs
  from the request's but serves it.
- `*_hit_cpu_fraction`: share of backend CPU spent on hit requests.
- `*_function_only_fraction`: share of requests whose function had a donor, but
  none that serves it. The remainder are functions with no donor.

A template is the triple `(function, context, feedback)`; a donor serves a
request when function and context are equal and the donor's feedback sites are
a subset of the request's (see `js/src/jit/ion-recurrence.md`).

The other guest metrics are `requests`, `backend_cpu_ms`, `top1_template_coverage`
and `top2_template_coverage` (share of requests whose exact template is among its
function's one or two most frequent), and `fingerprint_overhead` (key
computation elapsed time over backend CPU). Self-hosted compilations report
`self_hosted_requests` plus hit, served and function-only fractions for the
`session` and `training` pools.

Backend CPU is helper-thread work, not page time or benchmark speedup.

The template preserves recorded specialization inputs, with pointers bound by
structure; it does not establish exact semantic type-profile equivalence or safe machine-code
reuse. The model assumes unlimited capacity, no lookup/binding costs, and the
observed request schedule. Instrumentation and synchronous logging add overhead.
These runs measure recurrence candidates and associated compilation work, not
an actual template implementation's performance.

Lower-tier execution time before Ion is not yet instrumented. Startup template
availability therefore does not yet yield an estimate of warmup savings. The
`training` pool measures compilation candidates available from a prior run,
not time saved by bypassing the JIT warmup lifecycle.

The capture's own reports break invalid templates down by reason
(`key_failures`); the bits are documented in `js/src/jit/ion-recurrence.md`.
