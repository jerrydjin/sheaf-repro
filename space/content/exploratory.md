# exploratory

On pretrained GPT-2, plain ZCA whitening (B3) is higher than sheaf H⁰ (M): {{models.gpt2.pretrained.B3.pct}} against {{models.gpt2.pretrained.M.pct}}. The confidence intervals do not overlap. McNemar's test is significant on every seed. Whitening was fit on training paraphrases only. The leakage audit passed.

With random weights, whitening is still higher. B3 is {{models.gpt2.random.B3.pct}} and M is {{models.gpt2.random.M.pct}}. B0 is {{models.gpt2.random.B0.pct}}, B1 is {{models.gpt2.random.B1.pct}}, and B2 is {{models.gpt2.random.B2.pct}}.
