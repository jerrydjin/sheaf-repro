# method

Five arms, on the paper's Table 2 retrieval for GPT-2: top-1 accuracy with hard same-relation distractors. The command uses {{models.gpt2.nFacts}} facts. Scores are the mean ± the standard deviation over seeds {{models.gpt2.seeds}}.

**M — Sheaf H⁰, 20D.** The paper's representation. Paraphrase pairs are the edges of a sheaf. H⁰ is the twenty lowest-eigenvalue directions of the sheaf Laplacian: the directions paraphrases agree on. Retrieval runs in that 20-dimensional space. The paper takes mean-pooled hidden states from a layer about two-thirds of the way through the network. Table 2 lists {{models.gpt2.paper.M}}% for GPT-2.

**B0 — Raw full embedding.** The same retrieval on the hidden state, with no projection. This is the Full column of Table 2, {{models.gpt2.paper.B0}}% for GPT-2. In that table the Full column and the full-dimensional LEACE-preserved subspace are the same GPT-2 number.

**B1 — Pre-registered baseline.** {{models.gpt2.pretrained.B1.pct}} on pretrained GPT-2, and {{models.gpt2.random.B1.pct}} with random weights.

**B2 — Pre-registered baseline.** {{models.gpt2.pretrained.B2.pct}} on pretrained GPT-2, and {{models.gpt2.random.B2.pct}} with random weights.

**B3 — Plain ZCA whitening of the full embedding.** ZCA whitens with the symmetric inverse square root of the covariance, so the whitened vectors have identity covariance and stay as close to the original coordinates as whitening allows. The transform is fit on training paraphrases only. The leakage audit passed. B3 stays at the full hidden dimension. The paper's W-PCA baseline is a different comparison: it keeps twenty principal components and scales each by the inverse square root of its eigenvalue. A 20-dimensional PCA-whitened B3 is not among these scores.
