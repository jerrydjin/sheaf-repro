import { formatPercent } from "@/lib/format";
import type { Results, V2Model } from "@/lib/results";
import { count, interval, pp } from "@/lib/text";

const ARMS = [
  { key: "M", label: "Sheaf", swatch: "sheaf" },
  { key: "B3_full", label: "Full ZCA", swatch: "zca" },
  { key: "B3_20", label: "ZCA", swatch: "zca20", width: true },
  { key: "B0", label: "Raw", swatch: "raw" },
] as const;

const GAPS = [
  { key: "B3_full_minus_M", label: "Full ZCA − sheaf" },
  { key: "M_minus_B3_20", label: "Sheaf − ZCA" },
  { key: "M_minus_B0", label: "Sheaf − raw" },
] as const;

type Split = "confirmatory" | "holdout";

function printed(proportion: number): number {
  return Number(formatPercent(proportion));
}

function seedCount(models: V2Model[], split: Split): number {
  const counts = models.flatMap((model) => GAPS.map((gap) => model[split].contrasts[gap.key].nSeeds));
  if (counts.length === 0 || new Set(counts).size !== 1) {
    throw new Error("The chart needs one shared seed count");
  }
  return counts[0];
}

function scaleFor(models: V2Model[], split: Split): number {
  const max = Math.max(
    ...models.flatMap((model) => GAPS.map((gap) => printed(model[split].contrasts[gap.key].ci95[1]))),
  );
  if (!(max > 0)) throw new Error("The interval scale is empty");
  return max;
}

function ModelCard({ model, split, scale, k }: { model: V2Model; split: Split; scale: number; k: string }) {
  const block = model[split];
  return (
    <article className="model-card">
      <h3>{model.label}</h3>
      <div className="bars">
        {ARMS.map((arm) => {
          const value = block.accuracies[arm.key];
          const label = "width" in arm ? `${arm.label} ${k}D` : arm.label;
          return (
            <div className="bar-row" key={arm.key}>
              <span className="bar-name">{label}</span>
              <span className="bar-track" aria-hidden="true">
                <span className={`bar-fill ${arm.swatch}`} style={{ width: `${formatPercent(value)}%` }} />
              </span>
              <span className="bar-value">{pp(value)}</span>
            </div>
          );
        })}
      </div>
      <div className="gaps">
        {GAPS.map((gap) => {
          const contrast = block.contrasts[gap.key];
          const lo = printed(contrast.ci95[0]);
          const hi = printed(contrast.ci95[1]);
          const mid = printed(contrast.estimate);
          const label = gap.key === "M_minus_B3_20" ? `Sheaf − ZCA ${k}D` : gap.label;
          return (
            <div className="gap" key={gap.key}>
              <div className="gap-top">
                <span>{label}</span>
                <span className="num">{interval(contrast)}</span>
              </div>
              <div className="gap-track" aria-hidden="true">
                <span
                  className="gap-span"
                  style={{ left: `${(lo / scale) * 100}%`, width: `${((hi - lo) / scale) * 100}%` }}
                />
                <span className="gap-mark" style={{ left: `${(mid / scale) * 100}%` }} />
              </div>
            </div>
          );
        })}
      </div>
    </article>
  );
}

export function ChartGrid({ results, split }: { results: Results; split: Split }) {
  const k = count(results.protocol.k);
  const scale = scaleFor(results.v2Models, split);
  const seeds = seedCount(results.v2Models, split);
  return (
    <div>
      <div className="legend" aria-hidden="true">
        <span><i className="swatch sheaf" /> Sheaf</span>
        <span><i className="swatch zca" /> Full ZCA</span>
        <span><i className="swatch zca20" /> ZCA {k}D</span>
        <span><i className="swatch raw" /> Raw</span>
      </div>
      <div className="chart-grid">
        {results.v2Models.map((model) => (
          <ModelCard key={model.id} model={model} split={split} scale={scale} k={k} />
        ))}
      </div>
      <p className="chart-note">
        Bars are percent accuracy, the mean of {count(seeds)} seeds. Each line is a paired gap in percentage points:
        the estimate, then the 95% interval. The v2 summary publishes those paired intervals and no per-arm whisker, so the bars
        do not carry one. The longest interval on this split sets the scale.
      </p>
    </div>
  );
}
