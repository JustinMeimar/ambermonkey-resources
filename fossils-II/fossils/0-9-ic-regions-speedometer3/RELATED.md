# Related work: IC Region Versioning

IC Region Versioning places one IC site at the head of a straight-line run of
IC ops (property/element get/set, arithmetic, compare) and frame-local ops
inside a single basic block. Each stub attached there is a version of the whole
region, spliced from the CacheIR of the most-entered stub at each constituent
per-op IC. Values flow in registers, guards are deduplicated and hoisted to
entry, pre-effect guard failures fall through to the next version, post-effect
failures side exit by materialising the expression stack and resuming per-op
code. It runs in SpiderMonkey Baseline with Ion off. The nearest prior work
sits at the intersection of basic block versioning (multiple specialised
copies of a block, chained on guard failure), polymorphic inline caching
(a chain of type-specialised stubs per site), and superinstructions (fusing
adjacent bytecodes). What prior work does not appear to do is build those
block versions by composing already-attached IC stubs, inside a
non-optimising tier, without a separate IR or optimiser.

Entries marked [unverified] were not confirmed against a primary source in
this pass.

## Basic block versioning and tracelets

- **Chevalier-Boisvert and Feeley, "Simple and Effective Type Check Removal
  through Lazy Basic Block Versioning", ECOOP 2015, LIPIcs 37:101-123.**
  https://doi.org/10.4230/LIPIcs.ECOOP.2015.101 (arXiv 1411.0352). Lazily
  clones basic blocks per incoming type context in the Higgs JS JIT, removing
  71% of type tests on average, with a per-block version cap and a generic
  fallback. Regions share the lazy, capped, versioned-block shape, but
  versions here are keyed by IC stub combinations rather than a type
  context, are compiled from CacheIR rather than from bytecode, and do not
  propagate context across block boundaries.
- **Chevalier-Boisvert and Feeley, "Extending Basic Block Versioning with
  Typed Object Shapes", arXiv 1507.02437, 2015.**
  https://arxiv.org/abs/1507.02437. Venue [unverified]. Adds shape
  propagation to BBV so repeated shape checks in inline caches are removed
  (48% of type tests, 25% time on 26 benchmarks). The closest published
  account of cross-IC shape-guard deduplication; it works in a JIT that
  owns the whole block's codegen, whereas regions deduplicate across
  independently generated CacheIR stubs.
- **Chevalier-Boisvert and Feeley, "Interprocedural Type Specialization of
  JavaScript Programs Without Type Analysis", ECOOP 2016.**
  https://arxiv.org/abs/1511.02956. Extends BBV across calls. Out of scope
  for regions, which stop at block and call boundaries.
- **Chevalier-Boisvert et al., "YJIT: A Basic Block Versioning JIT Compiler
  for CRuby", VMIL 2021** (https://doi.org/10.1145/3486606.3486781) and
  **"Evaluating YJIT's Performance in a Production Context: A Pragmatic
  Approach", MPLR 2023** (https://doi.org/10.1145/3617651.3622982). LBBV
  as the single JIT tier of a production VM; versions are capped and fall
  back to a generic version, and guards side exit to the interpreter.
  YJIT is the strongest precedent for "versioned blocks as the only JIT,
  no optimiser above it", the same regime regions are evaluated in. YJIT
  generates versions directly from bytecode; it has no separate IC stubs to
  splice.
- **Melançon, Feeley and Serrano, "Static Basic Block Versioning", ECOOP
  2024, LIPIcs 313:28.** https://doi.org/10.4230/LIPIcs.ECOOP.2024.28.
  BBV ahead of time without profiling. Relevant mainly for the convergence
  and version-explosion discussion that motivates a fixed version cap.
- **Adams et al., "The HipHop Virtual Machine", OOPSLA 2014.**
  https://doi.org/10.1145/2660193.2660199. HHVM's original JIT compiled
  tracelets: roughly one basic block specialised to its input types, with
  type guards at entry and a chain of retranslations tried in order on
  guard failure. This is structurally the closest neighbour: block-sized
  unit, entry guards, fall-through to the next translation. Differences:
  tracelets are compiled from bytecode by a type-specialising JIT, not
  composed from IC stubs, and the existence of a per-key translation limit
  with interpreter fallback is [unverified] from the paper text.
