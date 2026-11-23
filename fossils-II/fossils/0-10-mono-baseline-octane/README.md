# Monomorphic Baseline on Octane

Whether Baseline code that calls copies of each IC op's single stub, and
continues in the Baseline Interpreter when one fails, beats Baseline code with
IC chains, in the Octane benchmarks of `0-9-ic-regions-octane` (Typescript,
CodeLoad, RayTrace, EarleyBoyer, Splay, DeltaBlue) on the release shell
(`mono-baseline`), with Ion off so that Baseline code carries the whole run.

## Variants

All variants pass `--no-ion --disable-jithints` and run each benchmark's
`run-NAME.js` in its own shell process, one Octane run per observation. JIT
hints are off because the eager Baseline hint compiles scripts before the
Baseline Interpreter has attached stubs, which leaves them without
monomorphic code, and the megamorphic hint makes ICs polymorphic early.

- `baseline`: Baseline Interpreter and Baseline Compiler, IC chains.
- `mono`: as `baseline`, with `--baseline-mono`. Scripts whose IC ops each
  have at most one stub when Baseline compiles them call copies of those
  stubs; the first failure sends the script back to the Baseline Interpreter
  until it is compiled with IC chains.

## Running

```sh
just build build-shell-release
fossil bury 0-10-mono-baseline-octane --project ambermonkey-oopsla --variant baseline,mono
```

`analyze.py` reports the score (the geometric mean of the benchmark scores)
and each benchmark's score.
