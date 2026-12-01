import { Markdown } from "@/components/Markdown";
import { formatPercent, formatSeeds, roundHalfUp } from "@/lib/format";
import type { Results } from "@/lib/results";

export function RecordedV1({ prose, results }: { prose: string; results: Results }) {
  return (
    <section id="v1" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="v1-title">
      <p className="kicker text-muted">On record</p>
      <h2 id="v1-title" className="section-title mt-2">
        v1 pre-registration
      </h2>
      <Markdown source={prose} />
      <div className="chart-scroll mt-6">
        <table className="results-table">
          <caption>
            GPT-2, seeds {formatSeeds(results.protocol.v1Seeds)}, {results.protocol.nFacts} facts. Mean ± standard deviation, in
            percent, rounded to one decimal as in the harness results table. B3 is ZCA whitening. On this run the shrinkage was
            chosen from a train-only grid. This is not the v2 decision table. Pretrained source:{" "}
            runtime/results/whitening_harness_20261130T090037Z.json. Random weights:{" "}
            runtime/results/whitening_harness_20261130T091420Z.json.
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
            {results.v1Arms.map((arm) => {
              const paper = arm.id === "M" ? results.paper.M : arm.id === "B0" ? results.paper.B0 : undefined;
              const pretrained = results.v1.pretrained[arm.id];
              const randomWeights = results.v1.randomWeights[arm.id];
              return (
                <tr key={arm.id}>
                  <th scope="row">
                    <span className="arm-id">{arm.id}</span>
                    <span className="arm-name">{arm.name}</span>
                  </th>
                  <td>{paper === undefined ? "—" : roundHalfUp(paper, 1)}</td>
                  <td>
                    {formatPercent(pretrained.mean, 1)} ± {formatPercent(pretrained.sd, 1)}
                  </td>
                  <td>
                    {formatPercent(randomWeights.mean, 1)} ± {formatPercent(randomWeights.sd, 1)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
