

// Draft


= Abstract

// This is mostly nonsense, but has some structure at least.

The utility of optimzied JIT code reuse is limited by the variability of
type profiles across recurring functions. Eagerly associating a pre-copmiled
version of a function, however, poses to expedite the costly warmup phase
that JIT compiled dynamic language run-times face when created anew. The
problem is predictive in nature, and involves associating a freshly
encountered function with one of several specialized versions from
cross-runtime cache. Using the cache effectively necessitates that (1)
lookups occur quickly to realize the maximum degree of warmup elision; (2)
lookups are not regretful, as occurs when the live type profile diverges
from the templates, and an expesnive de-optimziation occurs; and (3) that
lookups defer

Previous techniques all fall short in some manner. Many techniques are not
specualitve, and require accuring the type profile to be used as a key,
missing the opportunity to expedite JIT warmup. Speculaitve techniques
attempt to match partially accrued type profiles. But even partial profiles
requires warmup, and can optimistically bind to an over-specialized version,
leading to de-optimization.

We find an elegent solution to the contextual-dispatch problem which avoids
accuring type profiles alltogether. Inspired by hardware predictors which
extract predictive signal from cheap-to-query architectural state, we
observe homologous structures in a VM which effectively disambiguates
selecting from mutliple compiled versions at run-time. Our methods reduce
warmup by [KEY METRIC] for

= Introduction

Dynamic languages push JIT compilation architectures to allocate compilation
resources judiciously. Instrumentation informs the boundaries around which
optimized compilation is expected to ammortize its cost. Common metrics
include a function becoming sufficiently hot, or a type profile
regularizing. Determining whether a function should be compiled, and
under what optimization level, innevitably requires warmup.

The consequences of this conservative JIT architecture are apparent for
short-lived, server-side workloads, such as Function-as-a-Service, where
workloads typically run for a hundred seconds or less [CITE]. Additionally,
since runtimes are often isolated for security, both in the cloud and on
clients browsers, the limited assumptions which can be made ex-nihilo in a
exasberate warmup.

Browser workloads suggest there exists large proportions of predictable
re-compilations performed redundantly across isolated runtimes. Moreover,
the preceeding warmup requried to signal the compilation also recurrs, 
to the determent of startup.

It is for this reason that cross-runtime JIT code ruse has been a popular
area of study. Java's static images [CITE] and other ahead-of-time
techniques help expidite warmup, pushing programs executed in VMs closer
towards the performance of their native-targeted counter-parts.

A JavaScript engines use with a browser, however, faces a unique constraint.
By executing arbitrary scripts at run-time, directed by a clients live
browsing decisions, a JavaScript engine can not anticpate and fix an AOT
workload which generalizes broadly. Prior work has shown that carefully
designed Inline Cache stubs form a limited, and therefore AOT ammenible, set
of JIT compiled code. But for JIT tiers more directly translated from guest
code, cross-origin recurrence diminishes.


While polymorphic in theory, functions are often
monomorphic in practice. Moreover

- Improvements to JIT compilation techniques throughout its history have
  exploited 80/20 rules.

== Problem Formulation


== Related Works


- [ ] Contextual Dispatch for Function Specialization (https://www.o1o.ch/about/assets/cd.pdf): Separates function behaviors into specialized versions selected using the dynamic calling context.

- [ ] Reusing Just-in-Time Compiled Code (https://janvitek.org/pubs/oopsla23.pdf): Reuses persistent optimized functions through speculative contextual dispatch and an offline-curated repository.

- [ ] Reusing Highly Optimized IR in Dynamic Compilation (https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECOOP.2025.25): Reuses optimized IR by replaying compiler-interface operations to validate dependencies and relocate runtime references.

- [ ] Deoptless: Speculation with Dispatched On-Stack Replacement and Specialized Continuations (https://janvitek.org/pubs/pldi22.pdf): Handles failed speculation through specialized optimized continuations to avoid falling back to slower execution tiers.

- [ ] Reducing Feedback Pollution (https://www.d3s.mff.cuni.cz/publications/krynski_reducing_2024/): Studies loss of precision in accumulated feedback and prototypes a mechanism to reduce it.

- [ ] TrueJIT: Learning and Prediction of Compilation Sequences in a Centralized JIT Compiler (https://2026.ecoop.org/details/mplr-2026-papers/4/TrueJIT-Learning-and-Prediction-of-Compilation-Sequences-in-a-Centralized-JIT-Compi): Predicts compilation requests using an LSTM to compile and deliver WebAssembly native code before clients request it.

- [ ] An Analysis of Compiled Code Reusability in Dynamic Compilation (https://d3s.mff.cuni.cz/files/publications/pecimuth_analysis_2024.pdf): Analyzes obstacles to reuse and evaluates deferring VM-specific optimizations.

- [ ] ShareJIT: JIT Code Cache Sharing across Processes and Its Practical Implementation (https://arxiv.org/abs/1810.09555): Shares compiled code across Android processes while trading some specialization for greater shareability.

- [ ] Reusable Inline Caching for JavaScript Performance (https://iacoma.cs.uiuc.edu/iacoma-papers/pldi19_2.pdf): Reuses context-independent inline-cache information across executions to improve JavaScript startup.

- [ ] Improving Virtual Machine Performance Using a Cross-Run Profile Repository (https://groups.csail.mit.edu/cag/crg/papers/arnold05crossrun.pdf): Uses profiles from earlier executions to guide selective optimization in subsequent JVM runs.

- [ ] JITServer: Disaggregated Caching JIT Compiler for the JVM in the Cloud (https://sysweb.cs.toronto.edu/publications/405/get?file=%2Fpublication_files%2F0000%2F0379%2Fatc22-khrabrov.pdf): Offloads compilation and caches native code for reuse across JVM instances.

- [ ] JIT Compilation Policy for Modern Machines (https://ittc.ku.edu/~kulkarni/CARS/papers/oopsla11.pdf): Examines how compiler concurrency, hardware resources, and scheduling affect profitable compilation aggressiveness.

- [ ] SelectiveNet: A Deep Neural Network with an Integrated Reject Option (https://proceedings.mlr.press/v97/geifman19a/geifman19a.pdf): Jointly learns prediction and abstention to improve the tradeoff between error and coverage.

- [ ] Virtual Machine Warmup Blows Hot and Cold (https://soft-dev.org/pubs/html/barrett_bolz-tereick_killick_mount_tratt__virtual_machine_warmup_blows_hot_and_cold_v6/): Demonstrates irregular VM warmup behavior and develops statistical methods for identifying performance regimes.

- [ ] Correctness of Speculative Optimizations with Dynamic Deoptimization (https://arxiv.org/abs/1711.03050): Formalizes speculative optimizations and the state reconstruction needed for correct deoptimization.


- [ ] A Case for Persistent Caching of Compiled JavaScript Code in Mobile Web Browsers (https://zoranzhao.github.io/docs/browser_2013.pdf): Investigates potential compilation and energy savings from persistent Firefox code caching; its publication status remains unverified.


