import { Source } from "@/components/Source";
import { table2Scope, type Results } from "@/lib/results";
import { already, count, listText, pp } from "@/lib/text";

function edgeChoice(results: Results): string {
  return results.v2Models
    .map((model) => {
      const counts = model.confirmatory.edgeDimCounts ?? {};
      const seeds = model.confirmatory.contrasts.M_minus_B0.nSeeds;
      const total = Object.values(counts).reduce((sum, value) => sum + value, 0);
      if (total !== seeds) {
        throw new Error(`${model.label} edge-dimension counts do not cover its seeds`);
      }
      const parts = Object.entries(counts)
        .sort((a, b) => Number(b[0]) - Number(a[0]))
        .map(([dim, n]) => `${dim} on ${count(n)}`);
      return `${model.label} ${parts.join(" and ")} of ${count(seeds)}`;
    })
    .join("; ");
}

export function Limits({ results }: { results: Results }) {
  const models = count(results.v2Models.length);
  const architectures = count(results.paper.nArchitectures);
  const scope = table2Scope(results);
  if (scope.run.length === 0) throw new Error("no pre-registered model is in Table 2");
  const inTable = listText(scope.run.map((model) => model.label));
  const roster = new Set(results.paper.table2Models.map((model) => model.hubId));
  const v2InTable = results.v2Models.filter((model) => roster.has(model.hubId)).map((model) => model.label);
  return (
    <section className="block" id="limits" aria-labelledby="limits-title">
      <div className="block-head">
        <h2 id="limits-title">Limits</h2>
        <p>Four bounds on what these runs can say. Each one is in the notes.</p>
      </div>
      <div className="limit-grid">
        <article>
          {results.v3 ? (
            <>
              <h3>
                {count(scope.run.length)} of {architectures} Table 2 models
              </h3>
              <p>
                v2 ran {listText(results.v2Models.map((model) => model.label))}. Only {listText(v2InTable)} of those{" "}
                {v2InTable.length === 1 ? "is" : "are"} in Table 2; the others are smaller models the paper does not
                report. v3 ran {listText(results.v3.models.map((model) => model.label))}.{" "}
                {results.v3b ? <>v3b ran {listText(results.v3b.models.map((model) => model.label))}. </> : null}
                {scope.notRun.length > 0 ? (
                  <>
                    The other {count(scope.notRun.length)}, {listText(scope.notRun.map((model) => model.label))},{" "}
                    {scope.notRun.every((model) => model.gated) ? "are gated on Hugging Face and " : ""}have not been
                    run{results.v3b && results.v3b.notRun.length > 0 ? " (access still pending when v3b started)" : ""}.{" "}
                  </>
                ) : null}
                The paper’s mean of {already(results.paper.meanGapPp, 1)} pp is 16.48 pp on our confirmatory runs
                (`scripts/headline_contrasts.py`). The largest Table 2 cell gap is 4.99 pp, not about 2.
              </p>
            </>
          ) : (
            <>
              <h3>
                Only {inTable} {scope.run.length === 1 ? "is" : "are"} in Table 2
              </h3>
              <p>
                The pre-registration ran {models} models: {listText(results.v2Models.map((model) => model.label))}. Of
                the paper’s {architectures} Table 2 architectures, only {inTable} {scope.run.length === 1 ? "is" : "are"}{" "}
                among them; {listText(scope.extra.map((model) => model.label))} are smaller models the paper does not
                report. The other {count(scope.notRun.length)} Table 2 models,{" "}
                {listText(scope.notRun.map((model) => model.label))}, have not been run yet. This page will be updated if
                those runs land. The paper’s mean of {already(results.paper.meanGapPp, 1)} pp is computed in
                scripts/headline_contrasts.py once every Table 2 model is present.
              </p>
            </>
          )}
        </article>
        <article>
          <h3>{results.protocol.weightDtype} weights</h3>
          <p>
            Pooling is {results.protocol.poolingDtype}. Recomputed arms match the stored v2 accuracies on{" "}
            {count(results.caveats.exactMatchSeeds)} of {count(results.caveats.comparedSeeds)} seeds. The others differ
            by {count(results.caveats.itemDiffLo)} to {count(results.caveats.itemDiffHi)} items out of about{" "}
            {count(results.caveats.itemsAbout)}. The largest accuracy gap is {pp(results.leace.maxAbsDiffVsStoredV2)} pp,
            on {results.leace.maxMatchAt.label}, {results.leace.maxMatchAt.split}.
          </p>
        </article>
        <article>
          <h3>The edge-dimension sweep was not redone</h3>
          <p>
            The sheaf uses the validation-chosen edge dimension recorded for each v2 seed. On the confirmatory seeds:{" "}
            {edgeChoice(results)}.
          </p>
        </article>
        <article>
          <h3>
            Seed {count(results.rules.paperSeed)} is not in {results.v3 ? "the v2 runs" : "this run"}
          </h3>
          <p>
            The paper used seed {count(results.rules.paperSeed)}. These numbers are means of seeds{" "}
            {results.protocol.confirmatorySeeds}, and of seeds {results.protocol.holdoutSeeds} on the hold-out.
            {results.v3
              ? ` v3${results.v3b ? " and v3b add" : " adds"} seed ${count(results.rules.paperSeed)} for ${results.v3b ? "their" : "its four"} models as a single-seed check; it is not an input to any rule.`
              : ""}
          </p>
        </article>
      </div>
      <article>
        <h3>Disclosure</h3>
        <p>
          v1’s pre-registration and the first results share commit e44da0e. The v2 pre-registration landed just after
          the exploratory sweep. v3 and v3b predate their runs on the feature branches; the main squashes also contain
          the results. Weights are fp16, and a 4-bit paper setting was not run. The hold-out reuses the same
          CounterFact loader and fact pool. Full ZCA saturates with random weights on the four v2 architectures. Seed
          42 is a single-seed check in v3 and v3b.
        </p>
      </article>
      <Source>
        Table 2 roster: paper.table2Models in data/results.json, from arXiv 2610.17117 v3. docs/LEACE.md Caveats, including the seed counts {count(results.caveats.exactMatchSeeds)} of{" "}
        {count(results.caveats.comparedSeeds)} and the item differences. The {pp(results.leace.maxAbsDiffVsStoredV2)} pp
        maximum is diag.v2_match_max_abs in runtime/v2_leace/summary.json. Edge dimensions: runtime/v2/summary.json.
      </Source>
    </section>
  );
}
