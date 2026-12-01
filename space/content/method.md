# method

Retrieval is top-1 accuracy with hard same-relation distractors. The frozen setup is a GPT-2-class model in fp32, mean-pooled hidden states, layer floor of {{protocol.layer}} times the depth, sheaf dimension k = {{protocol.k}}, CounterFact {{protocol.nFacts}} facts, a {{protocol.split}} split by fact. Statistics are fit on train facts only.

**M — Sheaf H⁰.** Paraphrase pairs are the edges. H⁰ is the {{protocol.k}} lowest-eigenvalue directions of the sheaf Laplacian. For P1 and P2 the edge dimension is chosen from {{protocol.edgeDims}} on a validation split: {{protocol.validationPct}}% of the train facts, permutation offset {{protocol.validationOffset}}. Ties prefer {{protocol.authorEdge}}, otherwise the smaller dimension. The chosen sheaf is then refit on all train facts. P4 uses the authors’ edge dimension {{protocol.authorEdge}} only, logged as M_authors.

**B0 — Raw full state.** The same retrieval on the hidden state, with no transform. In the harness this is the identity. Table 2’s Full column and its full-dimensional LEACE column are the same GPT-2 number, {{paper.B0}}%. This page does not report a new LEACE accuracy.

**B1 — Mean centering.** Subtract the train mean.

**B2 — Per-coordinate standardization.** Subtract the train mean and divide by the train standard deviation.

**B3 — Plain ZCA whitening.** Take the centered vector and multiply by W, the symmetric inverse square root of the train covariance. B3 is not a LEACE number. In v2, full-state ZCA uses one shrinkage, ε = {{protocol.shrinkage}} times tr(Σ) / d, and no grid. ZCA at {{protocol.k}} dimensions is that same whitening, then the top {{protocol.k}} principal components of the whitened train matrix. The v1 GPT-2 run instead chose the shrinkage from a train-only grid, multipliers {{protocol.epsGrid}} times tr(Σ) / d.

The v1 leakage audit on seed {{protocol.leakageSeed}} passed. v2 uses the same train-only fit. Paired 95% intervals use {{protocol.nBootInner}} item-bootstrap replicates inside each seed and {{protocol.nBootOuter}} outer draws, one replicate per seed.