- **Ottoni, "HHVM JIT: A Profile-Guided, Region-Based Compiler for PHP and
  Hack", PLDI 2018.** https://doi.org/10.1145/3192366.3192374. Replaces
  tracelets with profiled multi-block regions because per-tracelet
  compilation could not remove redundancy across tracelets. A cautionary
  data point and a natural next step for regions; it uses a full optimising
  IR, which regions deliberately avoid.

## Inline caches, customization, splitting

- **Hölzle, Chambers and Ungar, "Optimizing Dynamically-Typed
  Object-Oriented Languages With Polymorphic Inline Caches", ECOOP 1991,
  LNCS 512:21-38.** https://doi.org/10.1007/BFb0057013. Introduces PICs:
  a per-site chain of type-specialised cases, with megamorphic fallback,
  and uses them as type feedback. A region version is a PIC entry whose
  case covers several ops; the 4-version cap plus give-up stub is the PIC
  megamorphic policy lifted to region granularity.
- **Chambers and Ungar, "Customization: Optimizing Compiler Technology for
  SELF", PLDI 1989** [venue from memory, unverified], and **"Iterative
  Type Analysis and Extended Message Splitting", PLDI 1990, pp. 150-164.**
  Splitting duplicates code after a type test so downstream sends see a
  known type, and hoists type tests out of loops. Region guard hoisting and
  deduplication is splitting restricted to one block, decided by which
  stubs were attached rather than by type analysis.
- **de Mooij, Gaudet, Ireland, Henderson and Amaral, "CacheIR: The Benefits
  of a Structured Representation for Inline Caches", MPLR 2023.**
  https://doi.org/10.1145/3617651.3622979. Describes CacheIR, the
  per-op stub IR, and WarpBuilder, which transpiles attached CacheIR into
  MIR for Ion. Regions are the Baseline-tier analogue of Warp's
  transpilation: they reuse the same CacheIR as a specification but
  compose it into Baseline stubs instead of MIR, with no optimising JIT.
  Background: de Mooij, "CacheIR: A new approach to Inline Caching in
  Firefox" (2017), https://jandemooij.nl/blog/cacheir/; "Warp: Improved JS
  performance in Firefox 83" (Mozilla Hacks, 2020) [URL unverified].

## Quickening and superinstructions

- **Brunthaler, "Inline Caching Meets Quickening", ECOOP 2010, LNCS
  6183:429-451.** https://doi.org/10.1007/978-3-642-14107-2_21.
  Implements inline caching in a pure interpreter by rewriting instructions
  into type-specialised variants. Like regions, it specialises without a
  compiler tier; it stays per-instruction and does not fuse.
- **Ertl and Gregg, "Optimizing Indirect Branch Prediction Accuracy in
  Virtual Machine Interpreters", PLDI 2003; Casey, Ertl and Gregg, TOPLAS
  29(6), 2007.** https://doi.org/10.1145/1286821.1286828. Superinstructions
  and instruction replication to reduce dispatch mispredictions (up to
  3.17x). Regions are dynamic, type-specialised superinstructions whose
  operands live in registers; the classic work fuses statically chosen
  sequences and does not specialise on types.
- **Proebsting, "Optimizing an ANSI C Interpreter with Superoperators",
  POPL 1995** [unverified details]. Origin of automatically chosen fused
  operators.
- **Williams, McCandless and Gregg, "Dynamic Interpretation for Dynamic
  Scripting Languages", CGO 2010, pp. 278-287.**
  https://doi.org/10.1145/1772954.1772993. A Lua interpreter that runs a
  type-specialised flow graph of virtual instructions built at runtime.
  Close in spirit (type-specialised multi-instruction units without a
  native JIT); no inline cache composition or side exit model.

## Tracing JITs, guards, side exits

