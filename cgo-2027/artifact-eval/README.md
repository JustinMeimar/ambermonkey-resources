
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

=== Results

Results are written to /results inside the container, mounted to ./results
beside reproduce.sh on the host. Each run creates a run-YYYYMMDD-HHMMSS
directory containing:

  artifacts/<experiment>/  Paper figures and numeric summaries
  status.json              Pass/fail and duration for each step
  logs/                    Full output of each step
  records/                 Raw benchmark observations

=== Experiments

Experiment                          n  Description
7-1-corpus-coverage                 3  Held-out corpus coverage
7-2-ambermonkey-perf-s3            10  Speedometer 3 performance
7-2-ambermonkey-perf-octane        10  Octane 2 performance
7-2-oracle-corpus                  10  Oracle-corpus performance
7-3-v8-jitless-comparison          10  Performance vs V8 jitless
7-4-artifact-installation-cost     10  Artifact installation cost
7-4-artifact-installation-startup  30  JetStream 3 startup latency
7-5-indirection-overhead           50  Indirection microbenchmarks
7-5-indirection-e2e-s3             10  End-to-end indirection overhead
7-6-cross-process-memory-sharing    3  Content-process memory
7-6-binary-size                     1  Browser, library, and image size

Not included:

- 7-1 `octane2`: the packaged jsshell has no AOT coverage dump.
- 7-3 `octane-v8-*`: they need d8, which is not part of this artifact. Because
  the 7-3 figures require every variant, 7-3 produces per-variant analyses but
  not its combined figure.

