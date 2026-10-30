# Ion context prediction experiment

Asks whether VM state visible at a function copy's first call, before it has any
feedback, predicts which Ion template that copy will install. A template is the
IONREC template key (the pointer-normalized `WarpSnapshot` hash); a copy is
`(pid, tid, realm, function)`; the truth for a copy is the template of its first
installed root compilation, or none. Design notes:
`~/spidermonkey/notes/10_30_2026_context_prediction_design.md`.

Captures use the release shell from `justin/ion-recurrence/predictive-signal`,
which logs `IONCTX` sights (schema 1) beside `IONREC` compilations (schema 8).
Each observation runs three independent launches of the same workload with
different seeds. Training on launch 1 scores against launch 2 (`1->2`), and
training on launches 1 and 2 scores against launch 3 (`12->3`).

```sh
just build-shell-release
fossil bury 0-7-ion-context-prediction --project ambermonkey-oopsla --variant call-context
fossil bury 0-7-ion-context-prediction --project ambermonkey-oopsla --variant identity
fossil analyze 0-7-ion-context-prediction:call-context --project ambermonkey-oopsla --last 1
python3 fossils/0-7-ion-context-prediction/record.py call-context --dry-run
```

## Variants

`workloads/context.js` evaluates the same small library in 200 fresh realms
per launch, so each function has 200 copies per launch. Ion compiles on the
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

## Records

Raw logs, commands, exit codes, source revision and diff, shell, analyzer and
workload hashes are kept under
`$FIREFOX_ROOT/artifacts/ion-context/<timestamp>-<variant>/launch-N/`.
`report.json` holds the full tournament for both splits; `analyze.py` re-reads
the raw logs with the current `js/src/jit/ion_context.py`, through the same
scoring as `record.py`. Binary checks, provenance, environment and launch
execution come from `../common/capture.py`; browser launches run through
`../common/progress.py`, which reports trace growth and keeps logs when
interrupted.

## Interpretation

Each descriptor is a projection of a sight (`identity`, `args(shapes)`,
`caller(k,pc)`, `caller_args(k,shapes)`, `concat(...)`, and `oracle`, which
is the truth itself and bounds what recurrence allows). Training builds
`(function, descriptor key) -> template counts`. At evaluation the predictor
predicts the key's most common training template, or nothing if the key never
occurred in training. Per copy: TP predicted the installed template, FP
predicted another, FN predicted nothing for a copy that installed, TN
predicted nothing for a copy that never installed. Accuracy is (TP + TN) over
copies of functions that installed a template in training.

The verdict compares descriptors on functions that had more than one template
in training, the only place context can beat identity: `signal_found` is true
when some descriptor predicts more of those copies correctly than `identity`,
and `extra_correct_copies` says by how many. `ion_request` sights are scored
separately; they see feedback, so they bound rather than answer the question.

The controls behave: on `call-context`, `caller(k=1)` is 0.990 accurate on
multi-template copies against identity's 0.782; on `identity`, nothing beats
identity. `args(shapes=1)` does not separate `area`'s literal and `Point`
arguments because the template key replaces shapes with ordinals, so objects
of equal layout share a template; shapes only matter when they change the IC
structure.

Known gaps: caller frames running in Ion carry no arguments, since reading them
can invalidate; the shape hash does not see array element kinds; the return
history ring is not built.
