import { Source } from "@/components/Source";
import { Term } from "@/components/Term";
import { classGapText, type Results } from "@/lib/results";
import { already, count, pp, termText } from "@/lib/text";

function band(center: number, lo: number, hi: number): string {
  return `${already(center)} [${already(lo)}, ${already(hi)}]`;
}

export function Leace({ results }: { results: Results }) {
  const terms = termText(results);
  const leace = results.leace;
  const paper = leace.gpt2.paperCheck;
  const hold = leace.gpt2.holdoutCi;
  const window = results.rules.p4WithinPp;
  if (hold[1] > paper.paperPp || hold[2] < paper.paperPp || Math.abs(hold[0] - paper.paperPp) > window) {
    throw new Error("The hold-out LEACE interval does not cover the paper’s raw number inside the recorded window");
  }
  if (paper.ci95Pp[0] > paper.paperPp || paper.ci95Pp[1] < paper.paperPp || Math.abs(paper.oursMeanPp - paper.paperPp) > window) {
    throw new Error("The confirmatory LEACE interval does not cover the paper’s raw number inside the recorded window");
  }
  const rows = [...leace.rows].sort((a, b) => a.label.localeCompare(b.label) || a.split.localeCompare(b.split));

  return (
    <section className="block" id="leace" aria-labelledby="leace-title">
      <div className="block-head">
        <h2 id="leace-title">The paper’s LEACE baseline is the raw state</h2>
        <p>
          The authors’ <Term label="LEACE" definition={terms.leace} /> eraser is the identity. Singular values below{" "}
          {already(results.rules.svdTol, 2)} are dropped, the concept they pass is empty, and the eraser returns the
          vector unchanged. “LEACE full-dim” is the raw hidden state.
        </p>
      </div>
      <div className="stat-row">
        <article>
          <p className="stat">{already(leace.eraserMeanRelChange, 0)}</p>
          <p>Mean relative change in held-out queries, across {count(leace.nRuns)} runs. The maximum change is {already(leace.eraserMaxRelChange, 0)}.</p>
        </article>
        <article>
          <p className="stat">{band(paper.oursMeanPp, paper.ci95Pp[0], paper.ci95Pp[1])}</p>
          <p>
            GPT-2 confirmatory accuracy of that raw state, against the paper’s {already(paper.paperPp, 1)}%. The
            seed-mean is {pp(leace.gpt2.confirmatorySeedMean)}%. The interval covers {already(paper.paperPp, 1)} and
            sits inside {already(results.rules.p4WithinPp, 0)} pp of it.
          </p>
        </article>
        <article>
          <p className="stat">{band(hold[0], hold[1], hold[2])}</p>
          <p>
            The same comparison on the hold-out. The seed-mean is {pp(leace.gpt2.holdoutSeedMean)}%. This interval also
            covers {already(paper.paperPp, 1)}.
          </p>
        </article>
      </div>
      <p className="prose">
        LEACE-full equals the raw state on every split below. The largest relative gap between the two class means is{" "}
        {classGapText(leace.maxClassMeanGap)}, on {leace.maxGapAt.label}, {leace.maxGapAt.split}. A second eraser
        conditions on the relation id. Its estimate is below the raw state on all {count(leace.relCells)} splits, and
        the interval lies entirely below zero on {count(leace.relIntervalsEntirelyBelowRaw)} of {count(leace.relCells)}.
      </p>
      <div className="scroll">
        <table className="nums">
          <caption>LEACE rerun. LEACE-full matches the raw state on every row.</caption>
          <thead>
            <tr>
              <th>Model</th>
              <th>Split</th>
              <th>Sheaf</th>
              <th>Raw</th>
              <th>LEACE-full</th>
              <th>Full ZCA</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.id}-${row.split}`}>
                <th scope="row">{row.label}</th>
                <td>{row.split === "confirmatory" ? "Confirmatory" : "Hold-out"}</td>
                <td>{pp(row.M)}</td>
                <td>{pp(row.B0)}</td>
                <td>{pp(row.LEACE_full)}</td>
                <td>{pp(row.B3_full)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Source>
        {leace.source} The {already(results.rules.svdTol, 2)} threshold is recorded in docs/LEACE.md. Seed-means and the
        interval centers differ: {pp(leace.gpt2.confirmatorySeedMean)} is the mean of the seed accuracies, and{" "}
        {already(paper.oursMeanPp)} is the center of the bootstrap interval.
      </Source>
    </section>
  );
}
