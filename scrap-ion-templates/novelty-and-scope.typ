#set document(title: "Novelty and paper projections")
#set text(size: 10.5pt)
#set page(margin: 22mm, numbering: "1")
#set par(justify: true)

= Novelty and paper projections
Research assessment, 2 November 2026. A hypothesis and evaluation plan, not a claim of established novelty or demonstrated speedup.

== Assessment

The promising contribution is an early, cost-sensitive selector for reusable optimized functions, using inexpensive execution history before the target has accumulated a useful local profile. Cross-run reuse, contextual specialization, speculative contextual dispatch, historical profiling, and abstention are already established ideas. The paper must demonstrate what additional information the proposed history supplies, how much earlier it supplies it, and why using it improves execution.

A defensible working thesis is: _For recurrent JavaScript functions, cheap VM history can predict profitable reuse of a guarded specialization before target-local feedback is sufficiently informative; selective dispatch exploits this lead while limiting the cost of mistakes._ Every substantive clause remains to be established. In particular, history might only encode the existing JIT policy or workload phase, and the remaining lead over good hints might be too small to matter.

The phrase “contextual dispatch” and the main formulation belong to Flückiger et al. (OOPSLA 2020) and Mehta et al. (OOPSLA 2023). See the annotated corpus in `research-corpus.typ`. This assessment follows their mechanism sections, relevant sections of Deoptless and the 2025 IR-reuse paper, primary publication records, the local notes, and the 0-7 summary. It is a targeted literature review, not an exhaustive absence-of-prior-art proof.

== Where the work sits

#table(columns: (1fr, 1.2fr, 1.4fr), inset: 6pt,
  [Prior work], [Already established], [Distinction to demonstrate],
  [Contextual dispatch, 2020], [Select specialized versions using call context.], [History predicts future suitability beyond directly checked entry properties.],
  [Reusing JIT code, 2023], [Persistent versions, speculative feedback matching, fallback, cached dispatch.], [Earlier and more profitable choices than its style of feedback matching.],
  [Highly optimized IR reuse, 2025], [Reuse prior specialization without requiring source and target profiles to match.], [Useful multi-version selection and rejection from early context.],
  [JitHints / cross-run profiles], [Prior execution guides early compilation.], [Separate savings from persisted history, avoided compilation, and better version choice.],
  [TrueJIT, 2026], [Predict compilation requests from sequences; proactively deliver code.], [Predict which specialization will pay off, including whether to defer.],
  [Deoptless, 2022], [Reduce recovery costs by staying in optimized code.], [Improve entry decisions under measured recovery costs.],
)

Mehta et al., §5, use non-speculative call context C, interpreter feedback F, and the subset D of feedback actually guarded in a compiled version. Their dispatcher caches the selected version and invalidates that cache on deoptimization or feedback changes. A fair comparison must include that efficient design, not repeatedly compare every feedback entry. Their §8.5 also observes that reuse changes subsequent feedback and repository contents. These are direct antecedents for the proposed selector and for its evaluation hazards.

The 2025 IR paper is a particularly important correction to the draft: §4.1 deliberately does not require profile equivalence, because an earlier run may have more mature feedback. Thus “previous reuse requires rebuilding the profile” is too broad. §6 explicitly discusses multi-version reuse as a possible extension. Source: #link("https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECOOP.2025.25")[Pečimúth et al., ECOOP 2025].

== Keep the prediction formulation; clarify its objects

Use distinct objects rather than enlarging F to mean everything:

- f: stable function identity.
- C: required compatibility conditions for installation and execution in this engine.
- F: observed target-local type/IC feedback.
- H: predictive history available at this decision point.
- V: compatible, available cached versions; each has installation requirements and speculative assumptions.
- a: defer or dispatch to one version in V.

This paper's C is not exactly Mehta's C: theirs includes argument/call properties, whereas the notes use C primarily for VM compatibility. State the mapping explicitly. Compatibility need not mean byte-for-byte equality of every recorded VM property; it means satisfying the actual dependencies of that version. Relocation and dependency registration remain necessary.

The predictor chooses among versions already proven eligible for guarded execution. A structural shape hash may help identify candidates; it cannot by itself authorize using a foreign shape pointer, prototype dependency, realm-specific constant, or invalid guard. Likewise, process independence requires a rebinding mechanism; it does not make realm semantics irrelevant.

Observed type-set inclusion is evidence about a prefix, not proof about future execution. Distinguish an unvisited site from a site that accepts every type. The actual assumptions used by optimized code matter more than unused differences in its source feedback. A blinded WarpSnapshot is a useful proxy, but neither equality nor disagreement automatically proves executable compatibility or incompatibility.

