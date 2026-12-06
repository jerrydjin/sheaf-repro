import type { Metadata } from "next";
import Link from "next/link";
import { loadResults, table2Headline } from "@/lib/results";
import { already } from "@/lib/text";

export const metadata: Metadata = {
  title: "What the sheaf number is",
  description:
    "The headline numbers reproduce. The official LEACE baseline is the identity, so the comparison uses a vacuous baseline. Full ZCA is a separate stronger baseline.",
};

export default function ExplainPage() {
  const results = loadResults();
  const headline = table2Headline(results);
  const paper = already(results.paper.meanGapPp, 1);
  const mean = already(headline.confirmatoryMeanPp);
  const leace = already(headline.gpt2LeacePp);
  const paperGpt2 = already(results.paper.B0, 1);
  const zca = `${already(headline.zcaMinusSheafPp.low)}–${already(headline.zcaMinusSheafPp.high)}`;
  const matched = `${already(headline.sheafMinusZca20Pp.low)}–${already(headline.sheafMinusZca20Pp.high)}`;
  const worst = headline.worstPaperGap;

  return (
    <main className="frame" style={{ paddingTop: "3rem", paddingBottom: "4rem", maxWidth: "42rem" }}>
      <p className="eyebrow">One screen</p>
      <h1 id="story-title">A sheaf number that looks like a new method</h1>
      <p className="lead">
        A sheaf readout keeps a 20-dimensional piece of a language model’s hidden state and uses it to retrieve a fact.
        The paper’s Table 2 (page 7 of arXiv {results.arxivVersion}) says that piece beats a LEACE-erased full state by{" "}
        {paper} percentage points, on average, across {results.paper.nArchitectures} models.
      </p>
      <h2>The confusing part</h2>
      <p>
        The headline numbers themselves reproduce. Our confirmatory authors’-edge sheaf minus raw averages {mean} pp,
        and GPT-2 LEACE-full is {leace} against the paper’s {paperGpt2}. In the official code the LEACE baseline is the
        identity (`experiments/utils/leace.py` lines 17–19; the only caller is `experiments/retrieval.py` line 73), so
        the +{paper} pp comparison uses a vacuous baseline. Problem type: official-code bug at those lines. Full ZCA is
        a stronger simple baseline, not an attribution of that gap: it beats the sheaf by {zca} pp. At the same 20
        dimensions the sheaf beats ZCA by {matched} pp, so that 20D baseline is weak. The spectral ablation and the
        harmonic-fragility result were not tested.
      </p>
      <h2>How the Space shows it</h2>
      <p>
        The <Link href="/">main page</Link> reads the {mean} pp mean, the ZCA range, and the largest Table 2 cell gap (
        {already(Math.abs(worst.diffPp))} pp, {worst.label} {worst.split} {worst.column}) from the stored result JSON.
        This Space is a static explainer. It has no runnable script. The reproduction entry point is the repository:{" "}
        <code>scripts/headline_contrasts.py</code> and <code>scripts/leace_identity.py</code>, both standard-library
        only. They recompute the contrasts from the stored JSON. They do not refit a model.
      </p>
      <h2>Author&apos;s note</h2>
      <p>
        <em>Left blank for Jerry to write in his own words.</em>
      </p>
    </main>
  );
}
