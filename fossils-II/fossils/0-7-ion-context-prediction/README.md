# Ion context prediction experiment

Searches the context of a script's first call, before it has any feedback,
for signal that selects among the Ion templates recorded for its function. At
that call a predictor either dispatches one of the recorded templates or
defers. A function is named across runs by its function key, a fingerprint of
its source text (self-hosted functions: build ID and source extent). A script
is one JSScript: the function in one realm of one process, identified by
process, realm, ScriptSource id and extent. A script is Ion-compiled when an
Ion compilation is linked to it; the template it is scored against is that of
its first linked root compilation with a valid template. Guest and
self-hosted scripts are scored separately; system-realm scripts are not.
Design notes: `~/spidermonkey/notes/10_30_2026_context_prediction_design.md`
and `11_01_2026_predictive_context_design.md`.

Captures use the release shell or browser from `justin/ion-recurrence/0-7-predictive-signal`,
which logs `IONCTX` entries, IC changes and profiles at the start of Ion compilation (schema 8) beside `IONREC` compilations (schema
11). Each observation runs two independent launches of the same workload with
different seeds (shell) or fresh profiles (browser), and one experiment is scored: `record 1, infer 2` records
templates in run 1 and infers them in run 2.

```sh
just build-shell-release
fossil bury 0-7-ion-context-prediction --project ambermonkey-oopsla --variant call-context
fossil bury 0-7-ion-context-prediction --project ambermonkey-oopsla --variant identity
fossil analyze 0-7-ion-context-prediction:call-context --project ambermonkey-oopsla --last 1
python3 fossils/0-7-ion-context-prediction/record.py call-context --dry-run
```

`survey.py [VARIANT...]` captures and analyzes browser variants one at a
time, every nav-bench route by default: after each capture it analyzes the
new record, keeps the output as `analysis.json` beside it, prints each
policy's outcome range over descriptors at the first call, and rewrites the
explorer (`emit_explorer.py`, the page `explorer.html`) under the project's
artifact directory from the newest analysis of every variant. `--no-bury`
analyzes each variant's newest record instead of capturing.

## Variants

`workloads/context.js` evaluates the same small library in 200 fresh realms
per launch, so each function occurs 200 times per launch. Ion compiles on the
main thread with low warm-up thresholds.

- `call-context`: each realm reaches `sum` through either an int-array or a
  double-array caller, and `area` through either an object-literal or a
  `Point` caller. The caller decides the template, so descriptors with
  callers should predict it and the function alone should not.
- `identity`: one caller per kernel picks the argument types at random, so
  context adds no signal over the function itself. Descriptors with callers
  should do no better than the function alone, since nothing the entry
  context logs separates either kernel's templates.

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
runs: the session is replayed in time order, each script is
predicted at its first call from the templates linked before it, and its own
template is recorded when its Ion code is linked. Scripts never Ion-compiled are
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
script when it serves the template of the script's first Ion compilation:
equal function and context, and feedback that is a subset of that template's.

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

- `stack`: up to 8 scripted frames, innermost first, so `stack[0]` is the
  caller, and `stack_more` when there were more. Native frames (C++ built-ins,
  DOM) are not frames here: a callback invoked through a native sees the
  script that called the native, and an empty stack means the function was
  entered from native code with no script below it. Self-hosted frames such as
  `Array.prototype.forEach` do appear.
- Per frame: the function key, `pc` (the bytecode offset of the call site in
  that frame) and the tier.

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

Only a script's earliest entry context is scored, as its first call, and
only if it is one (warm-up count zero, no resets); otherwise it may postdate
the script's own Ion compilation.

## Output

For each experiment:

