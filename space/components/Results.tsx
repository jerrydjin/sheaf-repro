import { ResultsChart } from "@/components/ResultsChart";
import { formatNumber, formatSeeds, formatStat } from "@/lib/format";
import { modelHasStats, type ModelResult, type Results } from "@/lib/results";

function Cell({ stat }: { stat: { mean: number; sd: number } | undefined }) {
  if (!stat) {
    return (
      <span className="missing">
        —<span className="sr-only"> not reported</span>
      </span>
    );
  }
  return <span>{formatStat(stat)}</span>;
}

function PaperCell({ value }: { value: number | undefined }) {
  if (value === undefined) {
    return (
      <span className="missing">
        —<span className="sr-only"> not in the paper column</span>
      </span>
    );
  }
  return <span>{formatNumber(value)}</span>;
}

function ModelBlock({ model, results }: { model: ModelResult; results: Results }) {
  const seedText = model.seeds && model.seeds.length > 0 ? `seeds ${formatSeeds(model.seeds)}` : null;
  const factText = model.nFacts ? `${model.nFacts} facts` : null;
  const bits = [seedText, factText].filter(Boolean).join(", ");

  return (
    <div className="mt-8">
      <h3 className="text-lg font-semibold">{model.label}</h3>
      {bits ? <p className="mt-1 text-sm text-muted">{bits}. Mean ± standard deviation.</p> : null}
      <div className="chart-scroll mt-4">
        <table className="results-table">
          <caption>
            {model.label} retrieval, percent. The ± term and the chart whiskers are one standard deviation
            across the recorded seeds, not a confidence interval.
            {model.paper
              ? " The Table 2 column is the paper’s point value. Table 2 is a single run and reports no standard deviation."
              : ""}{" "}
            The pre-registered verdict is {results.verdict.label}. The comparison of B3 with M is exploratory
            and is kept in its own section.
          </caption>
          <thead>
            <tr>
              <th scope="col">Arm</th>
              <th scope="col">Table 2</th>
              <th scope="col">Pretrained</th>
              <th scope="col">Random weights</th>
            </tr>
          </thead>
          <tbody>
            {results.arms.map((arm) => (
              <tr key={arm.id}>
                <th scope="row" className="text-left font-normal">
                  <span className="arm-id">{arm.id}</span>
                  <span className="arm-name">{arm.name}</span>
                </th>
                <td className="whitespace-nowrap">
                  <PaperCell value={model.paper?.[arm.id]} />
                </td>
                <td className="whitespace-nowrap">
                  <Cell stat={model.pretrained?.[arm.id]} />
                </td>
                <td className="whitespace-nowrap">
                  <Cell stat={model.randomWeights?.[arm.id]} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
        <span className="inline-flex items-center gap-2">
          <span className="inline-block h-2 w-5 bg-ink" aria-hidden="true" />
          Pretrained
        </span>
        <span className="inline-flex items-center gap-2">
          <span className="inline-block h-2 w-5 bg-stone" aria-hidden="true" />
          Random weights
        </span>
        <span className="inline-flex items-center gap-2">
          <span className="inline-block h-3 w-px bg-oxide" aria-hidden="true" />
          Table 2 point value
        </span>
      </div>
      <ResultsChart model={model} arms={results.arms} />
    </div>
  );
}

export function Results({ results }: { results: Results }) {
  const reported = results.models.filter(modelHasStats);
  if (reported.length === 0) return null;

  return (
    <section id="results" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="results-title">
      <h2 id="results-title" className="section-title">
        Results
      </h2>
      <p className="max-w-3xl text-[1.02rem] leading-relaxed text-muted">
        Pretrained weights and a random-weights control. Every number in the table and the chart is read from{" "}
        <code className="text-[0.9em]">data/results.json</code>.
      </p>
      {reported.map((model) => (
        <ModelBlock key={model.id} model={model} results={results} />
      ))}
    </section>
  );
}
