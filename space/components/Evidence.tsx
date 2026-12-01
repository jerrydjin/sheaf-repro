/* eslint-disable @next/next/no-img-element -- copied figures have no fixed layout size */
import { Source } from "@/components/Source";
import { Term } from "@/components/Term";
import { formatSeeds } from "@/lib/format";
import { figureSrc, loadFigureIndex } from "@/lib/figures";
import type { FigureSlot, Results, SplitBlock, V2Model } from "@/lib/results";
import { already, count, interval, pp, termText } from "@/lib/text";

function Cells({ block }: { block: SplitBlock }) {
  const acc = block.accuracies;
  return (
    <>
      <td>{pp(acc.M)}</td>
      <td>{pp(acc.B3_full)}</td>
      <td>{pp(acc.B3_20)}</td>
      <td>{pp(acc.B0)}</td>
      <td>{interval(block.contrasts.B3_full_minus_M)}</td>
      <td>{interval(block.contrasts.M_minus_B3_20)}</td>
      <td>{interval(block.contrasts.M_minus_B0)}</td>
    </>
  );
}

function SplitTable({ results, split, title }: { results: Results; split: "confirmatory" | "holdout"; title: string }) {
  const k = count(results.protocol.k);
  return (
    <div className="scroll">
      <table className="nums">
        <caption>{title}</caption>
        <thead>
          <tr>
            <th>Model</th>
            <th>Sheaf</th>
            <th>Full ZCA</th>
            <th>ZCA {k}D</th>
            <th>Raw</th>
            <th>Full ZCA − sheaf</th>
            <th>Sheaf − ZCA {k}D</th>
            <th>Sheaf − raw</th>
          </tr>
        </thead>
        <tbody>
          {results.v2Models.map((model) => (
            <tr key={model.id}>
              <th scope="row">{model.label}</th>
              <Cells block={model[split]} />
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function randomLead(model: V2Model): string {
  const gap = model.random.M_minus_B0;
  if (gap.ci95[0] <= 0) throw new Error(`${model.label} random-init interval does not stay above zero`);
  return interval(gap);
}

function figureCopy(slot: FigureSlot, results: Results): { title: string; alt: string; detail: string } {
  switch (slot.id) {
    case "v2-contrasts":
      return {
        title: "Paired contrasts",
        alt: "Paired contrasts for confirmatory and hold-out seeds. B3 is ZCA.",
        detail: `Confirmatory seeds ${results.protocol.confirmatorySeeds} and hold-out seeds ${results.protocol.holdoutSeeds}. B3 is ZCA. Source: ${slot.source}, drawn from runtime/v2/summary.json.`,
      };
    case "arms-by-model":
      return {
        title: "Arms by model",
        alt: "Exploratory pretrained accuracies by model.",
        detail: `Exploratory. Not an input to the v2 verdict. Source: ${slot.source}.`,
      };
    case "fair-dim":
      return {
        title: "Dimension comparison",
        alt: "Exploratory dimension comparison on GPT-2.",
        detail: `Exploratory GPT-2 comparison. Separate from the v2 matched-width table above. Source: ${slot.source}.`,
      };
    case "layer-curve":
      return {
        title: "Layer curve",
        alt: "Exploratory GPT-2 layer curve.",
        detail: `Exploratory GPT-2 layer curve. Separate from the v2 runs. Source: ${slot.source}.`,
      };
    case "train-frac":
      return {
        title: "Train-fraction sweep",
        alt: "Exploratory ZCA accuracy as the train-fact fraction changes.",
        detail: `Exploratory. ZCA as the fraction of train facts used to fit whitening changes. Source: ${slot.source}.`,
      };
    default:
      throw new Error(`No caption for figure ${slot.id}`);
  }
}

export function Evidence({ results }: { results: Results }) {
  const terms = termText(results);
  const k = count(results.protocol.k);
  const models = count(results.v2Models.length);
  const matched = results.verdicts.v2;
  const files = loadFigureIndex();
  const line = results.rules.p3FailIfCiLoGt;
  const diff = results.positiveControl.oracle - results.positiveControl.raw;

  return (
    <>
      <section className="block" id="holds" aria-labelledby="holds-title">
        <div className="block-head">
          <h2 id="holds-title">What still holds</h2>
        </div>
        <div className="limit-grid holds">
          <article>
            <h3>At matched {k}D, the sheaf wins</h3>
            <p>
              Sheaf minus <Term label={`ZCA ${k}D`} definition={terms.matched} /> stays above zero on{" "}
              {count(matched.nP1HoldConfirmatory)} of {models} confirmatory models and{" "}
              {count(matched.nP1HoldHoldout)} of {models} hold-out models. The band is in the opening.
            </p>
          </article>
          <article>
            <h3>Random weights stay under {pp(line, 0)} pp</h3>
            <p>
              The sheaf still beats the raw state. Every lower bound stays under {pp(line, 0)} pp, so{" "}
              {count(matched.nP3FailRandom)} of {models} fail that rule. Seeds {results.protocol.randomSeeds}.
            </p>
          </article>
          <article>
            <h3>The GPT-2 table reproduces</h3>
            <p>
              Sheaf {already(results.p4.M_authors)}%, raw {already(results.p4.B0)}%. Both sit within{" "}
              {already(results.rules.p4WithinPp, 0)} pp of the paper’s {already(results.paper.M, 1)}% and{" "}
              {already(results.paper.B0, 1)}%.
            </p>
          </article>
        </div>
        <div className="scroll">
          <table className="nums">
            <caption>Random initialization. Sheaf minus raw, with the 95% interval.</caption>
            <thead>
              <tr>
                <th>Model</th>
                <th>Sheaf</th>
                <th>Raw</th>
                <th>Full ZCA</th>
                <th>ZCA {k}D</th>
                <th>Sheaf − raw</th>
              </tr>
            </thead>
            <tbody>
              {results.v2Models.map((model) => (
                <tr key={model.id}>
                  <th scope="row">{model.label}</th>
                  <td>{pp(model.random.accuracies.M)}</td>
                  <td>{pp(model.random.accuracies.B0)}</td>
                  <td>{pp(model.random.accuracies.B3_full)}</td>
                  <td>{pp(model.random.accuracies.B3_20)}</td>
                  <td>{randomLead(model)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Source>runtime/v2/summary.json, including p4_headline_gpt2 and random_M_minus_B0. The {pp(line, 0)} pp line is docs/PREREG_v2.md.</Source>
      </section>

      <section className="block" id="numbers" aria-labelledby="numbers-title">
        <div className="block-head">
          <h2 id="numbers-title">Every v2 cell</h2>
          <p>The chart, as numbers. Percentage accuracy, then paired gaps in percentage points.</p>
        </div>
        <SplitTable results={results} split="confirmatory" title={`Confirmatory seeds ${results.protocol.confirmatorySeeds}.`} />
        <SplitTable results={results} split="holdout" title={`Hold-out seeds ${results.protocol.holdoutSeeds}.`} />
        <Source>runtime/v2/summary.json.</Source>
      </section>

      <section className="block" id="v1" aria-labelledby="v1-title">
        <div className="block-head">
          <h2 id="v1-title">v1, on record</h2>
          <p>
            GPT-2, seeds {formatSeeds(results.protocol.v1Seeds)}. Verdict {results.verdicts.v1.label}. Reproduction{" "}
            {results.verdicts.v1.reproduction}. The paper’s {already(results.paper.M, 1)} and {already(results.paper.B0, 1)} sit
            inside the t intervals.
          </p>
        </div>
        <div className="scroll">
          <table className="nums">
            <caption>Five-seed mean ± standard deviation. The t interval is the one stated for M and the raw state.</caption>
            <thead>
              <tr>
                <th>Readout</th>
                <th>Mean ± sd</th>
                <th>95% t interval</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Sheaf</th>
                <td>{pp(results.v1.pretrained.M.mean)} ± {pp(results.v1.pretrained.M.sd)}</td>
                <td>{already(results.v1.t95.M.lo)}–{already(results.v1.t95.M.hi)}</td>
              </tr>
              <tr>
                <th scope="row">Raw</th>
                <td>{pp(results.v1.pretrained.B0.mean)} ± {pp(results.v1.pretrained.B0.sd)}</td>
                <td>{already(results.v1.t95.B0.lo)}–{already(results.v1.t95.B0.hi)}</td>
              </tr>
              <tr>
                <th scope="row">Full ZCA</th>
                <td>{pp(results.v1.pretrained.B3.mean)} ± {pp(results.v1.pretrained.B3.sd)}</td>
                <td>—</td>
              </tr>
            </tbody>
          </table>
        </div>
        <Source>{results.v1.source}</Source>
      </section>

      <section className="block" id="checks" aria-labelledby="checks-title">
        <div className="block-head">
          <h2 id="checks-title">Two checks</h2>
        </div>
        <div className="limit-grid holds">
          <article>
            <h3>Shuffled labels</h3>
            <p>
              The intervals cover chance, {pp(results.shuffled.chance)}%, on every noted cell.
            </p>
          </article>
          <article>
            <h3>Positive control</h3>
            <p>
              Oracle {pp(results.positiveControl.oracle)}%, raw {pp(results.positiveControl.raw)}%, difference{" "}
              {pp(diff)} with interval {pp(results.positiveControl.ci95[0])}–{pp(results.positiveControl.ci95[1])}.
            </p>
          </article>
        </div>
        <Source>
          {results.shuffled.source}. {results.positiveControl.source}
        </Source>
      </section>

      <section className="block" id="figures" aria-labelledby="figures-title">
        <div className="block-head">
          <h2 id="figures-title">Figures</h2>
          <p>The chart above is drawn from the data. These are the stored images.</p>
        </div>
        <div className="figure-list">
          {results.figures.map((slot) => {
            if (!files.has(slot.image)) throw new Error(`Missing public/${slot.image}`);
            const copy = figureCopy(slot, results);
            return (
              <figure key={slot.id} id={slot.id}>
                <img src={figureSrc(slot.image)} alt={copy.alt} />
                <figcaption>
                  <strong>{copy.title}</strong>
                  {slot.role === "exploratory" ? <span className="pill">Exploratory</span> : null}
                  <span>{copy.detail}</span>
                </figcaption>
              </figure>
            );
          })}
        </div>
      </section>

      <section className="block" id="reproduce" aria-labelledby="reproduce-title">
        <div className="block-head">
          <h2 id="reproduce-title">Reproduce</h2>
          <p>
            {count(results.protocol.nFacts)} facts, a {results.protocol.split} split by fact, layer at{" "}
            {results.protocol.layerFactor} of depth, sheaf width {k}, weights {results.protocol.weightDtype}, pooling{" "}
            {results.protocol.poolingDtype}. Intervals use {count(results.protocol.nBootInner)} item replicates inside each
            seed and {count(results.protocol.nBootOuter)} outer draws.
          </p>
        </div>
        <h3 className="cmd-label">v2</h3>
        <pre>
          <code>{results.commands.v2.join("\n")}</code>
        </pre>
        <h3 className="cmd-label">LEACE diagnostic</h3>
        <pre>
          <code>{results.commands.leace.join("\n")}</code>
        </pre>
        <h3 className="cmd-label">v1</h3>
        <pre>
          <code>{results.commands.v1}</code>
        </pre>
        <Source>{results.commands.source} Protocol constants: {results.protocol.source}</Source>
      </section>
    </>
  );
}
