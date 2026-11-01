# Ion context prediction experiment

Asks whether the context descriptor of a function's first call, before it has
any feedback, predicts which Ion template the function will install. A
function is one script in one realm of one process (its label separates
scripts with identical source), named across runs by its source fingerprint;
its truth is the template of its first installed root compilation, or none. Design notes:
`~/spidermonkey/notes/10_30_2026_context_prediction_design.md`.

Captures use the release shell from `justin/ion-recurrence/predictive-signal`,
which logs `IONCTX` entries (schema 3) beside `IONREC` compilations (schema
9). Each observation runs three independent launches of the same workload with
different seeds. Two experiments are scored: `record 1, infer 2` records
templates in run 1 and infers them in run 2; `record 1 and 2, infer 3` records
in runs 1 and 2 and infers in run 3.

```sh
just build-shell-release
fossil bury 0-7-ion-context-prediction --project ambermonkey-oopsla --variant call-context
fossil bury 0-7-ion-context-prediction --project ambermonkey-oopsla --variant identity
fossil analyze 0-7-ion-context-prediction:call-context --project ambermonkey-oopsla --last 1
python3 fossils/0-7-ion-context-prediction/record.py call-context --dry-run
```

## Variants

`workloads/context.js` evaluates the same small library in 200 fresh realms
per launch, so each function occurs 200 times per launch. Ion compiles on the
main thread with low warm-up thresholds.

- `call-context`: each realm reaches `sum` through either an int-array or a
  double-array caller, and `area` through either an object-literal or a
  `Point` caller. The caller decides the template, so caller descriptors
  should predict it and identity should not.
- `identity`: one caller per kernel picks the argument types at random, so
  context adds no signal over the function itself. Caller descriptors should
  do no better than the `identity` descriptor; only argument shapes
  can separate `area`'s templates, and nothing separates `sum`'s, because the
  shape hash does not see element types.

These are controls for the pipeline, not results.

The browser variants (`speedometer3`, `jetstream3` and the ten NavBench routes)
are the measurement. They use the release browser from the same branch and the
launchers shared with 0-5 (`../common/browser_workloads.py`,
`../common/navbench_routes.py`); each launch is one full workload run in a
fresh browser, and every content process's traces join by pid. Route launches
see live content, so launches do not execute identical code.

`browse` is one headed browser session with a fresh profile, browsed by hand
until the browser is closed. There are no separate recording and inference
runs: the session is replayed in time order, each function that installs is
predicted at its first call from the templates installed before it, and its own
template is recorded when it installs. Functions that never install are not
scored, since nothing would be dispatched to them.

## Templates

A template is the IONREC triple `(function, context, feedback)`, described
in `js/src/jit/ion-recurrence.md`: the root's function key, a hash of the
process-wide state the code is only sound under (build, JitOptions, profiler
instrumentation, fuse dependencies), and the set of per-site feedback hashes.
References inside a site bind by a site-local ordinal and their structure, so
the template does not depend on the realm or process it was compiled in.
Truth is compared as the whole triple; `served` matching (feedback subsets)
is not used here.

## Records

Raw logs, commands, exit codes, source revision and diff, shell, analyzer and
workload hashes are kept under
`$FIREFOX_ROOT/artifacts/ion-context/<timestamp>-<variant>/launch-N/`.
`report.json` holds the capture's provenance; `analyze.py` scores the raw logs
with the current `js/src/jit/ion_context.py`. Binary checks, provenance,
environment and launch execution come from `../common/capture.py`; browser
launches run through `../common/progress.py`, which reports trace growth and
keeps logs when interrupted.

## Calling context

An `entry` context is logged when a guest function is entered from the
interpreter with a warm-up count of zero or a power of two, before its frame is
pushed, so a function gets up to five before the baseline interpreter takes
over. Each records `warm_up_count`. It records:

- `this` and `args`: the callee's receiver and up to 8 arguments, as deep
  values.
- `callee`: the function object as a deep value, and `environments`, the scope
  objects it closes over, innermost first, up to 8 and stopping at the global
  ones. Each scope gives its class, shape hash, the function key of the
  function whose call created it, and its first 8 slot values, which are the
  closed-over variables.
- `stack`: up to 8 scripted frames, innermost first, so `stack[0]` is the
  caller. Native frames (C++ built-ins, DOM) are not frames here: a callback
  invoked through a native sees the script that called the native, and an
  empty stack means the function was entered from native code with no script
  below it. Self-hosted frames such as `Array.prototype.forEach` do appear.
- Per frame: the function key, `pc` (the bytecode offset of the call site in
  that frame), the bytecode `op` there and the tier. Interpreter and baseline
  frames add their `this`, arguments and first 8 locals; Ion frames carry no
  values, since reading them can invalidate.

A value is its type tag; int32 and boolean values add the value, doubles
whether they are int32-valued or NaN, strings their length, atom, Latin-1 and
rope flags and, up to 64 characters, a hash of the characters. An object adds
its class, structural shape hash, dictionary mode, and, for functions, their
function key. Arrays add length; objects with dense elements add initialized
length, packedness and a bitmask of the value types among their first 32
elements. A cell still in the nursery adds its allocation site kind and, when
the site belongs to a script (allocations from baseline code), the function key
and pc of the allocating op. Deep values also list their first 8 slot values
and first 4 dense elements, as shallow values. Only a function's earliest entry
context is scored.

## Output

For each experiment, `context` characterizes the inference run's contexts:
functions, functions that installed a template and how many of those have a
context, the warm-up count at each function's earliest entry, the immediate
caller's tier (`none` for an empty stack), how many callers carried arguments,
and how many stacks were truncated.

`descriptors` holds one entry per context descriptor, a projection of the
context (`identity`, `args(shapes)`, `caller(k,pc)`, `caller_args(k,shapes)`,
`concat(...)`, and `oracle`, which is the truth itself). Recording maps
`(function, descriptor)` to the outcomes it saw, a template or none. At
inference the predictor dispatches the most common recorded outcome for the
function's descriptor: `correct` if that is the function's outcome, `wrong` if
not, and `no_match` if the descriptor was never recorded for the function, so
dispatch is deferred. Counts are keyed by the number of distinct templates
recorded for the function.

Known gaps: the return history ring is not built.
