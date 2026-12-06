import { Source } from "@/components/Source";
import { Term } from "@/components/Term";
import { v3GapRange, type V3Label, type V3Model, type V3Split, type Results } from "@/lib/results";
import { already, count, listText, termText } from "@/lib/text";

const WORD: Record<V3Label, string> = {
  falsified: "falsified",
  not_falsified: "not falsified",
  inconclusive: "inconclusive",
};

function band(value: { estimatePp: number; ci95Pp: [number, number] }): string {
  const sign = value.estimatePp > 0 ? "+" : "";
  return `${sign}${already(value.estimatePp)} [${already(value.ci95Pp[0])}, ${already(value.ci95Pp[1])}]`;
}

function acc(value: { meanPct: number; ci95Pct: [number, number] }): string {
  return `${already(value.meanPct, 1)} [${already(value.ci95Pct[0], 1)}, ${already(value.ci95Pct[1], 1)}]`;
}

function SplitRows({ split, name }: { split: V3Split; name: string }) {
  return (
    <>
      <td>{name}</td>
      <td>{acc(split.full)}</td>
      <td>{acc(split.h0)}</td>
      <td>{acc(split.zcaFull)}</td>
      <td>{band(split.zcaMinusSheaf)}</td>
      <td>{band(split.sheafMinusZca20)}</td>
    </>
  );
}

function ModelTable({ models, results, k }: { models: V3Model[]; results: Results; k: string }) {
  return (
    <div className="scroll">
      <table className="nums">
        <caption>
          Accuracies in %, seed means with 95% intervals. Gaps in pp, paired. The paper column is its Table 2 numbers
          (one per model). The last column is the pre-registered whitening-contrast verdict: falsified (not a claim
          about the paper’s headline).
        </caption>
        <thead>
          <tr>
            <th>Model</th>
            <th>Paper raw / sheaf</th>
            <th>Seeds</th>
            <th>Raw</th>
            <th>Sheaf (edge 128)</th>
            <th>Full ZCA</th>
            <th>Full ZCA − sheaf</th>
            <th>Sheaf − ZCA {k}D</th>
            <th>Whitening-contrast verdict</th>
          </tr>
        </thead>
        <tbody>
          {models.flatMap((model) => [
            <tr key={`${model.hubId}-c`}>
              <th scope="row" rowSpan={2}>
                {model.label}
              </th>
              <td rowSpan={2}>
                {already(model.paper.Full, 1)} / {already(model.paper.H0_20D, 1)}
              </td>
              <SplitRows split={model.confirmatory} name={results.protocol.confirmatorySeeds} />
              <td rowSpan={2}>{WORD[model.verdict]}</td>
            </tr>,
            <tr key={`${model.hubId}-h`}>
              <SplitRows split={model.holdout} name={results.protocol.holdoutSeeds} />
            </tr>,
          ])}
        </tbody>
      </table>
    </div>
  );
}

function V3bSection({ results, k }: { results: Results; k: string }) {
  const v3b = results.v3b;
  if (!v3b) return null;
  const terms = termText(results);
  const falsified = v3b.models.filter((model) => model.verdict === "falsified");
  const zca = v3GapRange(v3b, "zcaMinusSheaf");
  const matched = v3GapRange(v3b, "sheafMinusZca20");
  const labels = listText(v3b.models.map((model) => model.label));
  const splits = v3b.models.flatMap((model) => [model.confirmatory, model.holdout]);
  const p1All = splits.every((split) => split.p1Holds);
  return (
    <div id="table2-gated">
      <div className="block-head">
        <h3>The gated models</h3>
        <p>
          A v3b addendum applies the same whitening rule to {labels}. Commit{" "}
          {v3b.preregCommit.slice(0, 7)} is on branch v3b-gated-table2. On main the text shares the squash 871a295 with
          the Gemma results. That commit time is author-controlled, so it is not a third-party check.
        </p>
      </div>
      <div className="stat-row">
        <article>
          <p className="stat">{count(falsified.length)} of {count(v3b.models.length)}</p>
          <p>
            Pre-registered whitening-contrast verdict: falsified (not a claim about the paper’s headline). Full-state{" "}
            <Term label="ZCA" definition={terms.zca} /> beats the sheaf on both seed splits for{" "}
            {falsified.length === v3b.models.length ? "every gated model run" : `${count(falsified.length)} of the gated models run`}.
            It extends v3 and does not re-open its verdict.
          </p>
        </article>
        <article>
          <p className="stat">
            {already(zca.low)}–{already(zca.high)} pp
          </p>
          <p>Full ZCA minus the sheaf, smallest and largest paired gap across {labels} and both splits.</p>
        </article>
        <article>
          <p className="stat">
            {already(matched.low)}–{already(matched.high)} pp
          </p>
          <p>
            The sheaf’s lead over ZCA cut to <Term label={`${k}D`} definition={terms.matched} />.{" "}
            {p1All ? "The sheaf still wins at matched width on every split." : "The sheaf does not win at matched width on every split."}
          </p>
        </article>
      </div>
      <ModelTable models={v3b.models} results={results} k={k} />
      {v3b.notRun.length > 0 ? (
        <p className="prose">
          Not run: {listText(v3b.notRun.map((model) => model.label))}. {v3b.notRun.length === 1 ? "The licence request was" : "The licence requests were"} still pending, so{" "}
          {v3b.notRun.length === 1 ? "the model" : "the models"} could not be opened; nothing is reported for{" "}
          {v3b.notRun.length === 1 ? "it" : "them"}.
        </p>
      ) : null}
      <Source>
        {v3b.source} Paper numbers: arXiv 2610.17117 v3, Table 2; the paper’s LEACE-full is taken equal to its raw
        column. Per-seed logs: runtime/v3b_gated/.
      </Source>
    </div>
  );
}