- `checks`, per recording run and for the inference run: a ledger giving every
  Ion compilation, entry, profile and script exactly one disposition (reading fails unless
  each sums to what was read), OSR first Ion compilations, first calls per script
  (more than one means two scripts share a script key), the hook of each
  earliest entry, the warm-up count at each script's earliest entry,
  the immediate caller's tier (`none` for an empty stack), and truncated
  stacks. Profiles per point, profiles logged after their
  script's Ion compilation, and whether each Ion compilation's own profile
  admits its template (`stubs` and `fields` levels; it should, except where Warp
  folded stubs or the ICs changed between the profile and the snapshot).
- `population`: the inference run's functions with a decided script, by
  whether any of their scripts was Ion-compiled (`ion_compiled`,
  `never_ion_compiled`) and by the templates recorded for them in any
  context (`none`, `one`, `two_or_more`).
- `separation`, over the recording runs: Ion-compiled scripts of functions
  with two or more templates, split by how their templates differ.
  `nested_feedback`: every pair is ordered by feedback inclusion, so only
  how much feedback was gathered before compiling differs.
  `divergent_feedback`: some pair has the same context but neither feedback
  contains the other. `different_context`: some pair differs in compilation
  context. First-call context can only select among templates whose
  feedback diverges. Each kind reports, per descriptor, the functions (and their
  scripts) in which each descriptor key maps to one template without the
  descriptor being unique per script. Per context field (a flattened path
  such as `stack[0].tier`), the functions it separates the
  same way, for fields that separate at least one. This is in-sample: it says
  whether a disambiguating factor exists, not whether it recurs.
