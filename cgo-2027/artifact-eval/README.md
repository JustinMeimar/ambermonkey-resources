
Hello, thank you for evaluating the AmberMonkey artifacts for CGO 2027.


=== Requirements

- x86-64 Linux with Docker, ~40 GB free disk.

- A CPU with AVX2 and BMI2 (Intel Haswell 2013 or later, any AMD Zen). The
  prebuilt AOT images contain these instructions, so low-power chips such as
  Intel Celeron/Atom (e.g. N5095) crash with SIGILL. In a VM, set the CPU
  type to `host`. `scripts/run.py` checks this and exits early on an
  unsupported CPU.

- For `7-5-indirection-overhead`: hardware performance counters visible to
  containers (bare metal or a VM with a virtual PMU).


=== Reproducing

There is a shell script to drive all experiments. The docker image takes ~30
minutes on a mid-grade laptop to build. After that, all of the binaries and
experiments to run will be extracted.


```sh
./reproduce.sh --list                            # show experiments
./reproduce.sh                                   # run everything (~10 hours)
./reproduce.sh --only 7-2-ambermonkey-perf-s3    # one experiment (repeatable)
./reproduce.sh --only 7-6-binary-size -n 1       # quick check with 1 repetition
./reproduce.sh --resume run-YYYYMMDD-HHMMSS      # continue a run
```

The paper uses `n=10` for most experiments. A reproduction may take upwards
of ten hours. To cut the time down, or test that the harness is working,
`./reproduce.sh --n=2` takes a parameter to over-ride the default
iterations. Just note the results will be higher variance. Note that the
indirection benchmark has a default iteration of 50, so this should likely
not be cut down to one in order to save time.

=== Repository Layout

- `artifacts/<experiment>/`: contains the paper's tables and figures
- `status.json`: pass/fail and duration for every step
- `logs/`: full output of every step
- `records/`: 

## Experiments

| Experiment | Paper | Engines | n |
|---|---|---|---|
| 7-1-corpus-coverage | AOT corpus coverage on held-out workloads | AM browser (tp6) | 3 |
| 7-2-ambermonkey-perf-s3 | Speedometer 3 tier ladder | default + AM browser | 10 |
| 7-2-ambermonkey-perf-octane | Octane 2 tier ladder | AM jsshell (tp6) | 10 |
| 7-2-oracle-corpus | Speedometer 3 with oracle corpus | AM browser (oracle) | 10 |
| 7-3-v8-jitless-comparison | Retained performance vs V8 jitless | AM browsers, AM jsshell, Chromium | 10 |
| 7-4-artifact-installation-cost | Per-artifact installation cost (Talos) | AM browser | 10 |
| 7-4-artifact-installation-startup | JetStream 3 startup latency | AM browser | 30 |
| 7-5-indirection-overhead | Indirection microbenchmarks (perf counters) | 3 AM shells | 50 |
| 7-5-indirection-e2e-s3 | Indirection overhead on Speedometer 3 | AM browser (oracle) | 10 |
| 7-6-cross-process-memory-sharing | Content-process PSS/USS | default + AM browser | 3 |
| 7-6-binary-size | On-disk size of libxul, image, browser | default + AM browser | 1 |

Not included:

- 7-1 `octane2`: the packaged jsshell has no AOT coverage dump.
- 7-3 `octane-v8-*`: they need d8, which is not part of this artifact. Because
  the 7-3 figures require every variant, 7-3 produces per-variant analyses but
  not its combined figure.

