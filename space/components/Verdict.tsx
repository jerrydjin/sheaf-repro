import { Source } from "@/components/Source";
import type { Results, V4PcSplitSummary, V4Stat } from "@/lib/results";
import { already, count } from "@/lib/text";

function signed(value: number, digits = 2): string {
  const prefix = value > 0 ? "+" : "";
  return `${prefix}${already(value, digits)}`;
}

function band(stat: V4Stat): string {
  return `${signed(stat.estimatePp)} [${signed(stat.ci95Pp[0])}, ${signed(stat.ci95Pp[1])}]`;
}

function seedBand(stat: V4Stat): string {
  return `[${signed(stat.seedCi95Pp[0])}, ${signed(stat.seedCi95Pp[1])}]`;
}

function SplitRows({ splitName, data }: { splitName: string; data: V4PcSplitSummary }) {
  const m8 = data.mean8Model;
  const frac = data.fracRemoved;
  return (
    <>
      <tr>
        <th scope="row" rowSpan={4}>
          {splitName}
        </th>
        <td>H⁰ − B0 (raw cosine / paper identity LEACE)</td>
        <td>{band(m8.h0MinusB0)}</td>
        <td>{seedBand(m8.h0MinusB0)}</td>
        <td>—</td>
        <td>0.0%</td>
      </tr>
      <tr>
        <td>H⁰ − working LEACE (Table-6 pair concept)</td>
        <td>{band(m8.h0MinusLeacePair)}</td>
        <td>{seedBand(m8.h0MinusLeacePair)}</td>
        <td>{signed(m8.leaceMinusB0.estimatePp)}</td>
        <td>{already(frac.LEACE_pair_full * 100, 1)}%</td>
      </tr>
      <tr>
        <td>H⁰ − top-1 PC removed (primary label-free baseline)</td>
        <td>{band(m8.h0MinusRmTop1)}</td>
        <td>{seedBand(m8.h0MinusRmTop1)}</td>
        <td>{signed(m8.rmTop1MinusB0.estimatePp)}</td>
        <td>{already(frac.B0_rm_top1 * 100, 1)}%</td>
      </tr>
      <tr>
        <td>H⁰ − top-2 PCs removed (secondary)</td>
        <td>{band(m8.h0MinusRmTop2)}</td>
        <td>{seedBand(m8.h0MinusRmTop2)}</td>
        <td>{signed(m8.rmTop2MinusB0.estimatePp)}</td>
        <td>{already(frac.B0_rm_top2 * 100, 1)}%</td>
      </tr>
    </>
  );
}

export function Verdict({ results }: { results: Results }) {
  const { v4 } = results;
  const nArch = count(results.paper.nArchitectures);
  const verdictUrl = `${results.links.repo}/blob/main/${v4.verdict.verdictDoc}`;

  return (
    <section className="block verdict-banner" id="verdict" aria-labelledby="verdict-title">
      <div className="block-head">
        <p className="eyebrow">
          Canonical entry verdict ·{" "}
          <a href={verdictUrl} rel="noreferrer" target="_blank">
            {v4.verdict.verdictDoc}
          </a>
        </p>
        <h2 id="verdict-title">
          Verdict: {v4.verdict.label} (scoped to the Table-2 headline comparison)
        </h2>
        <p>{v4.verdict.scope}</p>
      </div>

      <div className="verdict verdict-v2 verdict-canonical">
        <p className="verdict-kicker">Problem type</p>
        <p className="verdict-problem">{v4.verdict.problemType}</p>
        <p className="verdict-kicker verdict-subkicker">Canonical claim</p>
        <p className="verdict-claim">{v4.verdict.canonicalClaim}</p>
      </div>

      <div className="scroll">
        <table className="nums">
          <caption>
            8-model mean gap decomposition across all {nArch} Table 2 architectures (10 confirmatory seeds{" "}
            {results.protocol.confirmatorySeeds} and 10 hold-out seeds {results.protocol.holdoutSeeds} per model).
            Estimates and intervals in percentage points (pp). Fraction removed uses the paired observed denominator
            (arm − B0) / (H⁰ − B0).
          </caption>
          <thead>
            <tr>
              <th>Split</th>
              <th>Contrast (8-model mean)</th>
              <th>Estimate &amp; item-boot 95% CI (pp)</th>
              <th>Seed 95% t-CI (df = 9)</th>
              <th>Lift over B0 (pp)</th>
              <th>Fraction of H⁰ − B0 removed</th>
            </tr>
          </thead>
          <tbody>
            <SplitRows
              splitName={`Confirmatory (${results.protocol.confirmatorySeeds})`}
              data={v4.pcBaseline.confirmatory}
            />
            <SplitRows
              splitName={`Hold-out (${results.protocol.holdoutSeeds})`}
              data={v4.pcBaseline.holdout}
            />
          </tbody>
        </table>
      </div>
      <Source>{v4.source}</Source>
    </section>
  );
}
