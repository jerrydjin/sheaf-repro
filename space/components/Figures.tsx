/* eslint-disable @next/next/no-img-element -- optional PNGs arrive with unknown dimensions */
import { SlotChart, SlotTable } from "@/components/SlotChart";
import { figureSrc } from "@/lib/figures";
import { modelHasStats, type ModelResult, type Results, type SeriesSlot } from "@/lib/results";
import { Markdown } from "@/components/Markdown";

function Coming() {
  return <p className="coming">Coming.</p>;
}

function modelImage(model: ModelResult, files: ReadonlySet<string>): string | undefined {
  const conventional = `figures/models/${model.id}.png`;
  if (files.has(conventional)) return conventional;
  if (model.image && files.has(model.image)) return model.image;
  return undefined;
}

function SeriesFigure({ slot, files }: { slot: SeriesSlot; files: ReadonlySet<string> }) {
  const hasPoints = Boolean(slot.points && slot.points.length > 0);
  const image = files.has(slot.image) ? slot.image : undefined;
  return (
    <article className="slot">
      <h3>{slot.title}</h3>
      <p className="detail">{slot.detail}</p>
      {hasPoints ? (
        <>
          <SlotChart slot={slot} />
          <SlotTable slot={slot} />
        </>
      ) : null}
      {image ? <img src={figureSrc(image)} alt={`${slot.title}. ${slot.detail}`} /> : null}
      {!hasPoints && !image ? <Coming /> : null}
    </article>
  );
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
  const knownIds = new Set(results.models.map((model) => model.id));
  const imageOnly = [...files]
    .map((file) => {
      const match = /^figures\/models\/([^/]+)\.(png|webp|jpe?g|svg)$/i.exec(file);
      if (!match || knownIds.has(match[1])) return null;
      return { id: match[1], file };
    })
    .filter((item): item is { id: string; file: string } => item !== null);

  return (
    <section id="figures" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="figures-title">
      <h2 id="figures-title" className="section-title">
        Further results
      </h2>
      <Markdown source={intro} />
      <div className="mt-6">
        {results.slots.map((slot) => {
          if (slot.type === "series") return <SeriesFigure key={slot.id} slot={slot} files={files} />;
          const listedIds = new Set(slot.modelIds);
          const listed = slot.modelIds.map((id) => results.models.find((model) => model.id === id) ?? null);
          const extras = results.models.filter(
            (model) => !listedIds.has(model.id) && !modelHasStats(model) && model.id !== "gpt2",
          );
          return (
            <article key={slot.id} className="slot">
              <h3>{slot.title}</h3>
              <p className="detail">{slot.detail}</p>
              <ul className="mt-3 grid gap-3">
                {listed.map((model, index) => {
                  const id = model?.id ?? slot.modelIds[index];
                  const image = model ? modelImage(model, files) : undefined;
                  const reported = model ? modelHasStats(model) : false;
                  return (
                    <li key={id}>
                      <p className="text-[0.98rem]">
                        <span className="font-semibold">{model?.label ?? id}</span>
                        {model?.randomWeightsControl ? (
                          <span className="text-muted"> · random-weights control</span>
                        ) : null}
                        {reported ? <span className="text-muted"> · in the table</span> : null}
                      </p>
                      {image ? (
                        <img src={figureSrc(image)} alt={`${model?.label ?? id}, random-weights control included.`} />
                      ) : null}
                      {!reported && !image ? <Coming /> : null}
                    </li>
                  );
                })}
                {extras.map((model) => {
                  const image = modelImage(model, files);
                  return (
                    <li key={model.id}>
                      <p className="text-[0.98rem]">
                        <span className="font-semibold">{model.label}</span>
                        {model.randomWeightsControl ? (
                          <span className="text-muted"> · random-weights control</span>
                        ) : null}
                      </p>
                      {image ? <img src={figureSrc(image)} alt={model.label} /> : <Coming />}
                    </li>
                  );
                })}
                {imageOnly.map((item) => (
                  <li key={item.id}>
                    <p className="text-[0.98rem] font-semibold">{item.id}</p>
                    <img src={figureSrc(item.file)} alt={item.id} />
                  </li>
                ))}
              </ul>
            </article>
          );
        })}
      </div>
    </section>
  );
}
