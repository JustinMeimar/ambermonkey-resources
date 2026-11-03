# Ion warmup experiment

`0-5-ion-templates` measures the backend work of what each instance
installed. A template dispatched at an instance's first entry, before
Baseline gathers feedback, could also remove its lower-tier execution before
Ion installs. This experiment records that time. The terms are those of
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

IONREC `request` events carry the root script's profiler `label`, the
requesting thread's `tid`, the realm's profiler ID (`realm`), whether the
compilation is `osr`, the `warm_up_count` at request, `process_start_us`
(process creation on the trace's wall-anchored clock), and two milestones of
the script's current JitScript: `jit_script_us`, when it was created (entry
to the Baseline Interpreter), and `baseline_linked_us`, when Baseline code
first linked. This branch adds `last_ic_stub_us`, the latest IC stub
attachment credited to the script before the request (inlined ICs count for
their root), with `warm_up_count_at_last_ic_stub` beside it, the point JIT
hints key their threshold on, and `ion_threshold`, the script's Ion
threshold at request. Milestones are zero when unrecorded. Earlier
observations are not readable by the current analyzer; tag
`fossil/0-6-ion-warmup` pins the build that produced them.

Every launch runs the Gecko profiler from startup (`js,cpu` features, 1 ms
interval, main and worker threads, 1 GiB buffer per process). When the
workload finishes, a browsertime post-script (`gather_profile.cjs`) pauses
the profiler and gathers every live process's profile into
`launch-N/profile.json` before the browser shuts down. Live gathering moves
child profiles through shared memory; a shutdown profile would send each
child's profile as one IPC message, and Firefox silently drops one larger
than 256 MiB, as the busiest content process of a Speedometer run is. Each
sampled JS frame carries
its tier: C++ interpreter, Baseline Interpreter, Baseline or Ion. The
recording run is profiled too, because a template's compilation context
includes whether profiler instrumentation was compiled in.

Every variant runs headless (`MOZ_HEADLESS=1`), routes included, unlike 0-5.
Live sites may treat a headless browser differently (consent screens, bot
checks); a launch still fails if any visit is missing or reports an error.

Each workload has two variants. `<workload>` runs as shipped, with JIT
hints, like 0-5 and 0-7, so the warmup that remains is measured against what
ships. `<workload>-hints-off` runs with `javascript.options.jithints` off as a
control, so every script waits for the default Ion threshold. What hints
save is the difference between the two variants' lower-tier time, not a
phase of either. `hinted_threshold_requests` counts requests whose Ion
threshold hints lowered below the default (zero in the control), and
`by_threshold` splits every pool by whether the instance's threshold was
lowered. That is not 0-7's hinted bit, which is whether Baseline code
existed before the instance's first call, though JIT hints cause both.

Samples carry only a label and a realm, so instances are joined to them by
`(pid, tid, realm, label)`, and instances sharing that key are excluded
(`shared_label`). Profile frames carry the realm's profiler ID as their
inner window ID, so instances of one source in several realms on a thread
(Speedometer loads each suite into a fresh iframe, ten times) are attributed
separately. JS samples without a realm ID are reported as `no_realm_js_ms`
and not attributed. Sample times are relative to process creation, the same
instant as `process_start_us`, so trace milestones map onto the sample
timeline without a clock margin. The interpreter's frame labels are
truncated to 511 bytes, so both sides are compared on that prefix.
`max_process_start_skew_us` reports the disagreement between the profile's
own wall-clock start and `process_start_us` as a check.

Describing a snapshot for the trace runs on the main thread, inside Ion's
compilation label, between a request's `ready_us` and `described_us`; it
costs far more than building the snapshot (about 1.8 s per Speedometer
launch). Samples in those intervals, on every request's thread, guest or
not, are dropped before attribution and reported per thread as
`description_dropped_ms`. The instrumentation still slows the run itself.

A launch fails if a thread with guest Ion compilations is absent from the
profile, or if its earliest sample is later than its earliest JitScript
creation, which would mean the circular buffer overwrote the warmup.

