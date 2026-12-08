# preregistration

Historical pre-registered rule outcomes are distinct from the repository-wide entry verdict in `docs/VERDICT.md` (`falsified`, scoped strictly to the paper’s Table-2 headline comparison: official-code bug [identity-map LEACE] + weak baseline).

v1, recorded in the harness, is **{{verdict.v1}}**. v2, recorded in `runtime/v2/summary.json`, carries the historical pre-registered full-state-ZCA P2 rule outcome **{{verdict.v2}}** (reason: {{verdict.v2Reason}}).

The paper’s claim, as quoted in `docs/FALSIFICATION.md`:

> Sheaf H⁰ at {{protocol.k}} dimensions beats LEACE’s preserved subspace at full hidden dimension on held-out CounterFact retrieval across {{paper.nArchitectures}} architectures (mean +{{paper.meanGap}} pp; {{paper.M}}% vs. {{paper.B0}}% on GPT-2).

The reading under test is that this gap is sheaf structure rather than raw cosine being a weak metric on the full state. B3 tests that reading with train-only ZCA. It does not replace LEACE in Table 2 (the v4 runs replace the identity-map Table-2 LEACE arm with working LEACE and label-free PC removal; see `docs/VERDICT.md`). The literal Table 2 pair is the P4 check, and that check is reproduced.

Under the historical v2 ZCA rule, P2 fails when full-state ZCA’s 95% interval lies above the sheaf on at least {{rules.need}} of {{counts.models}} models in seeds {{protocol.confirmatorySeeds}} and hold-out seeds {{protocol.holdoutSeeds}}. Holm is reported and does not replace that interval rule. The observed result meets that pre-registered ZCA rule: {{counts.p2Confirmatory}} of {{counts.models}}, and {{counts.p2Holdout}} of {{counts.models}}.

v1 is not relabeled. Its pre-registered branch was different: ZCA within {{rules.v1ClosePp}} points of the sheaf, or overlapping 95% intervals.