Specify the unit and horizon: for example, an installation decision for a function instance at its first Baseline entry, evaluated through the end of a navigation. This differs from choosing anew at every call. “Never bails out” must mean no relevant bailout within the stated horizon, with censored observations identified.

Retain the four outcomes, but define them as action outcomes:

- True dispatch: the selected version satisfies the chosen success criterion.
- False dispatch: the selected version fails that criterion, including when another candidate would have succeeded.
- True deferral: defer when no eligible candidate satisfies the criterion.
- False deferral: defer when at least one eligible candidate would satisfy it.

With multiple versions this is not quite a conventional binary confusion matrix: a wrong version can be selected on an otherwise reusable instance. Report that case separately. Publish two views: operational success (such as bailout-free execution) and economic success (positive net benefit). A late bailout may still be profitable; a bailout-free version may still cost more to load than it saves. A function that never reaches normal Ion hotness is not automatically a false dispatch.

Exclude empty eligible sets from conditional selector accuracy, but report their frequency in end-to-end coverage. Keep dispatch precision, dispatch coverage, opportunity recall, and time saved separate. Final snapshots cannot supply reliable counterfactual labels for all unchosen versions; mark such labels as proxy or unknown until validated.

== What asymmetric cost actually predicts

Take defer to mean continuing the reference JIT policy over the same horizon. In a simplified binary model, let p be the conditional probability of a successful dispatch, G the gain on success before dispatch overhead, L the loss on failure before that overhead, and c the lookup, installation, and prediction overhead. Then:

$ E[Delta] = p G - (1-p)L - c $
$ "dispatch iff" quad p > (L+c)/(G+L) $

This assumes positive G and L, fixed conditional costs, and a one-step comparison. It illustrates the economics; it is not a new decision-theoretic result. With c = 0, a loss ten times the gain requires p above 90.9%; a loss one hundred times the gain requires p above 99.0%. Consequently an unqualified “85% of oracle” says little about profitability.

The real objective is to choose the action with greatest expected net benefit given H, F, and remaining execution. Recovery loss includes frame reconstruction, time in lower tiers, recompilation, repeated failures, and possible lasting over-generalization. Installation includes relocation, validation, executable allocation, metadata, and cache effects. Off-thread compilation CPU savings are not automatically wall-clock savings. Savings in compiler time and earlier optimized execution can overlap and should not be double-counted.

Measure asymmetry rather than assume it is universal. Deoptless shows why recovery strategy changes the economics. Very short remaining lifetimes can make a missed opportunity negligible; long useful execution before a bailout can make that same dispatch beneficial. The local JitHints implementation explicitly raises its threshold after bailout invalidation, which supports a response to failure risk, but does not establish how much of the default 1500 threshold is caused by that risk.

The intellectually useful claim is therefore conditional: _where misdispatch losses dominate gains, additional early information can allow greater coverage at the same expected loss._ A conservative policy can be rational under its information. “Overly conservative” needs an empirical comparison against a policy with better information and accounted overhead.

Deferral is also temporary: waiting may acquire useful feedback. Begin with fixed decision points and a simple confidence table. Extend to sequential decisions only if the measured value of waiting justifies it. Sophisticated learning is not required for the contribution.

== What the current evidence supports

The local `fossils-II/fossils/0-7-ion-context-prediction/SUMMARY.md` reports descriptive evidence, not executed template reuse. On Speedometer, last-template prediction reports 7,734 correct and 1,390 wrong, while adding callers' tiers, callers, and hinted status reports 8,474 correct and 650 wrong. These are combined-feature results, not an isolated causal effect of caller history. On headline-hop the same addition does not change the reported 1,022/115 result. This heterogeneity is central to the next experiment.

The summary also reports a large improvement from hinted-status partitioning on unhinted Speedometer installs. Test whether the apparent signal mostly identifies different compilation regimes. Ablate hinted status alone, caller identity alone, tiers alone, and their interactions. Compare equal data and predictor budgets. Do not describe this combined result as proof of a particular hardware-like history mechanism.

There are four immediate interpretation limits:

+ “Entry” is first recorded Baseline entry, not necessarily the first semantic invocation. Calls, loop backedges, warmup counters, and milliseconds are different clocks.
+ Snapshot matching predicts what the normal JIT later produces, not necessarily what would execute successfully if attached earlier. Baseline-only traces can miss counterfactual behavior.
+ A tier-history feature is affected by deploying an eager dispatcher. Good offline prediction can disappear when the policy changes its own inputs. Test in a closed loop.
+ The summary records missing GC-era events and a pending instrumentation fix. Resolve or bound that loss before treating the traces as definitive.

