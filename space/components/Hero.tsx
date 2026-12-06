import { SplitView } from "@/components/SplitView";
import { ChartGrid } from "@/components/Chart";
import { Source } from "@/components/Source";
import { Term } from "@/components/Term";
import { gapRange, table2Headline, table2Scope, v3GapRange, type Results, type V3 } from "@/lib/results";
import { already, count, listText, termText } from "@/lib/text";

function V3Verdict({ v3, k }: { v3: V3; k: string }) {
  const zca = v3GapRange(v3, "zcaMinusSheaf");
  const matched = v3GapRange(v3, "sheafMinusZca20");
  const falsified = v3.models.filter((model) => model.verdict === "falsified").length;
  return (
    <article className="verdict verdict-v2">
      <p className="verdict-kicker">Whitening contrast · Table 2 models</p>
      <p className="verdict-word">{count(falsified)} of {count(v3.models.length)}</p>
      <p>
        Pre-registered whitening-contrast verdict: {v3.verdict === "falsified" ? "falsified" : v3.verdict} (not a claim
        about the paper’s headline). Full-state ZCA beats the sheaf on {count(falsified)} of{" "}
        {count(v3.models.length)} of the paper’s own models on both splits, by {already(zca.low)}–{already(zca.high)}{" "}
        pp. At matched {k}D the sheaf wins by {already(matched.low)}–{already(matched.high)} pp.
      </p>
    </article>
  );
}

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
  const v3 = results.v3;
  const headline = table2Headline(results);

  return (
    <>
      <section className="story" aria-labelledby="story-title">
        <p className="eyebrow">
          Reproduction of {results.authors} · arXiv {results.arxiv} {results.arxivVersion}
        </p>
        <h1 id="story-title">The headline reproduces. Its LEACE baseline is the identity.</h1>
        <p className="lead">
          The paper’s Table 2 (page 7 of arXiv {results.arxivVersion}) says{" "}
          <Term label="sheaf H⁰" definition={terms.sheaf} /> at {k} dimensions beats{" "}
          <Term label="LEACE" definition={terms.leace} /> by a mean of {already(results.paper.meanGapPp, 1)}{" "}
          <Term label="pp" definition={terms.pp} /> across {count(results.paper.nArchitectures)} architectures (
          {already(results.paper.M, 1)}% versus {already(results.paper.B0, 1)}% on GPT-2). Those headline numbers
          reproduce: our confirmatory authors’-edge sheaf minus raw averages {already(headline.confirmatoryMeanPp)} pp,
          and GPT-2 LEACE-full is {already(headline.gpt2LeacePp)} against the paper’s {already(results.paper.B0, 1)}. In
          the official code the LEACE baseline is the identity (`experiments/utils/leace.py` lines 17–19; the only
          caller is `experiments/retrieval.py` line 73), so the +{already(results.paper.meanGapPp, 1)} pp comparison
          uses a vacuous baseline. Full ZCA is a separate, stronger simple baseline. It beats the sheaf by{" "}
          {already(headline.zcaMinusSheafPp.low)}–{already(headline.zcaMinusSheafPp.high)} pp. That comparison does not
          attribute the headline gap. The spectral ablation and the harmonic-fragility result were not tested.
        </p>
        <p className="lead">
          We tested that reading under <Term label="pre-registered" definition={terms.prereg} /> rules: v2 on {models}{" "}
          models, then {results.v3 ? (
            <>
              a v3 addendum on {count(results.v3.models.length)} more
              {results.v3b ? <>, and a v3b addendum on {count(results.v3b.models.length)} gated {results.v3b.models.length === 1 ? "model" : "models"}</> : null}.{" "}
            </>
          ) : null}
          Of the paper’s{" "}
          {count(results.paper.nArchitectures)} Table 2 architectures, {listText(scope.run.map((model) => model.label))}{" "}
          {scope.run.length === 1 ? "is" : "are"} covered.
          {scope.notRun.length > 0 ? (
            <>
              {" "}
              The other {count(scope.notRun.length)}
              {scope.notRun.every((model) => model.gated) ? ", gated on Hugging Face," : ""} have not been run.
            </>
          ) : null}
        </p>
        <div className={v3 ? "verdicts verdicts-3" : "verdicts"}>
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
            <p className="verdict-kicker">Whitening contrast · v2</p>
            <p className="verdict-word">{count(v2.nP2FailConfirmatory)} of {models}</p>
            <p>
              Pre-registered whitening-contrast verdict: falsified (not a claim about the paper’s headline). Full-state{" "}
              <Term label="ZCA" definition={terms.zca} /> beats the sheaf on {count(v2.nP2FailConfirmatory)} of {models}{" "}
              models on the confirmatory seeds and {count(v2.nP2FailHoldout)} of {models} on the hold-out, by {zca.low}–
              {zca.high} pp. At <Term label={`matched ${k}D`} definition={terms.matched} /> the sheaf still wins, by{" "}
              {matched.low}–{matched.high} pp.
            </p>
          </article>
          {v3 ? <V3Verdict v3={v3} k={k} /> : null}
        </div>
        <p className="range-note">
          {zca.low}–{zca.high} and {matched.low}–{matched.high} are the smallest and largest paired gaps across the{" "}
          {models} {v3 ? "v2 " : ""}models and both seed splits. The stored whitening-rule label applies when full ZCA’s
          interval sits above the sheaf on at least {count(results.rules.falsifiedIfAtLeast)} models. That rule is not
          the +{already(results.paper.meanGapPp, 1)} pp headline. The sheaf’s lead at matched width holds on{" "}
          {count(v2.nP1HoldConfirmatory)} of {models} confirmatory and {count(v2.nP1HoldHoldout)} of {models} hold-out.
        </p>
        <Source>
          v2 gaps, counts, and verdict: runtime/v2/summary.json. v1 gap and verdict:
          runtime/results/whitening_harness_20261130T090037Z.json. Paper claim: docs/LEACE.md. Rules: docs/PREREG_v2.md
          and harness/verdict.py.{v3 ? " v3: runtime/v3_table2/summary.json and docs/PREREG_v3_table2.md." : ""}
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
