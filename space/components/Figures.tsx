/* eslint-disable @next/next/no-img-element -- the PNGs are copied figures with unknown layout sizes */
import { Markdown } from "@/components/Markdown";
import { formatPercent } from "@/lib/format";
import { figureSrc } from "@/lib/figures";
import type { FigureSlot, Results } from "@/lib/results";

function caption(slot: FigureSlot, results: Results): { title: string; detail: string; alt: string } {
  const seed = results.protocol.exploratorySeed;
  switch (slot.id) {
    case "v2-contrasts":
      return {
        title: "v2 paired contrasts",
        alt: "Paired contrasts for confirmatory seeds 0 to 9 and hold-out seeds 100 to 109. B3 is ZCA.",
        detail: `Confirmatory seeds ${results.protocol.confirmatorySeeds} and hold-out seeds ${results.protocol.holdoutSeeds}. Paired difference in percentage points, 95% interval. B3 is train-only ZCA, not LEACE. Source: ${slot.source}, drawn from runtime/v2/summary.json.`,
      };
    case "arms-by-model":
      return {
        title: "Arms by model, exploratory",
        alt: "Exploratory pretrained accuracies by model, with bootstrap intervals.",
        detail: `Exploratory suite, pretrained models, seeds ${results.protocol.v1Seeds[0]}–${results.protocol.v1Seeds[results.protocol.v1Seeds.length - 1]}, ${results.protocol.nFacts} facts. Not an input to the v2 verdict. Source: ${slot.source}.`,
      };
    case "fair-dim":
      return {
        title: "Fair dimension, exploratory",
        alt: "Exploratory comparison of sheaf, full ZCA, and 20-component W-PCA on GPT-2.",
        detail: `Exploratory, GPT-2, seed ${seed}, whitening fit on ${formatPercent(results.protocol.fairDimTrainFrac, 0)}% of the train facts. This is the W-PCA comparison from the ablation file, not the v2 ZCA-at-20D table. Source: ${slot.source}.`,
      };
    case "layer-curve":
      return {
        title: "Layer curve, exploratory",
        alt: "Exploratory GPT-2 layer curve for sheaf and full ZCA.",
        detail: `Exploratory, GPT-2, seed ${seed}, ${results.protocol.layerCurveFacts} facts. Not the v2 layer table. The fact count is recorded in docs/RESULTS.md. Source: ${slot.source}.`,
      };
    case "train-frac":
      return {
        title: "Train-fraction sweep, exploratory",
        alt: "Exploratory ZCA accuracy as the train-fact fraction used to fit whitening changes.",
        detail: `Exploratory, GPT-2, seed ${seed}. ZCA as the fraction of train facts used to fit whitening changes. Source: ${slot.source}.`,
      };
    default:
      throw new Error(`No caption for figure ${slot.id}`);
  }
}

export function Figures({
  intro,
  results,
  files,
}: {
  intro: string;
  results: Results;
  files: ReadonlySet<string>;
}) {
  return (
    <section id="figures" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="figures-title">
      <h2 id="figures-title" className="section-title">
        Figures
      </h2>
      <Markdown source={intro} />
      <div className="mt-6">
        {results.figures.map((slot) => {
          if (!files.has(slot.image)) {
            throw new Error(`Missing figure file public/${slot.image}`);
          }
          const text = caption(slot, results);
          return (
            <article key={slot.id} className="slot">
              <h3>{text.title}</h3>
              <p className="detail">{text.detail}</p>
              <img src={figureSrc(slot.image)} alt={text.alt} />
            </article>
          );
        })}
      </div>
    </section>
  );
}