export function Table2({ results }: { results: Results }) {
  const v3 = results.v3;
  if (!v3) return null;
  const terms = termText(results);
  const k = count(results.protocol.k);
  const n = count(v3.models.length);
  const falsified = v3.models.filter((model) => model.verdict === "falsified");
  const zca = v3GapRange(v3, "zcaMinusSheaf");
  const matched = v3GapRange(v3, "sheafMinusZca20");
  const commit = v3.preregCommit.slice(0, 7);
  const splits = v3.models.flatMap((model) => [model.confirmatory, model.holdout]);
  const p1All = splits.every((split) => split.p1Holds);
  const leaceAll = splits.every((split) => split.leaceEqualsRaw);

  return (
    <section className="block" id="table2" aria-labelledby="table2-title">
      <div className="block-head">
        <h2 id="table2-title">The paper’s own models</h2>
        <p>
          A v3 addendum to the <Term label="pre-registration" definition={terms.prereg} /> applies the v2 whitening
          rule to {listText(v3.models.map((model) => model.label))}. Commit {commit} is on branch
          v3-table2-ungated. On main the text shares the squash 4dbccdb with the results. That commit time is
          author-controlled, so it is not a third-party check.
        </p>
      </div>
      <div className="stat-row">
        <article>
          <p className="stat">{count(falsified.length)} of {n}</p>
          <p>
            Pre-registered whitening-contrast verdict: {WORD[v3.verdict]} (not a claim about the paper’s headline).
            Full-state <Term label="ZCA" definition={terms.zca} /> beats the sheaf on {count(falsified.length)} of {n}{" "}
            models on both seed splits. The v2 rule needs {count(results.rules.falsifiedIfAtLeast)}.
          </p>
        </article>
        <article>
          <p className="stat">
            {already(zca.low)}–{already(zca.high)} pp
          </p>
          <p>Full ZCA minus the sheaf, smallest and largest paired gap across the {n} models and both splits.</p>
        </article>
        <article>
          <p className="stat">
            {already(matched.low)}–{already(matched.high)} pp
          </p>
          <p>
            The sheaf’s lead over ZCA cut to <Term label={`${k}D`} definition={terms.matched} />.{" "}
            {p1All
              ? "At matched width the sheaf still wins on every model and split."
              : `The sheaf wins at matched width on ${count(splits.filter((split) => split.p1Holds).length)} of ${count(splits.length)} model-splits.`}
          </p>
        </article>
      </div>
      <ModelTable models={v3.models} results={results} k={k} />
      <p className="prose">
        The sheaf column uses the authors’ edge dimension, as Table 2 does. The verdict uses the validation-chosen edge
        dimension, as in v2.{" "}
        {leaceAll
          ? "The paper’s LEACE-full column equals its raw column on all four models. Ours does too, item for item: the eraser is the identity here as well."
          : "LEACE-full differs from the raw state on at least one split; see the summary file."}
      </p>
      <Source>
        {v3.source} Paper numbers: arXiv 2610.17117 v3, Table 2. Per-seed logs: runtime/v3_table2/.
      </Source>
      <V3bSection results={results} k={k} />
    </section>
  );
}
