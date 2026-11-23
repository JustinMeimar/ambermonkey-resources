# Guarded IC dispatch on Speedometer 3

Whether guarding the common stubs of each op's IC call recovers the cost of
the indirect jump through the stub, in Speedometer 3 on the release AOT
browser (`justin/ambermonkey-ic-devirtualization`). Each Baseline
Interpreter and Baseline IC call goes to its op's dispatch, which compares
the stub's code with up to four guarded stub bodies in the image and jumps
directly on a match, or through the stub otherwise.

## Variants

All variants run the full tier stack, Ion included, headless, one launch per
observation.

- `runtime`: no image; the interpreter and every stub are generated at
  runtime.
- `aot-0`: the image, with every IC call indirect.
- `aot-1`, `aot-2`: the image, guarding each op's one or two most common
  stub bodies.
- `aot-d`: the image, guarding the fewest bodies that cover 80% of the
  op's profiled calls, at most four.
- `aot-d-max-8`, `aot-d-max-16`: as `aot-d`, but at most eight or sixteen.
- `aot-N-site`: as `aot-N`, but each Baseline IC site emits a private copy
  of its op's dispatch, so its guards keep their own branch history. The
  Baseline Interpreter's dispatch is still shared.

The image holds the Baseline Interpreter, the IC stubs and the dispatches
only, and is the same binary in every `aot-*` variant. Baseline functions
are compiled at runtime (`useAOTBaseline` is off, so they never probe the
image) and call the image's dispatches.

## Preparing the browser

Guards come from one profile of Speedometer 3 itself. One recording launch
captures the interpreter and each dispatch under every IC dispatch
configuration, so all variants share the same image. The recording also
captures Baseline functions; they are left out of the image.

```sh
just build build-browser-release-aot
./prepare.py profile /tmp/sp3-ic-profile
python3 js/src/jit/aot/SelectAOTICDispatch.py aggregate /tmp/sp3-ic-profile \
    -o js/src/jit/aot/ICDispatchProfile.tsv
just build build-browser-release-aot
./prepare.py record /tmp/sp3-corpus
mkdir /tmp/sp3-corpus-ic
find /tmp/sp3-corpus -maxdepth 1 -type f ! -name 'blfun-*' -exec ln {} /tmp/sp3-corpus-ic/ \;
MOZCONFIG=../ambermonkey/mozconfigs/browser-release-aot.mozconfig \
    ./mach ambermonkey pack --corpus /tmp/sp3-corpus-ic
just build build-browser-release-aot
```

Relink with `just build`, not `mach ambermonkey build-image`: the latter runs
under a different mach virtualenv, whose `PATH` lands in `autoconf.mk` and
forces a full rebuild.

The profile and recording launches disable the content sandbox so that
content processes can write to `/tmp`; measured launches keep it.

Every launch sets `javascript.options.spectre.disable_for_isolated_content`
to false. Isolated content otherwise turns the Spectre mitigations off after
the JIT runtime starts, which changes the identity of every IC stub; the
Baseline Interpreter, loaded at startup, would keep guards naming stubs that
content never attaches. With the mitigations on throughout, one IC context
serves every process and every guard can hit. Absolute scores are therefore
below those of a shipping configuration, in every variant alike.

## Running

```sh
fossil bury 0-8-ic-dispatch --project ambermonkey-oopsla --variant runtime
fossil bury 0-8-ic-dispatch --project ambermonkey-oopsla --variant aot-0
...
```

`analyze.py` reports the score, the total and each workload's total.

Each launch writes its raptor log and Perfherder data under
`oopsla-2027/artifacts/0-8-ic-dispatch/runs/`.

## Results

Records of 2026-11-13, 12 launches each, browser built from
`justin/ambermonkey-ic-devirtualization` at `34ed886fc334`. Only `aot-0`,
`aot-d` and `aot-d-site` have records.

| variant      | score        | vs `aot-0` |
|--------------|--------------|------------|
| `aot-0`      | 12.36 ± 0.21 |            |
| `aot-d`      | 12.47 ± 0.04 | +0.8%      |
| `aot-d-site` | 12.07 ± 0.05 | -2.4%      |

The first `aot-0` launch scored 11.72; without it `aot-0` is 12.42 and
`aot-d` is +0.4%. The largest per-workload differences of `aot-d` are
TodoMVC-React-Redux (-6.4%), TodoMVC-Angular-Complex-DOM (-4.3%) and
TodoMVC-React-Complex-DOM (-3.9%); `aot-d-site` is slower on the same
workloads and TodoMVC-Vue, by 4.6% to 7.8%.

## Caveats

The profile is in-sample: the guards were selected on the workload being
measured.
