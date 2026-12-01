import { formatPercent, roundHalfUp } from "@/lib/format";
import { formatContrast, formatHolmP, type Results, type SplitBlock, type V2Model } from "@/lib/results";

const SHUFFLED_NAMES: Record<string, string> = {
  M: "Sheaf H⁰",
  B0: "Raw full state",
  B3_full: "ZCA, full state",
  B3_20: "ZCA, 20 PCs",
};

function edgeLine(model: V2Model): string {
  const counts = model.confirmatory.edgeDimCounts ?? {};
  const total = Object.values(counts).reduce((sum, count) => sum + count, 0);
  const parts = Object.entries(counts)
    .sort((a, b) => b[1] - a[1] || Number(b[0]) - Number(a[0]))
    .map(([dim, count]) => `${dim} on ${count} of ${total}`);
  return `${model.label}: ${parts.join("; ")}`;
}

function DecisionTable({
  models,
  split,
  caption,
}: {
  models: V2Model[];
  split: "confirmatory" | "holdout";
  caption: string;
}) {
  return (
    <div className="chart-scroll mt-4">
      <table className="results-table wide">
        <caption>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            <th scope="col">M · sheaf</th>
            <th scope="col">B0 · raw</th>
            <th scope="col">B3 · ZCA full</th>
            <th scope="col">B3 · ZCA 20D</th>
            <th scope="col">M − ZCA 20D</th>
            <th scope="col">ZCA full − M</th>
            <th scope="col">M − B0</th>
          </tr>
        </thead>
        <tbody>
          {models.map((model) => {
            const block: SplitBlock = model[split];
            return (
              <tr key={model.id}>
                <th scope="row">{model.label}</th>
                <td>{formatPercent(block.accuracies.M)}</td>
                <td>{formatPercent(block.accuracies.B0)}</td>
                <td>{formatPercent(block.accuracies.B3_full)}</td>
                <td>{formatPercent(block.accuracies.B3_20)}</td>
                <td>{formatContrast(block.contrasts.M_minus_B3_20)}</td>
                <td>{formatContrast(block.contrasts.B3_full_minus_M)}</td>
                <td>{formatContrast(block.contrasts.M_minus_B0)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function RandomTable({ models, caption }: { models: V2Model[]; caption: string }) {
  return (
    <div className="chart-scroll mt-4">
      <table className="results-table wide">
        <caption>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            <th scope="col">M · sheaf</th>
            <th scope="col">B0 · raw</th>
            <th scope="col">B3 · ZCA full</th>
            <th scope="col">B3 · ZCA 20D</th>
            <th scope="col">M − B0</th>
          </tr>
        </thead>
        <tbody>
          {models.map((model) => (
            <tr key={model.id}>
              <th scope="row">{model.label}</th>
              <td>{formatPercent(model.random.accuracies.M)}</td>
              <td>{formatPercent(model.random.accuracies.B0)}</td>
              <td>{formatPercent(model.random.accuracies.B3_full)}</td>
              <td>{formatPercent(model.random.accuracies.B3_20)}</td>
              <td>{formatContrast(model.random.M_minus_B0)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Results({ results }: { results: Results }) {
  const seeds = results.v2Models[0]?.confirmatory.contrasts.B3_full_minus_M.nSeeds;
  const decisionCaption = `Percent. Means over ${seeds} seeds. Brackets are paired 95% intervals. M is sheaf H⁰ at the validation-chosen edge dimension. B0 is the raw full state. B3 is train-only ZCA whitening, not a LEACE accuracy. ZCA 20D is that same ZCA, then the top ${results.protocol.k} principal components. Source: runtime/v2/summary.json.`;
  const holmName =
    results.layers.holmWorst.contrast === "B3_full_vs_M" ? "ZCA full versus sheaf" : results.layers.holmWorst.contrast;

  return (
    <section id="results" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="results-title">
      <h2 id="results-title" className="section-title">
        Results
      </h2>
      <p className="max-w-3xl text-[1.02rem] leading-relaxed text-muted">
        Four models, two seed splits, and the random-init check. Every accuracy and interval is read from{" "}
        <code className="text-[0.9em]">data/results.json</code>, copied from <code className="text-[0.9em]">runtime/v2/summary.json</code>.
        B3 is plain ZCA.
      </p>

      <h3 className="mt-8 text-lg font-semibold">Confirmatory, seeds {results.protocol.confirmatorySeeds}</h3>
      <DecisionTable models={results.v2Models} split="confirmatory" caption={decisionCaption} />
      <p className="chart-note">
        Validation edge dimension, seeds choosing it: {results.v2Models.map((model) => edgeLine(model)).join(". ")}.
      </p>

      <h3 className="mt-8 text-lg font-semibold">Hold-out, seeds {results.protocol.holdoutSeeds}</h3>
      <DecisionTable
        models={results.v2Models}
        split="holdout"
        caption={`${decisionCaption} Hold-out is a fresh CounterFact split, not a second corpus.`}
      />

      <h3 className="mt-8 text-lg font-semibold">Random-init, seeds {results.protocol.randomSeeds}</h3>
      <p className="mt-1 max-w-3xl text-sm leading-relaxed text-muted">
        Authors’ edge dimension {results.protocol.authorEdgeDim}, no sweep. P3 fails only if the M − B0 lower bound is above{" "}
        {roundHalfUp(results.rules.p3FailIfCiLoGt * 100, 0)} percentage points. Recorded fails:{" "}
        {results.verdicts.v2.nP3FailRandom} of {results.v2Models.length}.
      </p>
      <RandomTable
        models={results.v2Models}
        caption={`Percent. Means over ${results.v2Models[0]?.random.M_minus_B0.nSeeds} seeds. The interval is the paired 95% CI for sheaf minus the raw full state. ZCA columns are whitening, not LEACE. Source: runtime/v2/summary.json.`}
      />

      <h3 className="mt-8 text-lg font-semibold">GPT-2 layers, v2</h3>
      <div className="chart-scroll mt-4">
        <table className="results-table">
          <caption>
            Percent, GPT-2, seed {results.layers.seed}, authors’ edge dimension {results.layers.edgeDim}, no validation sweep.
            Sheaf is M_authors. ZCA is train-only whitening. Holm family of {results.layers.nHolm} tests; the largest adjusted p
            is {formatHolmP(results.layers.holmWorst.pHolm)}, layer {results.layers.holmWorst.layer}, {holmName}. This family does
            not decide the verdict. Source: {results.layers.source}.
          </caption>
          <thead>
            <tr>
              <th scope="col">Layer</th>
              <th scope="col">Sheaf, edge {results.layers.edgeDim}</th>
              <th scope="col">ZCA full</th>
              <th scope="col">ZCA 20D</th>
            </tr>
          </thead>
          <tbody>
            {results.layers.rows.map((row) => (
              <tr key={row.layer}>
                <th scope="row">{row.layer}</th>
                <td>{formatPercent(row.M_authors)}</td>
                <td>{formatPercent(row.B3_full)}</td>
                <td>{formatPercent(row.B3_20)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="mt-8 text-lg font-semibold">Controls</h3>
      <p className="mt-1 max-w-3xl text-sm leading-relaxed text-muted">
        Shuffled labels, GPT-2 confirmatory seeds {results.protocol.v1Seeds[0]}–{results.protocol.v1Seeds[results.protocol.v1Seeds.length - 1]}. The
        control {results.verdicts.v2.shuffledLabelPass ? "passes" : "does not pass"}. Chance is{" "}
        {formatPercent(results.shuffled.arms[0].chance)}%.
      </p>
      <div className="chart-scroll mt-4">
        <table className="results-table">
          <caption>
            Percent. Each interval covers chance. Source: {results.shuffled.source}.
          </caption>
          <thead>
            <tr>
              <th scope="col">Arm</th>
              <th scope="col">Mean</th>
              <th scope="col">95% CI</th>
              <th scope="col">Covers chance</th>
            </tr>
          </thead>
          <tbody>
            {results.shuffled.arms.map((row) => (
              <tr key={row.arm}>
                <th scope="row">
                  <span className="arm-id">{row.arm}</span>
                  <span className="arm-name">{SHUFFLED_NAMES[row.arm] ?? row.arm}</span>
                </th>
                <td>{formatPercent(row.mean)}</td>
                <td>
                  [{formatPercent(row.ci[0])}, {formatPercent(row.ci[1])}]
                </td>
                <td>{row.covers ? "yes" : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="chart-note">
        Positive control, no language model: oracle projection {formatPercent(results.positiveControl.oracle, 0)}%, raw cosine{" "}
        {formatPercent(results.positiveControl.raw, 3)}%, difference{" "}
        {formatPercent(results.positiveControl.oracle - results.positiveControl.raw)} percentage points. Item-bootstrap 95%
        interval on that difference: [{formatPercent(results.positiveControl.ci95[0])},{" "}
        {formatPercent(results.positiveControl.ci95[1])}] percentage points. The control{" "}
        {results.verdicts.v2.positiveControlPass ? "passes" : "does not pass"}. Source: runtime/v2/positive_control.json.
      </p>
    </section>
  );
}
