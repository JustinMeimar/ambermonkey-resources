# Ion warmup experiment

`0-5-ion-templates` measures the backend work of what each instance
installed. A template dispatched at an instance's first entry, before
Baseline gathers feedback, could also remove its lower-tier execution before
Ion installs. This experiment counts that execution. The terms are those of
`0-7-ion-context-prediction`: an instance is one script (its process, realm,
ScriptSource id and extent in that source), named across runs by its
function key; what it installed is the template of its first installed
compilation; a recorded template serves it when function and compilation
context are equal and the recorded feedback is a subset of what it
installed.

The variants and launches are those of 0-5: two independent launches with
fresh profiles, scored as `record 1, infer 2`, with no cache enabled. Build
with `just build build-browser-release` from
`justin/ion-recurrence/0-6-warmup-savings` (IONREC with the last IC stub
fields), then:

```sh
fossil bury 0-6-ion-warmup --project ambermonkey-oopsla --variant headline-hop --iterations 1
fossil bury 0-6-ion-warmup --project ambermonkey-oopsla --variant headline-hop-hints-off --iterations 1
python3 fossils/0-6-ion-warmup/record.py headline-hop --dry-run
```

## Capture

IONREC `request` events carry the requesting thread's `tid`, the realm's
profiler ID (`realm`), whether the compilation is `osr`, the `warm_up_count`
at request, and two milestones of the script's current JitScript:
`jit_script_us`, when it was created, and `baseline_linked_us`, when Baseline
code first linked. This branch adds `last_ic_stub_us`, the latest IC stub
attachment credited to the script before the request (inlined ICs count for
their root), with `warm_up_count_at_last_ic_stub` beside it, the point JIT
hints key their threshold on, and `ion_threshold`, the script's Ion
threshold at request. Milestones are zero when unrecorded.

The warm-up count is reset by discarding GCs, caught exceptions and
executable memory pressure, so it is not a measure of execution. Each
JitScript also keeps the counts its resets dropped, and the trace carries the
warm-up total, count plus dropped counts, at the request (`warm_up_total`),
at the last IC stub attachment (`warm_up_total_at_last_ic_stub`) and, on
`finish` events, at link (`warm_up_total_at_link`). Warm-up counts are
function entries and loop iterations in the C++ interpreter, the Baseline
Interpreter and Baseline; Ion code never counts. Earlier observations are
not readable by the current analyzer; tag `fossil/0-6-ion-warmup` pins the
build that produced them.

No launch is profiled, as in 0-5 and 0-7. Every variant runs headless
(`MOZ_HEADLESS=1`), routes included, unlike 0-5. Live sites may treat a
headless browser differently (consent screens, bot checks); a launch still
fails if any visit is missing or reports an error, or if any record breaks
the order of the warm-up totals.

Each workload has two variants. `<workload>` runs as shipped, with JIT
hints, like 0-5 and 0-7, so the warmup that remains is measured against what
ships. `<workload>-hints-off` runs with `javascript.options.jithints` off as a
control, so every script waits for the default Ion threshold. What hints
save is the difference between the two variants' lower-tier counts, not a
phase of either. `hinted_threshold_requests` counts requests whose Ion
threshold hints lowered below the default (zero in the control), and
`by_threshold` splits every pool by whether the instance's threshold was
lowered. That is not 0-7's hinted bit, which is whether Baseline code
existed before the instance's first call, though JIT hints cause both.

## Measurement definitions

Classification lives in `$FIREFOX_ROOT/js/src/jit/ion_recurrence.py`
(`installed`, `classify`) and the phase split in `ion_recurrence_warmup.py`
(`warmup`); `analyze.py` only aggregates.

Per instance that installed, with instances that never installed counted as
`never_installed`:

- **Class**, per set of recorded templates, as in 0-5: `served`,
  `not_served`, `other_context` or `no_template`. The sets are
  `record 1, infer 2` and the inference run replayed online
  (`online (runtime)`, `online (process)`, `online (run)`).
- **Lower-tier count** (`lower`): the warm-up total at the link of what it
  installed, split by phase:
  - `feedback`: until the last IC stub attached. Warp needs this feedback,
    so hints cannot remove it; only a template dispatched at the first entry
    can.
  - `settled`: from there to the instance's first Ion request. Hints
    shorten it, since they set the threshold to the warm-up count at the
    last IC stub plus 10 (at least 210 with pretenured allocation sites).
  - `compiling`: first request to link, including the wait for lazy
    linking. Templates remove the backend; hints do not.

  An instance without IC stub attachments has no `feedback` phase. Phase
  boundaries are taken in order, so an IC stub attached after the first
  request moves that execution into `settled`.

Elided warm-up (`elided`, per pool) is what a served instance would not
execute in lower tiers: everything with a template dispatched at its first
entry (`at_first_entry`), or `settled` and `compiling` with one dispatched
once its feedback settled (`after_feedback`). These are the template
scenarios of the Speedometer Ion warmup report, in warm-up counts. What JIT
hints elide is the difference in lower-tier counts between `<workload>` and
`<workload>-hints-off`, measured rather than derived from the timeline.

`served` is the oracle's bound: it assumes every dispatch to a served
instance is correct and costs nothing, and that dispatching to instances
that never install, or that a template does not serve, costs nothing. 0-7
measures how often predictors dispatch correctly at the first entry, and how
early wrong dispatches are rejected.

To stay conservative, instances that never install are excluded: there would
be no template to serve them.

## Caveats

Counts are not time: one loop iteration of a small body counts as much as
one of a large body, and native callees such as DOM calls are not counted.
A total belongs to one JitScript. It starts at the count the JitScript was
created with, and executions on a released JitScript are lost; the first
request is the earliest on the JitScript of what the instance installed,
and `instances_with_requests_on_earlier_jit_scripts` counts instances where
earlier requests were on a released one. Executions of a callee under a
caller's trial-inlined ICScript count toward that ICScript, not the callee's
total, and end when the caller installs.