The reported hint threshold is not an information-theoretic earliest safe attachment time. A cached version can have richer feedback than a fresh local compilation. Conversely, waiting until the local JIT request may still save compilation latency or resources, even if it supplies no warmup lead. That narrower saving should be measured rather than called useless.

== A credible OOPSLA scope

My recommendation is one engine, one explicit reuse boundary, a small history predictor with abstention, and a real execution path for a clearly reported subset of optimized functions. Initially use same-build, same-platform, prior local executions and fresh processes. Treat cross-origin transfer, arbitrary engine upgrades, and a general remote compilation service as separate claims requiring separate evidence.

For a systems paper claiming faster warmup, the most convincing package has three contributions:

+ An empirical result that identifies when useful predictive information arrives and separates it from local feedback and existing hints.
+ An implementable guarded reuse mechanism and a bounded-cost selector with rejection and recovery behavior.
+ End-to-end evidence that the selector improves the tradeoff among startup time, regressions, compilation resources, and cache footprint.

A full production implementation is not an acceptance prerequisite. However, a trace-only paper must claim characterization or feasibility, validate its surrogate against real execution, and offer a substantial generalizable finding. The current small corpus and future-snapshot proxy are insufficient evidence for the draft's system speedup claim. No result size guarantees acceptance. The #link("https://conf.researchr.org/track/splash-2026/oopsla-2026")[2026 OOPSLA criteria] emphasize novelty, importance, evidence, and clarity; this is guidance rather than a prediction of 2027 decisions.

Minimum useful comparisons:

- Stock JIT with normal JitHints behavior; distinguish fresh processes and in-process recurrence.
- Persisted hints across processes, to separate persistence from optimized-code reuse.
- Same cache, attachment at the usual compilation request, to isolate avoided compilation.
- Same cache, partial-feedback matching with efficient cached dispatch and fallback, following the 2023 design as closely as engine differences permit.
- Same cache, last-successful/most-frequent version with tunable deferral; add a simple stability rule.
- Same cache, history-based selection with and without a partial-feedback veto.
- An explicitly costed hindsight bound and a separate snapshot-compatibility bound; neither is a deployable baseline.

Useful workloads include repeated visits with changed inputs, shared libraries in different clients, different navigation orders, phase changes, and code-version drift. Same-workload recurrence is a legitimate deployment case, but does not prove cross-workload generalization. Split entire process launches and workload families, preserve temporal ordering, and reserve held-out sessions for the final comparison. A random split of calls from the same run invites leakage.

Measure end-to-end navigation or task latency over repeated independent launches, first-interaction latency where appropriate, compilation CPU, peak throughput, bailout/recovery costs, predictor overhead, installation cost, and memory. Publish per-workload regressions and uncertainty, not only geometric means. Separate empty-cache, prepopulated-cache, OS-cold and OS-warm conditions. Include cache construction costs or explain their amortization.

The most informative figures would show: eligible reuse opportunities; success/coverage against decision time; loss/coverage curves across confidence thresholds; a decomposition of realized savings and losses; and end-to-end performance with per-workload uncertainty. Time-weight results as well as count-weighting them. One frequent tiny function must not dominate an apparent accuracy improvement while saving little time.

== The next discriminating experiment

Freeze a small policy family and evaluate on new launches: identity-only last success, hinted status, caller identity, caller tiers/history, and combinations with a feedback veto. Use the same available templates and decision boundaries throughout. First validate candidate eligibility and the snapshot proxy on manually inspectable cases. Then execute a limited set of actual reused specializations to measure installation, successful gains, and failure losses. Use these measurements to draw a profitability frontier, with uncertainty and sensitivity to costs, before building a complex learner.

If history adds no benefit beyond hint status and last success, pursue the simpler reuse/hinting result or change the hypothesis. If a costed oracle offers little wall-clock headroom, narrow the claim to a resource benefit supported by measurements. If signal survives held-out workloads but disappears under deployment, investigate policy-dependent features before expanding the system. If cheap history improves the frontier and the improvement survives actual reuse, that is the strongest basis for the proposed paper.

== Changes needed in the eventual introduction

Replace “previous techniques all fall short” with a precise account of the missing decision capability. Replace “avoid accruing profiles altogether” with “select before a useful target-local profile is available,” if the result supports it: training and surrounding execution still supply information. Remove the unsupported FaaS lifetime assertion unless that deployment is actually evaluated. Describe the task as predicting profitable reuse, not predicting the exact compilation snapshot. Keep code portability, semantic validity, behavioral suitability, and profitability as separate obligations throughout.
