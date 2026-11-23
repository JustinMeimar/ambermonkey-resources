#set document(title: "Related-work corpus: early speculative JIT dispatch")
#set text(size: 10.5pt)
#set page(margin: 22mm, numbering: "1")

= Related-work corpus
Collected 2 November 2026. This is an annotated reading corpus, with primary-source links and local PDF copies where already available. “Sections” means relevant full-text sections inspected; “abstract” means the mechanism needs a deeper reading before making detailed comparative claims. Local filenames below refer to `corpus/`. See `novelty-and-scope.typ` for the assessment.

== Core reading, in priority order

+ *Mehta, Krynski, Gualandi, Thakur, and Vitek. Reusing Just-in-Time Compiled Code. OOPSLA 2023.*
  #link("https://janvitek.org/pubs/oopsla23.pdf")[Author PDF]; DOI 10.1145/3622839. Local: `mehta-2023-reusing-jit.pdf`. Sections inspected: 2, 5–6, 8.4–8.6. Closest predecessor: persistent specialized versions, feedback-based speculative dispatch, cached target, fallback, offline curation. Compare time of decision and profitability, not just availability of a repository. Its D records assumptions actually used in guards, rather than every observed feedback detail.

+ *Flückiger, Chari, Yee, Ječmen, Hain, and Vitek. Contextual Dispatch for Function Specialization. OOPSLA 2020.*
  #link("https://www.o1o.ch/about/assets/cd.pdf")[Author PDF]; DOI 10.1145/3428288. Local: `fluckiger-2020-contextual-dispatch.pdf`. Sections inspected: introduction, related work, mechanism passages. Establishes specialization and dispatch by context. The useful distinction is checked call properties versus early predictors of future speculative success. “Fulicker” in the notes refers to Flückiger.

+ *Pečimúth, Leopoldseder, and Tůma. Reusing Highly Optimized IR in Dynamic Compilation. ECOOP 2025.*
  #link("https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECOOP.2025.25")[Paper and metadata]. Local: `pecimuth-2025-optimized-ir.pdf`. Sections inspected: 4.1, 4.3, related work. Traces compiler-interface calls, validates dependencies and relocates references during replay. Does not demand equality of source and target profiles. The multi-version opportunity is explicitly acknowledged. Essential to avoid overstating the novelty of early reuse of mature specialization.

+ *Flückiger, Ječmen, Krynski, and Vitek. Deoptless: Speculation with Dispatched On-Stack Replacement and Specialized Continuations. PLDI 2022.*
  #link("https://janvitek.org/pubs/pldi22.pdf")[Author PDF]; DOI 10.1145/3519939.3523729. Local: `fluckiger-2022-deoptless.pdf`. Relevant sections inspected. Recovers through optimized continuations. Establishes that the failure penalty depends on recovery architecture; motivates measuring lower-tier execution and lasting code-quality loss as well as the immediate bailout.

+ *Krynski, Štěpánek, Říha, Křikava, and Vitek. Reducing Feedback Pollution. VMIL 2024.*
  #link("https://www.d3s.mff.cuni.cz/publications/krynski_reducing_2024/")[Primary record]; DOI 10.1145/3689490.3690404. Abstract inspected. Important nearby work on imprecise accumulated feedback. Read the full mechanism before claiming that contextual separation of profiles is new or before equating a merged profile with the desired specialization.

+ *Khordadi et al. TrueJIT: Learning and Prediction of Compilation Sequences in a Centralized JIT Compiler. MPLR 2026.*
  #link("https://2026.ecoop.org/details/mplr-2026-papers/4/TrueJIT-Learning-and-Prediction-of-Compilation-Sequences-in-a-Centralized-JIT-Compi")[Conference abstract]; #link("https://github.com/khordadi/truejit")[Author artifact]. Abstract inspected. Predicts compilation request sequences with an LSTM in a distributed WebAssembly runtime. Distinguish predicting demand/delivery from predicting the suitability of a guarded specialization. Venue is MPLR, not MLPR. The #link("https://uksystems.org/workshop/2025/pdfs/paper5.pdf")[2025 workshop version] is a precursor, not a separate independent technique.

== Reuse and historical information

+ *Pečimúth, Leopoldseder, and Tůma. An Analysis of Compiled Code Reusability in Dynamic Compilation. VMIL 2024.*
  #link("https://d3s.mff.cuni.cz/files/publications/pecimuth_analysis_2024.pdf")[PDF]; DOI 10.1145/3689490.3690406. Local: `pecimuth-2024-reusability.pdf`. Abstract and reusability discussion inspected. Catalogues portability obstacles and examines deferring VM-specific optimization. Read together with the stronger 2025 follow-up, not as the state of the art by itself.

+ *Xu, Cooper, Brock, Zhang, and Ye. ShareJIT: JIT Code Cache Sharing across Processes and Its Practical Implementation. OOPSLA 2018.*
  #link("https://arxiv.org/abs/1810.09555")[Author preprint]. Local: `xu-2018-sharejit.pdf`. Abstract inspected. ART implementation illustrates the tradeoff between specialization and shareability. It supplies a reuse baseline in the literature, not evidence that prediction or version selection has already been solved.