- **Gal et al., "Trace-based Just-in-Time Type Specialization for Dynamic
  Languages", PLDI 2009.** https://doi.org/10.1145/1542476.1542528 [DOI
  from memory]. TraceMonkey records type-specialised loop traces with
  guards and side exits that restore interpreter state. Regions borrow the
  side exit idea (write back the expression stack, resume at the failing
  op's pc) but use per-block units, not loop traces, and need no recorder.
- **Bolz, Cuni, Fijałkowski and Rigo, "Tracing the Meta-Level: PyPy's
  Tracing JIT Compiler", ICOOOLPS 2009** [unverified]; **Ardö, Bolz and
  Fijałkowski, "Loop-Aware Optimizations in PyPy's Tracing JIT", DLS 2012,
  pp. 63-72** (https://doi.org/10.1145/2384577.2384586). PyPy's trace
  optimiser removes redundant guards along a trace and attaches bridges to
  hot failing guards. Region guard dedup is the same forward redundancy
  removal on a much shorter linear unit; region versions play the role
  bridges play, but are re-entered from the head, not from the failing
  guard.
- **LuaJIT (Pall).** Side traces from hot exits and trace-level guard
  elimination are documented in mailing list posts and source only; no
  peer-reviewed paper.

## Tiered engines and node specialisation

- **V8 Sparkplug (2021)** https://v8.dev/blog/sparkplug and **Maglev
  (2023)** https://v8.dev/blog/maglev. Sparkplug is a per-bytecode
  baseline compiler with per-op ICs, the same starting point as SM
  Baseline. Maglev is a mid-tier SSA compiler that consumes IC feedback and
  deopts. Regions target the gap between them without an SSA IR.
- **JavaScriptCore DFG/FTL OSR exit.** Pizlo, "Speculation in
  JavaScriptCore", WebKit blog, 2020, https://webkit.org/blog/10308/.
  Describes speculation with OSR exit back to baseline/LLInt. Region side
  exits are a minimal OSR exit (stack writeback at a bytecode boundary)
  inside one block. JSC Baseline also has polymorphic access stubs per op,
  not across ops.
- **Würthinger et al., "Self-Optimizing AST Interpreters", DLS 2012,
  pp. 73-82.** https://doi.org/10.1145/2384577.2384587. Truffle nodes
  rewrite themselves into specialised forms and deoptimise on failure.
  Regions resemble specialising a subtree as a unit; Truffle specialises
  nodes individually and leaves fusion to partial evaluation in Graal.
- **Xu and Kjolstad, "Deegen: A JIT-Capable VM Generator for Dynamic
  Languages", arXiv 2411.11469, 2024.** https://arxiv.org/abs/2411.11469.
  Generates interpreter and baseline JIT with ICs from C++ bytecode
  semantics (LuaJIT Remake). The author notes baseline ICs only affect one
  bytecode; regions are a direct attempt to remove that limitation.
- **CPython: Shannon, PEP 659 "Specializing Adaptive Interpreter" (3.11)**
  https://peps.python.org/pep-0659/ and **Bucher, PEP 744 "JIT
  Compilation" (3.13)** https://peps.python.org/pep-0744/. PEP 659 is
  per-instruction quickening with inline caches. The 3.13 tier 2 projects
  superblocks of micro-ops from hot code, runs a guard/type optimiser over
  them, and lowers them by copy-and-patch with exits back to tier 1. Tier 2
  superblocks are the closest mainstream analogue to a region version
  (linear, multi-op, guard-optimised, exit to per-op code), but they are
  built from specialised micro-op definitions, not from attached stubs, and
  the guard optimiser details are [unverified] beyond PEP 744 and the
  CPython sources.

## Explicit IC fusion

No peer-reviewed work was found that fuses already-attached inline cache
stubs across bytecodes into a single stub, or that deduplicates guards
across separately generated IC stubs inside a baseline tier. Searches for
"IC fusion", "IC chaining", "stub combination" and superinstruction-aware
ICs turned up only engine-internal discussion. This absence should be
rechecked before submission (VMIL, MPLR, DLS 2022-2026 proceedings).

## Closest neighbours and what is new here

- **HHVM tracelets** share the unit (one block), entry guards and
  fall-through chain of versions. New here: versions are composed from
  existing per-op IC stubs, so no type-specialising JIT front-end is
  needed, and the per-op tier remains the side exit target.
- **Lazy BBV / YJIT** share lazy, capped block versioning in a
  non-optimising tier. New here: the version key is a vector of observed
  stubs rather than a type context, and specialisation knowledge comes for
  free from IC attachment.
- **BBV with typed shapes** removes redundant shape checks across ICs.
  New here: dedup across independently produced CacheIR, with explicit
  handling of heap and shape invalidation by effectful ops in between.
- **CPython 3.13 superblocks and tracing JITs** share multi-op units with
  guard optimisation and exits to per-op code. New here: the
  pre-effect/post-effect split, where early failures fall through to
  another version (polymorphism without exiting) and only later failures
  side exit.
- **Warp** consumes the same attached CacheIR, but for an optimising
  tier. New here: CacheIR composition as a Baseline-tier mechanism,
  evaluated with Ion disabled.
