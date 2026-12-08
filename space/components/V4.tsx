import { Source } from "@/components/Source";
import { SplitView } from "@/components/SplitView";
import type { Results, V4PcModel, V4PcSplitSummary, V4Stat } from "@/lib/results";
import { already, count } from "@/lib/text";

function signed(value: number, digits = 2): string {
  const prefix = value > 0 ? "+" : "";
  return `${prefix}${already(value, digits)}`;
}

function itemBand(stat: V4Stat): string {
  return `${signed(stat.estimatePp)} [${signed(stat.ci95Pp[0])}, ${signed(stat.ci95Pp[1])}]`;
}

function seedBand(stat: V4Stat): string {
  return `[${signed(stat.seedCi95Pp[0])}, ${signed(stat.seedCi95Pp[1])}]`;
}

function pctPair(pair: [number, number]): string {
  return `[${signed(pair[0])}, ${signed(pair[1])}]`;
}

function PcTable({
  models,
  summary,
  split,
  title,
}: {
  models: V4PcModel[];
  summary: V4PcSplitSummary;
  split: "confirmatory" | "holdout";
  title: string;
}) {
  const m8 = summary.mean8Model;
  const m6 = summary.mean6Model;
  return (
    <div className="scroll">
      <table className="nums">
        <caption>{title}</caption>
        <thead>
          <tr>
            <th>Model</th>
            <th>H⁰ 20D (%)</th>
            <th>B0 raw (%)</th>
            <th>Working LEACE (%)</th>
            <th>rm_top1 (%)</th>
            <th>rm_top2 (%)</th>
            <th>H⁰ − rm_top1 item CI (pp)</th>
            <th>Seed 95% t-CI (df = 9)</th>
          </tr>
        </thead>
        <tbody>
          {models.map((model) => {
            const row = model[split];
            const acc = row.accuracyPct;
            return (
              <tr key={`${model.hubId}-${split}`}>
                <th scope="row">
                  {model.label}
                  {!model.inSixModelSubset ? " *" : ""}
                </th>
                <td>{already(acc.M_authors, 2)}</td>
                <td>{already(acc.B0, 2)}</td>
                <td>{already(acc.LEACE_pair_full, 2)}</td>
                <td>{already(acc.B0_rm_top1, 2)}</td>
                <td>{already(acc.B0_rm_top2, 2)}</td>
                <td>{itemBand(row.h0MinusRmTop1)}</td>
                <td>{seedBand(row.h0MinusRmTop1)}</td>
              </tr>
            );
          })}
          <tr>
            <th scope="row">8-model mean</th>
            <td>{already(m8.accuracyPct.M_authors, 2)}</td>
            <td>{already(m8.accuracyPct.B0, 2)}</td>
            <td>{already(m8.accuracyPct.LEACE_pair_full, 2)}</td>
            <td>{already(m8.accuracyPct.B0_rm_top1, 2)}</td>
            <td>{already(m8.accuracyPct.B0_rm_top2, 2)}</td>
            <td>{itemBand(m8.h0MinusRmTop1)}</td>
            <td>{seedBand(m8.h0MinusRmTop1)}</td>
          </tr>
          <tr>
            <th scope="row">6-model out-of-sample mean</th>
            <td>—</td>
            <td>—</td>
            <td>—</td>
            <td>—</td>
            <td>—</td>
            <td>{itemBand(m6.h0MinusRmTop1)}</td>
            <td>{seedBand(m6.h0MinusRmTop1)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

export function V4({ results }: { results: Results }) {
  const { realLeace, pcBaseline } = results.v4;
  const rlC = realLeace.confirmatory;
  const rlH = realLeace.holdout;
  const pcC = pcBaseline.confirmatory;
  const pcH = pcBaseline.holdout;
  const nModels = count(pcBaseline.models.length);
  const k = count(results.protocol.k);
  const olmo = pcBaseline.models.find((m) => m.hubId === "allenai/OLMo-2-1124-7B");
  const llama2 = pcBaseline.models.find((m) => m.hubId === "meta-llama/Llama-2-7b-hf");
  const llama3 = pcBaseline.models.find((m) => m.hubId === "meta-llama/Meta-Llama-3-8B");
  if (!olmo || !llama2 || !llama3) {
    throw new Error("v4.pcBaseline.models is missing expected Table 2 models");
  }

  return (
    <section className="block" id="v4" aria-labelledby="v4-title">
      <div className="block-head">
        <h2 id="v4-title">v4: working LEACE and label-free PC removal</h2>
        <p>
          Because Table 2’s LEACE arm is the identity map (an official-code bug), the paper’s{" "}
          {signed(realLeace.paperMeanDeltaPp, 1)} pp headline is a margin over raw full-state cosine (observed{" "}
          {signed(rlC.meanIdentityArm.estimatePp)} / {signed(rlH.meanIdentityArm.estimatePp)} pp across all {nModels}{" "}
          Table 2 models). Two pre-registered v4 follow-ups replace that broken baseline with a working LEACE eraser
          and with a label-free top-PC projection.
        </p>
      </div>

      <div className="stat-row">
        <article>
          <p className="stat">
            {signed(rlC.meanPrimary.estimatePp)} / {signed(rlH.meanPrimary.estimatePp)} pp
          </p>
          <p>
            <strong>Working LEACE (Table-6 pair concept):</strong> 8-model mean H⁰ − LEACE_pair_full on confirmatory
            ({itemBand(rlC.meanPrimary)}; seed t-CI {seedBand(rlC.meanPrimary)}) and hold-out (
            {itemBand(rlH.meanPrimary)}; seed t-CI {seedBand(rlH.meanPrimary)}). Both intervals exclude{" "}
            {already(realLeace.paperMeanDeltaPp, 1)} pp (pre-registered rule label: <code>{realLeace.verdict}</code>).
            Concept-dependent: canonical-vs-other ({signed(rlC.meanCanon.estimatePp)} /{" "}
            {signed(rlH.meanCanon.estimatePp)} pp) and relation ({signed(rlC.meanRel.estimatePp)} /{" "}
            {signed(rlH.meanRel.estimatePp)} pp) concepts are labelled <code>{realLeace.sensitivityVerdicts.canon}</code>{" "}
            and <code>{realLeace.sensitivityVerdicts.rel}</code> under the same rule. At matched {k}D, H⁰ beats
            LEACE_pair_20 by {signed(rlC.meanPair20.estimatePp)} / {signed(rlH.meanPair20.estimatePp)} pp.
          </p>
        </article>
        <article>
          <p className="stat">
            {signed(pcC.mean8Model.h0MinusRmTop1.estimatePp)} / {signed(pcH.mean8Model.h0MinusRmTop1.estimatePp)} pp
          </p>
          <p>
            <strong>Label-free top-1-PC removal (B0_rm_top1):</strong> removes{" "}
            {already(pcC.fracRemoved.B0_rm_top1 * 100, 1)}% confirmatory /{" "}
            {already(pcH.fracRemoved.B0_rm_top1 * 100, 1)}% hold-out of the observed H⁰ − B0 gap (compared with{" "}
            {already(pcC.fracRemoved.LEACE_pair_full * 100, 1)}% /{" "}
            {already(pcH.fracRemoved.LEACE_pair_full * 100, 1)}% for working LEACE). Both item-bootstrap and seed t-CI
            uppers sit below the pre-registered threshold T = {already(pcBaseline.thresholdPp, 2)} pp (mechanical rule
            label: <code>{pcBaseline.verdict}</code>; 6-model out-of-sample mean{" "}
            {signed(pcC.mean6Model.h0MinusRmTop1.estimatePp)} / {signed(pcH.mean6Model.h0MinusRmTop1.estimatePp)} pp).
          </p>
        </article>
        <article>
          <p className="stat">
            {pctPair(pcC.archLevelTCi95Pp)} / {pctPair(pcH.archLevelTCi95Pp)}
          </p>
          <p>
            <strong>Architecture-level 95% Student-t CI (df = 7):</strong> crosses T ={" "}
            {already(pcBaseline.thresholdPp, 2)} pp on both splits. 20-D H⁰ still beats B0_rm_top1 on{" "}
            {count(pcBaseline.perModelCounts.h0BetterBothSplits)} of {nModels} models across both splits, loses on{" "}
            {llama2.label} ({signed(llama2.confirmatory.h0MinusRmTop1.estimatePp)} /{" "}
            {signed(llama2.holdout.h0MinusRmTop1.estimatePp)} pp), and ties {llama3.label} (
            {signed(llama3.confirmatory.h0MinusRmTop1.estimatePp)} / {signed(llama3.holdout.h0MinusRmTop1.estimatePp)}{" "}
            pp).
          </p>
        </article>
      </div>

      <SplitView
        aLabel={`Confirmatory · seeds ${results.protocol.confirmatorySeeds}`}
        bLabel={`Hold-out · seeds ${results.protocol.holdoutSeeds}`}
        a={
          <PcTable
            models={pcBaseline.models}
            summary={pcC}
            split="confirmatory"
            title="v4 PC-baseline per-model accuracies (%) and H⁰ − B0_rm_top1 contrasts (pp), confirmatory seeds 0–9. * Models seen in exploratory controls (excluded from 6-model out-of-sample mean)."
          />
        }
        b={
          <PcTable
            models={pcBaseline.models}
            summary={pcH}
            split="holdout"
            title="v4 PC-baseline per-model accuracies (%) and H⁰ − B0_rm_top1 contrasts (pp), hold-out seeds 100–109. * Models seen in exploratory controls (excluded from 6-model out-of-sample mean)."
          />
        }
      />

      <div className="limit-grid v4-limits">
        <article>
          <h3>Architecture heterogeneity &amp; interval dependence</h3>
          <p>
            Across the {nModels} models, the architecture-level t-CI ({pctPair(pcC.archLevelTCi95Pp)} confirmatory,{" "}
            {pctPair(pcH.archLevelTCi95Pp)} hold-out) crosses T = {already(pcBaseline.thresholdPp, 2)} pp, so{" "}
            <code>{pcBaseline.verdict}</code> is a fixed-set summary, not an inferential bound over architectures.
            Item-bootstrap CIs also treat queries and models as independent on shared CounterFact templates, and{" "}
            {olmo.label} has no dominant PC (PC1 variance share {already(olmo.confirmatory.pc1VarShare * 100, 1)}% /{" "}
            {already(olmo.holdout.pc1VarShare * 100, 1)}%).
          </p>
        </article>
        <article>
          <h3>Data-dependent baseline &amp; projection fragility</h3>
          <p>
            B0_rm_top1 was chosen after exploratory controls on GPT-2 and Llama-2-7B (docs/V4_CONTROLS.md), where naive
            mean-centring collapsed accuracy and removing the exact fit-row mean direction gave only a small lift.
            B0_rm_top1 is a specific uncentred top-PC projection, not a generic anisotropy fix; GPT-2 and Llama-2-7B are
            excluded from the 6-model out-of-sample subset.
          </p>
        </article>
        <article>
          <h3>Asymmetric width, single layer &amp; concept dependence</h3>
          <p>
            Full-dimension B0_rm_top1, working LEACE, and B3_full are compared against {k}-D H⁰ (matching Table 2’s
            arena); no matched-{k}D PC-removed baseline was run. All runs test layer {results.protocol.layerFactor} L on
            hard same-relation CounterFact only, and working LEACE depends on the erased concept (canonical and relation
            concepts would be labelled <code>{realLeace.sensitivityVerdicts.canon}</code> /{" "}
            <code>{realLeace.sensitivityVerdicts.rel}</code>).
          </p>
        </article>
        <article>
          <h3>Scope &amp; pre-registration deviations</h3>
          <p>
            The scoped <code>{results.v4.verdict.label}</code> label applies only to the Table-2 headline comparison,
            not matched-{k}D retrieval or the paper’s H¹ / causal-ablation / harmonic-mass / steering contributions.
            Minor prereg timeline and logging deviations are recorded in docs/VERDICT.md, docs/V4_REAL_LEACE.md, and
            docs/V4_PCBASELINE.md.
          </p>
        </article>
      </div>

      <Source>
        {realLeace.source} {pcBaseline.source} Canonical scope and known limits: {results.v4.verdict.verdictDoc}.
      </Source>
    </section>
  );
}
