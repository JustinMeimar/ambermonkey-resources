# Ion template backend work experiment

Measures the backend compilation work of what each instance installed, split
by whether a recorded template serves it. The terms are those of
`0-7-ion-context-prediction`: an instance is one script (its process, realm,
ScriptSource id and extent in that source), named across runs by its
function key; what it installed is the template of its first installed
compilation; a recorded template serves it when function and compilation
context are equal and the recorded feedback is a subset of what it installed.

The benchmark variants `speedometer3` and `jetstream3`, and the ten live
NavBench route variants, capture IONREC compilation lifecycles using the
release browser from `justin/ion-recurrence/0-5-backend-savings`. Each
observation runs two independent launches of the same workload with fresh
profiles, and one experiment is scored: `record 1, infer 2` records the
templates launch 1's instances installed and classifies what launch 2's
instances installed against them. No Ion cache is enabled. JIT hints are on,
as in 0-7. Earlier observations are not readable by the current analyzer;
tag `fossil/0-5-ion-templates` pins the build that produced them.

Run from the Firefox development environment (`direnv`), after building with
`just build build-browser-release`:

```sh
fossil bury 0-5-ion-templates --project ambermonkey-oopsla --variant speedometer3 --iterations 1
fossil analyze 0-5-ion-templates:speedometer3 --project ambermonkey-oopsla --last 1
python3 fossils/0-5-ion-templates/record.py speedometer3 --dry-run
```

Omitting `--variant` runs all twelve. `FIREFOX_ROOT` can select another
checkout, provided its release browser and analyzer match.

## Workloads and records

The shared `common/browser_workloads.py` launcher supplies one browser cycle
and one page cycle per launch. Speedometer uses the harness defaults.
JetStream uses the existing JS-only configuration,
`tag=js&iterationCount=3&worstCaseCount=1`; it is not the full default
JetStream suite. Both run headless with normal helper-thread Ion compilation.

Raw traces, harness logs, commands, exit codes, source revision and diff,
libxul hash and analyzer hash remain under
`$FIREFOX_ROOT/artifacts/ion-templates/<timestamp>-<variant>/launch-N/`.
`manifest.json` is written before capture, and `report.json`, the capture's
provenance, only after every launch succeeds. A launch fails if no guest
instance installed a valid template. `analyze.py` re-reads the raw traces
with the current `js/src/jit/ion_recurrence_replay.py`, which builds on the
shared reader in `ion_recurrence.py`.

The NavBench routes run the visit sequences in `../common/navbench_routes.toml`
live, signed out, through Browsertime's interactive driver, with the launcher,
profile and visit validation shared with 0-3 and 0-7 via
`../common/navbench_routes.py`. Each launch runs the route's two passes in one
cold browser session. Route runs are not headless. Live content changes
between launches, so launches do not execute identical code. A launch fails
if any visit is missing or reports an error.

## Output

Guest and self-hosted instances are reported separately; system-realm
compilations are excluded. For `record 1, infer 2`, and for the inference run
replayed online (`online (runtime)`, `online (process)`, `online (run)`: what
other instances in that scope installed and linked before this instance's
first request, with a 1 ms clock margin between processes), each report
gives:

- `classes`: per class, the instances, and the backend elapsed and CPU time
  of what they installed. `served`: a recorded template serves it.
  `not_served`: templates were recorded in its compilation context, none
  serves it. `other_context`: templates were recorded only in other
  contexts. `no_template`: none were recorded for its function. Under
  `record 1, infer 2`, `served` is the instances 0-7's oracle dispatches to
  correctly, less any 0-7 excludes for lacking a logged first entry.
- `other_compilations`: every compilation that is not what an instance
  installed, by why: `later_install`, `not_installed:<outcome>`, or
  `invalid_template`. `instances_with_other_compilations` counts the
  instances they belong to.
- `key_failures`: invalid templates by reason (bits in
  `js/src/jit/ion-recurrence.md`).

`fingerprint_overhead` is template description time over backend CPU in the
inference run.

## Interpretation

A served instance's backend work is the most a template dispatched to it
could remove, before lookup, loading and binding costs, and assuming the
dispatch is correct: false dispatches and the instances that never install
are not costed here (see 0-7). Backend CPU is helper-thread work, not page
time or benchmark speedup. The recorded schedule stays fixed; the replay does
not simulate earlier installation or changed execution. A template preserves
recorded specialization inputs, with references bound by structure; it does
not establish safe machine-code reuse. Lower-tier execution before Ion is
measured by `0-6-ion-warmup`.