- `deltas`, over the recording runs: every pair of a function's templates
  whose feedback diverges, compared site by site with sites aligned by location. Each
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
- `decisions`: one row per decision point, policy, descriptor and group of
  scripts. `group` is `hinted`, a script whose Baseline code existed before
  its first call (its first entry's hook is `baseline`), which JIT hints
  cause, or `unhinted`; `templates` is the number recorded for the function
  in any context (`none`, `one`, `two_or_more`); `function` is whether any
  of the function's scripts was Ion-compiled in the inference run. The
  points are `first_call`, `baseline_call:k` for each k listed in
  `predictors.calls` (powers of two; the defaults decide at 1, 8 and 64),
  and `ion_compile`. At `baseline_call:k` the profile is the script's ICs as
  its own `ic` events before its k-th call into Baseline code left them; at
  `ion_compile` it is the profile logged when its Ion compilation started
  (IONCTX hook `request`). Either way the script is still described by its
  first call. A script that never reached a point, reached a Baseline call
  point only after its first Ion compilation started, or reached
  `ion_compile` only after its own Ion code was linked, is counted as
  `unreached`, and defers.

  T is the templates recorded for the script's function in its compilation
  context: its own Ion compilation's, or for a script never Ion-compiled,
  the one context its process (else the run) compiled under. A template in
  another context cannot be dispatched, so an empty T is no decision:
  `uncovered` counts those scripts by why, `no_template` for the function,
  none in its context (`other_context`), or a context that is not one
  (`unknown_context`).

  Each row counts, for Ion-compiled scripts: `true_dispatch` (the template
  serves the script's first Ion compilation), `false_dispatch` (it does
  not), `false_deferral` (some template in T would have served) and
  `true_deferral` (none would). For scripts never Ion-compiled:
  `never_ion_compiled_dispatch` and `never_ion_compiled_deferral`.
  `never_ion_compiled_dispatch_warm_up` gives, by power of two, the highest
  warm-up count each such script reached, which bounds how long its
  template would have run. Ties weight each choice equally, so counts can
  be fractional; `ties` counts such decisions and `unseen_keys` the
  decisions whose key was never recorded. Costs of each outcome are left to
  whoever reads the table. `by_class` splits the outcomes by what was
  recorded for the script's descriptor key (see Predictors): `one_template`
  and `never` were decided by the descriptor alone, the rest by the policy.

- `earliest_correct`: one row per policy, descriptor and group. Per
  Ion-compiled script, the earliest decision point from which every point it
  reached dispatched a template serving its first Ion compilation (ties
  count as the fraction that serves); `never` if no such point.
  `warm_up_saved_sum` is, per point, the sum over its mass of the script's
  warm-up count when its Ion compilation started minus its count at that
  point; divide by the mass for the mean. `ion_compile` saves zero.
  `covered` counts Ion-compiled scripts that had a template in T at some
  point they reached.

`browse` reports the same, with decisions replayed online.

## Predictors

A predictor is a descriptor and a policy. They come from
`js/src/jit/ion_context_predictors.py`, or from a `predictors.py` beside
`analyze.py` if one exists; its `register(predictors)` adds descriptors and
policies by name, with parameter lists expanded into one entry each, and
every pair is scored in a single replay. An analysis scores at most 16
descriptors.

The descriptor decides first. The outcomes recorded for a script's key,
restricted to the templates in T and to scripts never Ion-compiled, fall in
one class: `unseen`, `never` (only scripts never Ion-compiled), `one_template`,
`one_template_and_never`, or `two_or_more`. On `one_template` the descriptor
dispatches that template and on `never` it defers, whatever the policy.
Only the other classes reach the policy, which is a fail-safe.

Every descriptor is keyed within a function key. The default is
`context(...)`, with these parts, most general first, so that a key's
prefixes generalize it:

- `hint`: the hint bit.
- process state, from the run's own events in time order before the first
  call, in its process: `compiled` (a JSScript of the same function had
  linked an Ion compilation), `siblings` (log2 of the earlier first calls of
  the function), `age` and `realm_age` (log2 milliseconds since the
  process's epoch and since the realm's first call), `sibling_template` (the
  template the newest such compilation installed), `sibling_templates`
  (every template they installed), `caller_template` (the newest installed
  by one whose first call had the same nearest caller).
- `tiers`: the tiers of the nearest callers.
- `callers`: the function keys of the nearest callers.
- `sites`: the (function key, pc) call sites of the nearest callers.
- `backoff=n`: the key, then its prefixes dropping up to n parts; a script
  is decided at the first that was recorded.

The default slate is a ladder from the function key alone through caller
context and process state to the best descriptors found by a beam search
over these parts.

Policies:

- `defer` always defers, so its counts are the descriptor's alone.

- `random` weights every template in T equally, so its counts are the
  expectation of a uniform choice.
- `last_successful` dispatches the template in T that served the newest
  installed template recorded for the key, preferring the longest unbroken
  run of serving the newest ones. A template is proven by serving a script's
  first Ion compilation, whichever template was dispatched to it, since that is
  known once the script's Ion code is linked. A key with no proven template falls back to its
  longest prefix with one, down to the function alone. With none,
  it rotates through T in recording order. It never defers.
- `stable(n)` dispatches the newest installed template recorded for the key
  only when the n newest are one template, and defers otherwise.
- `specific` matches the script's IC profile against the
  templates recorded for its key by Warp's partial order: per op site of a
  template's outermost script, an IC not yet entered admits anything, a stub
  Warp would transpile (the newest, with no older stub entered since and no
  attach failure) admits only the template's stub, an IC Warp would leave
  generic admits no specialized site, and a bailout admits only an IC not
  yet entered. Sites a template lacks admit anything, and inlined scripts
  are not covered. It dispatches the admitted template transpiling the most
  outermost stubs, then the one with the most sites, and defers when none is
  admitted or there is no profile. A stub matches by its code (types), not
  its fields (shapes, callees).
- `oracle` sees the script's first Ion compilation and dispatches a template in T that serves it if
  one exists, which bounds every predictor; it is scored once, under
  descriptor `*`.

A policy is a function of what was recorded for its key and T, or a class
with memory that also observes each recorded outcome.

On Speedometer 3 (record launches 1 and 2, infer 3, first call),
`last_successful` with `context(hint=1,tiers=8,callers=2)` comes
closest to the oracle: the hint bit carries the scripts not hinted, the
callers' tiers the hinted ones, and callers' function keys add little.
