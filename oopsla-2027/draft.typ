

= Draft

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