+ *Choi, Shull, and Torrellas. Reusable Inline Caching for JavaScript Performance. PLDI 2019.*
  #link("https://iacoma.cs.uiuc.edu/iacoma-papers/pldi19_2.pdf")[Author PDF]; DOI 10.1145/3314221.3314587. Local: `choi-2019-reusable-ic.pdf`. Abstract inspected. Reuses context-independent IC information in V8. Relevant both as a JavaScript predecessor and as a possible alternative source of earlier feedback; distinguish IC reuse from dispatch to a whole optimized body.

+ *Arnold, Welc, and Rajan. Improving Virtual Machine Performance Using a Cross-Run Profile Repository. OOPSLA 2005.*
  #link("https://groups.csail.mit.edu/cag/crg/papers/arnold05crossrun.pdf")[PDF]. Abstract inspected. Historical profiles guide selective optimization in J9. A central antecedent for cross-run learning and a reason to include persisted hints/profiles as a comparison.

+ *Khrabrov, Pirvu, Sundaresan, and de Lara. JITServer: Disaggregated Caching JIT Compiler for the JVM in the Cloud. USENIX ATC 2022.*
  #link("https://sysweb.cs.toronto.edu/publications/405/get?file=%2Fpublication_files%2F0000%2F0379%2Fatc22-khrabrov.pdf")[Author-hosted paper]. Abstract inspected. Offloading and native-code reuse address compilation resources and deployment. Separate those benefits from reduced time collecting feedback and from multi-version selection.

+ *Guckert, O’Connor, Ravindranath, Zhao, and Reddi. A Case for Persistent Caching of Compiled JavaScript Code in Mobile Web Browsers.*
  #link("https://zoranzhao.github.io/docs/browser_2013.pdf")[Author-hosted manuscript]. Abstract and introduction inspected. This identifies the previously unnamed link in `related-work.typ`. It studies a Firefox persistent-cache opportunity. The filename suggests 2013; publication venue/status was not verified, so cite as a manuscript until checked. Its estimates should not be treated as modern-browser measurements.

== Decision theory, policy, and measurement

+ *Kulkarni. JIT Compilation Policy for Modern Machines. OOPSLA 2011.*
  #link("https://ittc.ku.edu/~kulkarni/CARS/papers/oopsla11.pdf")[Author PDF]. Local: `kulkarni-2011-policy.pdf`. Abstract and introduction inspected. Compilation aggressiveness depends on cores, concurrent compiler capacity, and scheduling. Necessary counterweight to an explanation of all conservative thresholds in terms of deoptimization alone.

+ *Geifman and El-Yaniv. SelectiveNet: A Deep Neural Network with an Integrated Reject Option. ICML 2019.*
  #link("https://proceedings.mlr.press/v97/geifman19a/geifman19a.pdf")[Proceedings PDF]. Abstract and introduction inspected. Use the selective-prediction vocabulary and risk/coverage perspective. Neither abstention nor cost-sensitive acceptance is a new contribution here; this citation does not imply a neural network is needed or that its statistical guarantees transfer to changing VM workloads.

+ *Barrett, Bolz-Tereick, Killick, Mount, and Tratt. Virtual Machine Warmup Blows Hot and Cold. OOPSLA 2017.*
  #link("https://soft-dev.org/pubs/html/barrett_bolz-tereick_killick_mount_tratt__virtual_machine_warmup_blows_hot_and_cold_v6/")[Author full text]; DOI 10.1145/3133876. Abstract inspected. Warmup need not be a smooth transition to stable peak performance. Supports measuring complete trajectories and independent processes rather than discarding a fixed prefix.

+ *Flückiger, Scherer, Yee, Goel, Ahmed, and Vitek. Correctness of Speculative Optimizations with Dynamic Deoptimization. POPL 2018.*
  #link("https://arxiv.org/abs/1711.03050")[Author preprint]; DOI 10.1145/3158137. Abstract inspected. Formal foundation for separating guarded assumptions from profitability predictions. A reused body needs correct guards, dependencies, and state recovery regardless of the predictor's accuracy.

== Implementation evidence and next reading

The inspected local SpiderMonkey files are `js/src/jit/JitHints.h`, `JitHints.cpp`, and `JitOptions.cpp` under `/home/justin/spidermonkey/firefox`. JitHints describes an in-process history cache; Ion thresholds start from the last IC attachment counter with adjustments and increase on bailout invalidation. This is implementation evidence from the local checkout, not a claim about every Firefox release. The 0-7 summary is preliminary internal evidence and should not substitute for rerunning or auditing measurements.

Additional citation leads, not yet mechanism-reviewed: Ottoni and Liu, _HHVM Jump-Start_ (CGO 2021, DOI 10.1109/CGO51591.2021.9370314); Reddi et al., _Persistent Code Caching_ (CGO 2007); SELF customization and polymorphic inline caches; basic-block versioning; and context-sensitive profile splitting. The first two appear in Mehta et al.'s references. These broaden the history of reuse and specialization but should not dilute the direct comparison to the 2023 dispatcher.

Recent follow-up lead: #link("https://era.ed.ac.uk/items/b6e0ee7e-096a-44b5-9a55-b8cb20ba618b")[Amir Khordadi's 2026 thesis, When, Where, and How to Compile]. Its abstract covers predictive centralized compilation and constrained hybrid policies. Review it before claiming broad novelty for predictive, deployment-aware JIT decisions.
