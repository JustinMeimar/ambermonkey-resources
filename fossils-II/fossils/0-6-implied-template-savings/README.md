# Implied Ion template savings

How much compilation and lower-tier time an Ion template cache could save
in Speedometer 3, under generous assumptions: the cache is infinite, an
oracle dispatches every script to a template that serves it for free, and a
template runs as fast as the code it replaces. The template model,
the events and the simulation are described in `js/src/jit/ion-recurrence.md`
on `justin/ion-recurrence/0-6-implied-template-savings`. That branch is 0-5
without the profile and form events or reference counts (IONREC schema 13),
plus the Ion threshold and last IC stub attachment on requests.

## Variants

Each observation runs two independent launches, each profiled from startup.

- `speedometer3`: Raptor Speedometer 3 defaults, headless,
  `javascript.options.jithints` true, as shipped.
- `speedometer3-hints-off`: the same with `javascript.options.jithints`
  false, so every script waits for the default Ion threshold.

```sh
just build build-browser-release
fossil bury 0-6-implied-template-savings --project ambermonkey-oopsla --variant speedometer3
fossil bury 0-6-implied-template-savings --project ambermonkey-oopsla --variant speedometer3-hints-off
fossil analyze 0-6-implied-template-savings:speedometer3 --project ambermonkey-oopsla --last 1
```

## Capture

Every launch runs the Gecko profiler from startup (`js,cpu`, 1 ms, main and
worker threads, 1 GiB per process); profiler instrumentation is part of every
template's context, so both launches carry it. At the end of the workload a
browsertime post-script (`gather_profile.cjs`) pauses the profiler and
gathers every live process's profile into `launch-N/profile.json`, since a
shutdown profile larger than the IPC message limit is dropped. A launch
fails without a gathered profile or without a guest installation.

## Analysis

`analyze.py` runs `ion_template_savings.run` on each launch and writes
`analysis/launch-N.json`: launch 1 with an empty cache (`online`), and
launch 2 with an empty cache and with launch 1's templates cached from the
start (`recorded`). Each compilation decides when its script's lower-tier
window begins: at its first Baseline link (`baseline`) or its first call
(`first_call`), or when its previous Ion code left it.
Served there, its compilation and the window's lower-tier JS are elided;
served only by its request, its compilation is. Elided warmup is reported
unscaled and for assumed Ion speedups of 3, 5, 10 and infinity, over the
whole launch and within Speedometer's `-sync`/`-async` measures.

What JIT hints save is the difference between the variants, not part of
either. Within one variant, `hinted` and `default` split totals by whether
hints lowered a compilation's Ion threshold.

## Caveats

The profiler adds overhead and its instrumentation is compiled into every
JIT body, so absolute times are inflated against unprofiled runs. A 1 ms
interval is meaningful only in aggregate. Describing each snapshot for the
trace still costs main-thread time; its samples are dropped, but it still
delays the run.
