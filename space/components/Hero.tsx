import { SplitView } from "@/components/SplitView";
import { ChartGrid } from "@/components/Chart";
import { Source } from "@/components/Source";
import { Term } from "@/components/Term";
import { gapRange, table2Scope, type Results } from "@/lib/results";
import { already, count, listText, termText } from "@/lib/text";

export function Hero({ results }: { results: Results }) {
  const terms = termText(results);
  const k = count(results.protocol.k);
  const zca = gapRange(results.v2Models, "B3_full_minus_M");
  const matched = gapRange(results.v2Models, "M_minus_B3_20");
  const v1Gap = results.verdicts.v1.gapMMinusB3Pp;
  const v1Lead = v1Gap < 0 ? "Full ZCA leads the sheaf" : "The sheaf leads full ZCA";
  const models = count(results.v2Models.length);
  const v2 = results.verdicts.v2;
  const scope = table2Scope(results);

  return (
    <>
      <section className="story" aria-labelledby="story-title">
        <p className="eyebrow">
          Reproduction of {results.authors} · arXiv {results.arxiv} {results.arxivVersion}
        </p>
        <h1 id="story-title">Whitening the full state beats the sheaf.</h1>
        <p className="lead">
          The paper’s claim: <Term label="sheaf H⁰" definition={terms.sheaf} /> at {k} dimensions beats{" "}
          <Term label="LEACE" definition={terms.leace} />’s full hidden state on held-out fact retrieval. The reported
          mean gain is {already(results.paper.meanGapPp, 1)} <Term label="pp" definition={terms.pp} /> across{" "}
          {count(results.paper.nArchitectures)} architectures, and {already(results.paper.M, 1)}% versus{" "}
          {already(results.paper.B0, 1)}% on GPT-2.
        </p>
        <p className="lead">
          We tested that reading on {models} models under <Term label="pre-registered" definition={terms.prereg} />{" "}
          rules. Of the paper’s {count(results.paper.nArchitectures)} Table 2 architectures, only{" "}
          {listText(scope.run.map((model) => model.label))} {scope.run.length === 1 ? "is" : "are"} among them. The other {count(scope.notRun.length)} have
          not been run yet.
        </p>
        <div className="verdicts">
          <article className="verdict">
            <p className="verdict-kicker">First rule · v1</p>
            <p className="verdict-word">Inconclusive</p>
            <p>
              On GPT-2, {count(results.protocol.v1Seeds.length)} seeds, {v1Lead} by {already(Math.abs(v1Gap))} pp and
              the intervals do not overlap. The rule needs a gap within {already(results.rules.v1WithinPp, 0)} pp, or a
              sheaf lead above {already(results.rules.v1ClaimHoldsAbovePp, 0)} pp. This gap sits between them.
            </p>
          </article>
          <article className="verdict verdict-v2">
            <p className="verdict-kicker">Second rule · v2</p>
            <p className="verdict-word">Falsified</p>
            <p>
              Full-state <Term label="ZCA" definition={terms.zca} /> beats the sheaf on {count(v2.nP2FailConfirmatory)}{" "}
              of {models} models on the confirmatory seeds and {count(v2.nP2FailHoldout)} of {models} on the hold-out,
              by {zca.low}–{zca.high} pp. At <Term label={`matched ${k}D`} definition={terms.matched} /> the sheaf still
              wins, by {matched.low}–{matched.high} pp.
            </p>
          </article>
        </div>
        <p className="range-note">
          {zca.low}–{zca.high} and {matched.low}–{matched.high} are the smallest and largest paired gaps across the{" "}
          {models} models and both seed splits. v2 calls the claim falsified when full ZCA’s interval sits above the
          sheaf on at least {count(results.rules.falsifiedIfAtLeast)} models. The sheaf’s lead at matched width holds on{" "}
          {count(v2.nP1HoldConfirmatory)} of {models} confirmatory and {count(v2.nP1HoldHoldout)} of {models} hold-out.
        </p>
        <Source>
          v2 gaps, counts, and verdict: runtime/v2/summary.json. v1 gap and verdict:
          runtime/results/whitening_harness_20261130T090037Z.json. Paper claim: docs/LEACE.md. Rules: docs/PREREG_v2.md
          and harness/verdict.py.
        </Source>
      </section>

      <section className="block" id="chart" aria-labelledby="chart-title">
        <div className="block-head">
          <h2 id="chart-title">Four readouts, four models</h2>
          <p>Sheaf, full ZCA, ZCA cut to {k} dimensions, and the raw state.</p>
        </div>
        <SplitView
          aLabel={`Confirmatory · seeds ${results.protocol.confirmatorySeeds}`}
          bLabel={`Hold-out · seeds ${results.protocol.holdoutSeeds}`}
          a={<ChartGrid results={results} split="confirmatory" />}
          b={<ChartGrid results={results} split="holdout" />}
        />
        <Source>runtime/v2/summary.json. Accuracies are seed means. Intervals are the paired contrasts in that file.</Source>
      </section>
    </>
  );
}
