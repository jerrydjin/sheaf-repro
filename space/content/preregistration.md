# preregistration

Two pre-registrations. They are not the same label.

v1, recorded in the harness, is **{{verdict.v1}}**. v2, recorded in `runtime/v2/summary.json`, is **{{verdict.v2}}**. The v2 reason string is: {{verdict.v2Reason}}.

The paper’s claim, as quoted in `docs/FALSIFICATION.md`:

> Sheaf H⁰ at {{protocol.k}} dimensions beats LEACE’s preserved subspace at full hidden dimension on held-out CounterFact retrieval across {{paper.nArchitectures}} architectures (mean +{{paper.meanGap}} pp; {{paper.M}}% vs. {{paper.B0}}% on GPT-2).

The reading under test is that this gap is sheaf structure rather than raw cosine being a weak metric on the full state. B3 tests that reading with train-only ZCA. It does not replace LEACE in Table 2. The literal Table 2 pair is the P4 check, and that check is reproduced.

v2 is falsified when P2 fails on at least {{rules.need}} of {{counts.models}} models in seeds {{protocol.confirmatorySeeds}} and the hold-out seeds {{protocol.holdoutSeeds}} show the same pattern on at least {{rules.need}} of {{counts.models}}. Holm is reported and does not replace that interval rule. The observed result meets the rule: {{counts.p2Confirmatory}} of {{counts.models}}, and {{counts.p2Holdout}} of {{counts.models}}.

v1 is not relabeled. Its falsified-as-stated branch was different: ZCA within {{rules.v1ClosePp}} points of the sheaf, or overlapping 95% intervals.
