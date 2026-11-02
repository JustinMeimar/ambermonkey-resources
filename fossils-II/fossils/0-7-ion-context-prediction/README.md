# Ion context prediction experiment

Searches the context of a function's first call, before it has any feedback,
for signal that selects among the Ion templates recorded for it. At that call
a predictor either dispatches one of the recorded templates or defers. An
instance is one script: its process, realm, ScriptSource id and extent in that
source. It is named across runs by its source fingerprint; its truth is the
template of its first installed root compilation, or none.
Design notes: `~/spidermonkey/notes/10_30_2026_context_prediction_design.md`
and `11_01_2026_predictive_context_design.md`.

Captures use the release shell from `justin/ion-recurrence/predictive-signal`,
which logs `IONCTX` entries, IC changes and request profiles (schema 7) beside `IONREC` compilations (schema
11). Each observation runs three independent launches of the same workload with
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
until the browser is closed; `browse-1m` is the same session, stopped after
60 seconds. There are no separate recording and inference
runs: the session is replayed in time order, each function that installs is
predicted at its first call from the templates installed before it, and its own
template is recorded when it installs. Instances that never install are
scored but never recorded, since that is only known when the session ends.

## Templates

A template is the IONREC triple `(function, context, feedback)`, described
in `js/src/jit/ion-recurrence.md`: the root's function key, a hash of the
process-wide state the code is only sound under (build, JitOptions, profiler
instrumentation), and the set of per-site feedback hashes, which includes one
site per kind of fuse the code relies on. Each site is also described by its
location (inline path and depth, kind, pc, bytecode op), its CacheIR stub kind,
ops and field types, and a hash per part (the stub's code, each field, a
script's bailout flags or OSR pc, and so on). References inside a site bind by a
site-local ordinal and their structure, so the template does not depend on the
realm or process it was compiled in. A recorded template is correct for an
instance when it serves the instance's truth: equal function and context, and
feedback that is a subset of the truth's.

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
pushed (`hook: enter`), so a function gets up to five before the baseline
interpreter takes over. A script that already has a JitScript when it first
runs, such as one compiled eagerly because its source ran in another realm,
skips that path. Baseline code generated while the log is enabled counts the
calls that enter it at its prologue in the script's JitScript (`calls`), and
logs the context of each call whose count is a power of two, from the frame
it pushed (`hook: baseline`). A call into a script compiled before it first
ran is thus its first call; a script that reached Baseline from the
interpreter first ran some calls there, which `calls` does not count. Calls
Ion runs are not counted. Each records `warm_up_count`, `warm_up_resets`,
`calls` (zero without a JitScript), the script's `source`, `start` and
`end`, and:

- `url`: a hash of the entered script's URL without its query or fragment.

- `this` and `args`: the callee's receiver and up to 8 arguments.
- `stack`: up to 8 scripted frames, innermost first, so `stack[0]` is the
  caller, and `stack_more` when there were more. Native frames (C++ built-ins,
  DOM) are not frames here: a callback invoked through a native sees the
  script that called the native, and an empty stack means the function was
  entered from native code with no script below it. Self-hosted frames such as
  `Array.prototype.forEach` do appear.
- Per frame: the function key, `pc` (the bytecode offset of the call site in
  that frame) and the tier. Interpreter and baseline frames add up to 8
  arguments; Ion frames carry none, since reading them can invalidate.
- `returns`, on interpreter and baseline frames: the results of the calls that
  frame completed since it began, newest first, up to 8, each with the `pc`
  of its call op, and `returns_more` when there were more. A call is any call,
  new, super-call, spread or eval op; getters, setters, coercions and calls
  made by native code are not recorded. Ion frames record nothing, and calls
  Ion inlined are invisible. Results are kept in a ring of the last 256
  completed calls per context, tagged with the frame's address and script. An
  address is reused once its frame returns, so an entry counts as the frame's
  own only if no outer frame completed a call after it. `returns_bound` is the
  depth of the outer frame that bounded the search: 1 (the caller's caller)
  is exact; a deeper bound means intermediate frames record nothing, and a
  frame at the same address with the same script may have contributed;
  `null` means the ring held no bound. Baseline code records returns only if
  it was generated while the log was enabled.

An IC is described by its `pc`, `mode` (0 specialized, 1 megamorphic, 2
generic), the fallback's entered count, whether it failed to attach since its
last transition, and its stubs, newest first, each the hash of its code
(equal to a transpiled copy's `stub` part), a hash of its field parts, and
its entered count. The engine logs only changes, never chosen moments:

- An `ic` event (`hook`: the change) describes one IC after it changed:
  `attach` (a stub attached, or a case added to a folded stub), `fold`
  (stubs folded into one), `inline` (a call stub replaced to trial-inline
  its callee), `transition` (to a megamorphic or generic mode, which drops
  its stubs) or `failure` (the first failure to attach since the last
  transition). Its header's `calls` and `warm_up_count` place it. Changes to
  a trial-inlined copy of the script's ICs, specialized to one call site,
  add `inlined`: the ICScript's depth and the root script's identity,
  warm-up count and calls. Entered counts change without events, so a
  stub's count is as of the IC's latest event. Stubs purged by GC log
  nothing.
- A `profile` event (`hook: request`) describes every IC that attached a
  stub or entered its fallback when Ion is requested, before Warp reads the
  ICs.

Both are skipped (`skipped: gc`) while an incremental GC is in progress,
since stubs hold weak pointers.

A value is its type tag; an object adds its class, structural shape hash and,
for a scripted function, its function key. Only an instance's earliest entry
context is scored, and only if it is a first run (warm-up count zero, no
resets); otherwise it may postdate the instance's own install.

## Output

For each experiment:

- `checks`, per recording run and for the inference run: a ledger giving every
  request, entry, profile and instance exactly one disposition (reading fails unless
  each sums to what was read), OSR first installs, first entries per instance
  (more than one means two scripts share an instance key), the hook of each
  earliest entry, the warm-up count at each instance's earliest entry,
  the immediate caller's tier (`none` for an empty stack), how the caller's
  returns were bounded (`caller`, `outer`, `none`), and truncation of stacks,
  arguments and returns. Profiles per point, profiles logged after their
  instance's install, and whether each install's own request profile admits
  its template (`stubs` and `fields` levels; it should, except where Warp
  folded stubs or the ICs changed between the profile and the snapshot).
- `separation`, over the recording runs: installed instances of functions
  with two or more templates, split by how their templates differ.
  `coverage`: every pair is ordered by feedback inclusion, so only how much
  feedback was gathered before compiling differs. `conflicting`: some pair
  has the same context but neither feedback contains the other. `context`:
  some pair differs in context. First-call context can only select among
  conflicting templates. Each kind reports, per descriptor, the functions (and their
  instances) in which each descriptor key maps to one template without the
  descriptor being unique per instance. Per context field (a flattened path
  such as `stack[0].returns[0].value.shape`), the functions it separates the
  same way, for fields that separate at least one. This is in-sample: it says
  whether a disambiguating factor exists, not whether it recurs.
- `deltas`, over the recording runs: every pair of conflicting templates of a
  function, compared site by site with sites aligned by location. Each
  difference is one category: `absent` (a site only one template has),
  `inlined_one_side` (a call only one template inlined, counted once however
  many sites it holds), `inlined_other_script`, `kind` (the op snapshot kind
  differs at one pc, such as an inlined call against a CacheIR call), `ir`
  (the CacheIR stub's ops differ), `field` (same ops, a stub field differs,
  named by its type: a different `Shape`, a different `JSObject` such as a
  callee), `shapes`, `offsets`, or `script:`/`root:` and the part that
  differs (`bailouts`, `osr`, `env`, ...). Reported per category: the pairs
  it appears in, its differences, the pairs it alone explains, root against
  inlined depth, the most common details (category, op, stub kind, field) and
  the most common CacheIR op-sequence changes. `location_collisions` counts
  sites sharing a location and should be zero.
- `decisions`, by decision point, then judge, then policy, then descriptor.
  The points are `entry`, `calls:k` for each k the grid lists in
  `grid.calls` (powers of two; the default grid decides at 2, 4, ..., 128),
  and `request`. At `calls:k` the profile is the instance's ICs as its own
  `ic` events before its k-th call's logged entry left them, and the
  decision is made at that entry; at `request` it is the request profile.
  Either way the instance is still described by its first entry. An
  instance that never reached a point, reached a call point only after its
  first Ion request, or reached `request` only after its own install, is
  counted as `unreached`, and defers. The search grid comes
  from `js/src/jit/ion_context_grid.py`, or from a `grid.py` beside
  `analyze.py` if one exists; a grid module's `register(grid)` adds
  descriptors, policies and judges by name, with parameter lists expanded
  into one entry each, and every combination is scored in a single replay.
  Every descriptor is keyed within a function key, so identity is implicit.
  The defaults: `identity`; `calling(k,pc)`, the k innermost callers' function
  keys, with call-site pcs if `pc`; `annotated_calling(k,shapes)`, those
  callers with call-site pcs, each annotated with the type (and, with
  `shapes`, the shape) of the newest value a call it made returned to it;
  `args(shapes)`; `url`; and `instance`, unique per instance. Policies:
  `random` weights every template in T equally, so its counts are the
  expectation of a uniform choice; `last_successful` dispatches the template
  in T that served the newest installed truth recorded for the key, preferring
  the longest unbroken run of serving the newest truths, and with no truth for
  the key rotates through T in recording order. A template is proven by
  serving a truth whichever template was dispatched, since an instance's
  truth is known once it installs. Neither defers. `oracle` is a policy that
  sees the truth, so it is scored once, under descriptor `*`. `specific(fields)`
  matches the instance's IC profile against the templates recorded for its
  key by Warp's partial order: per op site of a template's outermost script,
  an IC not yet entered admits anything, a stub Warp would transpile (the
  newest, with no older stub entered since and no attach failure) admits only
  the template's stub, an IC Warp would leave generic admits no specialized
  site, and a bailout admits only an IC not yet entered. Sites a template
  lacks admit anything, and inlined scripts are not covered. It dispatches
  the admitted template transpiling the most outermost stubs, then the one
  with the most sites, and defers when none is admitted or there is no
  profile. With `fields` a stub must also match in its fields (shapes,
  callees), without only in its code (types). `stable(n)` dispatches the
  newest truth recorded for the key only when the n newest truths are one
  template, and defers otherwise. `inlined(caller,fallback)` re-roots the
  subtree of every installed template that inlined the function, as the
  callee's feedback seen at that call site, and dispatches the templates in
  T that would serve the newest one (op sites only), preferring the most op
  sites; with `caller`, only subtrees inlined by the instance's calling
  function at its calling pc count; without such a subtree it defers, or
  with `fallback` acts as `last_successful`. The default
  judge is `strict`. A policy is a function of what was recorded for its key
  and T, or a class with memory that also observes each recorded outcome. A dispatch is a
  `true_dispatch` if the template serves the instance's truth, otherwise
  `false_dispatch_wrong`, or `false_dispatch_none` if the instance never
  installs. A deferral is a `false_deferral` if some recorded template would
  have served, otherwise a `true_deferral`. Counts are keyed by the number of
  templates recorded for the function; `uncovered` counts instances with none.
  Ties among equally common outcomes weight each choice equally, so counts can
  be fractional; `ties` counts such decisions, `unseen_keys` the decisions
  whose key was never recorded, and `decided` the instances scored. `oracle`
  dispatches any recorded template that serves the truth, which bounds every
  descriptor. `instance` can never dispatch correctly online; a nonzero
  `true_dispatch` means a decision saw its own outcome. Costs of each outcome
  are left to whoever reads the matrix.

`browse` reports the same three, with decisions replayed online. Both
report `arrivals`, by judge, policy and descriptor: when each predictor's signal
arrives. Per installed instance, its arrival is the earliest decision point
from which every point it reached dispatched a template serving its truth
(ties count as the fraction that serves); `never` if no such point.
`arrived` masses are split by the hook of the instance's first entry
(`enter`, the interpreter; `baseline`, a script Baseline-compiled before its
first run, which JIT hints imply). `lead_sum` is, per arrival point, the
sum over arriving mass of the instance's warm-up count at its own Ion
request minus its count at that point; divide by the mass for the mean
lead. An arrival at `request` leads by zero. `covered` counts installed
instances that had a recorded template at some point they reached.