## Measurement definitions

Classification lives in `$FIREFOX_ROOT/js/src/jit/ion_recurrence.py`
(`installed`, `classify`) and attribution in `ion_recurrence_warmup.py`
(`read_profile`, `warmup`); `analyze.py` only aggregates. A sample is
attributed to the innermost JS frame on its stack, and split by what ran
below that frame: the JS itself (`js_code`), main-thread Baseline or Ion
compilation (`jit_compiler`, from the profiler's compilation labels), or any
other categorized native frame (`native_calls`, mostly DOM). Each sample
weighs one interval; `cpu_ms` instead weighs it by the thread CPU time since
the previous sample.

Per instance that installed, with exclusions counted in instances
(`never_installed`, `no_label`, `no_realm`, `shared_label`):

- **Class**, per set of recorded templates, as in 0-5: `served`,
  `not_served`, `other_context` or `no_template`. The sets are
  `record 1, infer 2` and the inference run replayed online
  (`online (runtime)`, `online (process)`, `online (run)`).
- **Lower-tier time**: samples in the interpreter, Baseline Interpreter or
  Baseline before what it installed linked, by tier and by phase:
  - `feedback`: until the last IC stub attached. Warp needs this feedback,
    so hints cannot skip it; only a template dispatched at the first entry
    can. Hints still shorten it, because eager Baseline compilation moves it
    out of the Baseline Interpreter.
  - `settled`: from there to the instance's first Ion request. Hints
    shorten it, since they set the threshold to the warm-up count at the
    last IC stub plus 10 (at least 210 with pretenured allocation sites).
  - `compiling`: first request to link, including the wait for lazy
    linking. Templates remove the backend; hints do not.

  An instance without IC stub attachments has no `feedback` phase.
- **Scaled**: `js_code` time of `served` instances times `1 - 1/s` for an
  assumed Ion speedup `s` of 3 and 10, since with a template the function
  still executes, in Ion. Native callees run the same either way and are not
  scaled.

`served` is the oracle's bound: it assumes every dispatch to a served
instance is correct and costs nothing, and that dispatching to instances
that never install, or that a template does not serve, costs nothing. 0-7
measures how often predictors dispatch correctly at the first entry, and how
early wrong dispatches are rejected; joining its per-instance outcomes to
this time needs one capture with both instrumentations.

Every metric is reported over the whole inference run (`run`) and, when the
profile has Speedometer's per-step `-sync` and `-async` measures, within
those windows only (`measured`), which is the time Speedometer scores.
`measured_ms` is the union of the windows on each thread and
`measured_description_ms` the dropped description samples inside them; the
measured time of the work itself is their difference. `by_function` sums
instances per function key, with its served instance count, so that
iterations aggregate the same function. A key can name identical source in
several bundles, so it carries no label.

What hints save over the whole workload is larger than what they save in
the warmup of instances that install: eager Baseline compilation also
removes Baseline Interpreter time of functions that never reach Ion. Both
come from comparing the two variants' `thread_tiers` and `attributed_lower`.

Also reported: lower-tier and Ion samples after the first link (invalidation
churn and lazy entry, never attributed), Ion samples before it
(`inlined_in_ion`: the function inlined into an already compiled caller),
and every thread's samples by tier as context.

To stay conservative:

- Lower-tier time of an inlined callee is never attributed to its caller's
  template. It counts only if the callee installed its own compilation.
- Instances that never install are excluded: there would be no template to
  serve them.

## Caveats

The profiler adds overhead to every launch, and its instrumentation is
compiled into every Ion and Baseline body, so absolute times are inflated
relative to unprofiled runs. A 1 ms interval is coarse per instance and
meaningful only in aggregate. Samples landing between a successful Ion link
and the first entry into Ion code fall under `after_install`.
`jit_script_us` describes the current JitScript, so a script whose
JitScript was discarded and recreated reports the later creation.
