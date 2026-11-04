# Ion templates experiment

Records every Ion compilation of a workload under the template model
`(function, context, feedback)` and how many templates each function
produces, with enough detail to see how and why a function's templates
differ, and whether the run-time profile at a request could be served by a
template recorded for its function. There is no cache and no inference
policy: the workload runs, and every compilation is described. The model and
every event are described in `js/src/jit/ion-recurrence.md` on
`justin/ion-recurrence/0-5-backend-savings`.

- **function**: the root script's identity (source text and immutable flags;
  build ID and extent for self-hosted scripts).
- **context**: compared by equality, never guarded: build, JitOptions,
  profiler instrumentation, and the entry (the OSR loop, or the function
  entry).
- **feedback**: the WarpSnapshot as a set of sites, one per op snapshot,
  inlined script, fuse kind relied on, and optimization assumed not to bail
  out. A template serves a request when function and context are equal and
  its feedback is a subset of the request's.

## Variants

Each observation runs two independent launches of one workload. Each launch
is complete on its own; the second exists to check how many of its profiles
the first launch's templates relate to, not to simulate a cache.

- `speedometer3`: the Raptor Speedometer 3 harness defaults, headless.
- The ten NavBench routes (`workspace-shuffle`, `media-pinball`,
  `wiki-rabbit-hole`, `cake-quest`, `compiler-coffee`, `debugging-detour`,
  `headline-hop`, `comparison-cart`, `weekend-wayfinder`, `paper-trail`):
  the visit sequences in `../common/navbench_routes.toml`, live and signed
  out, through Browsertime, headed, two passes per launch in one cold
  browser session. Live content changes between launches.
- `determinism`: shell control. `workloads/context.js` evaluates the same
  library in 200 fresh realms with the same seed in both launches. Both
  launches must produce the same template set for every function; any
  difference means the description depends on something other than what
  Warp compiled from.
- `separation`: shell control. Each realm reaches `sum` through an
  int-array or a double-array caller and `area` through an object-literal
  or a `Point` caller, with a different seed per launch. Each kernel should
  have one template per caller type, which checks that templates do
  separate what Warp specializes on.

Pinned settings, recorded in `manifest.json`: two route passes,
`javascript.options.jithints` true, the default warm-up thresholds in the
browser, and for the shell `--ion-offthread-compile=off
--baseline-warmup-threshold=10 --ion-warmup-threshold=100`. System-realm
compilations are logged and kept apart from guest and self-hosted ones.

```sh
just build build-browser-release        # and build-shell-release for controls
fossil bury 0-5-ion-templates --project ambermonkey-oopsla --variant determinism
fossil bury 0-5-ion-templates --project ambermonkey-oopsla --variant speedometer3
fossil analyze 0-5-ion-templates:speedometer3 --project ambermonkey-oopsla --last 1
python3 fossils/0-5-ion-templates/record.py headline-hop --dry-run
```

## Records

Raw traces, harness logs, commands, exit codes, source revision and diff,
binary and analyzer hashes remain under
`$FIREFOX_ROOT/artifacts/ion-templates/<timestamp>-<variant>/launch-N/`.
`manifest.json` is written before capture and `report.json` only after both
launches succeed. A launch fails if it produced no valid template, and the
observation is discarded if the binary changed during capture.

The browser logs `ionRecurrence:3`: per request, its script, page
(`filename`) and timestamps; the Baseline IC profile it reads; its template
with every site's location, parts and reference counts; the template's
readable form once per runtime; the outcome; and, for linked code, when and
why it left its script.

## Output

`analyze.py` runs `js/src/jit/ion_templates.py` on each launch, one launch
at a time, into `<capture>/analysis/launch-N/`: `templates.json` (per
function, its templates with forms), `compilations.jsonl` (every
compilation in request order, with unlinks), `profiles.jsonl` (per request,
how every template recorded for its function relates to the profile; launch
2 also against launch 1's templates) and `checks.json`. It prints the
checks, the distribution of templates per function in each launch, and for
functions seen in both launches how many templates each launch produced and
shared.

## Interpretation

These are counts of what Warp compiled from and what the profiles held, not
of reusable code. A template preserves recorded specialization inputs with
references bound by structure; it does not establish that machine code
could be reused. References are counted by whether their structure, their
realm or only their identity binds them. Describing profiles and forms
costs main-thread time, logged per compilation (`profile_us`, `form_us`),
which shifts when compilations happen; it does not change what each one
was compiled from.
