import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "What the sheaf number is",
  description:
    "The +17.1 pp headline reproduces because the official LEACE baseline is a no-op. Whitening, not the sheaf, beats the full state.",
};

export default function ExplainPage() {
  return (
    <main className="frame" style={{ paddingTop: "3rem", paddingBottom: "4rem", maxWidth: "42rem" }}>
      <p className="eyebrow">One screen</p>
      <h1 id="story-title">A sheaf number that looks like a new method</h1>
      <p className="lead">
        A sheaf readout keeps a 20-dimensional piece of a language model’s hidden state and uses it to retrieve a fact.
        The paper says that piece beats a LEACE-erased full state by 17.1 percentage points, on average, across eight
        models.
      </p>
      <h2>The confusing part</h2>
      <p>
        Headline numbers reproduce; the attribution does not — the gain is explained by whitening against a no-op
        baseline. Our authors’-edge sheaf minus raw averages 16.48 pp. The official LEACE fit compares each training
        row with a shuffle of the same rows, so the eraser changes nothing and LEACE-full is raw cosine. GPT-2 lands at
        44.03 against the paper’s 43.1. Problem type: official-code bug, experiments/utils/leace.py lines 17–19. Full ZCA whitening then beats the sheaf by
        about 11–21 pp. At the same 20 dimensions, the sheaf beats ZCA by about 35–55 pp.
      </p>
      <h2>How the Space shows it</h2>
      <p>
        The <Link href="/">main page</Link> puts the 16.48 pp mean next to the paper’s 17.1, then the ZCA gaps.{" "}
        <code>scripts/headline_contrasts.py</code> recomputes those contrasts from the stored JSON on CPU. It does not
        refit a model.
      </p>
      <h2>Author&apos;s note</h2>
      <p>
        <em>Left blank for Jerry to write in his own words.</em>
      </p>
    </main>
  );
}
