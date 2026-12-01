import { Markdown } from "@/components/Markdown";
import { roundHalfUp } from "@/lib/format";
import type { Results } from "@/lib/results";

export function Hero({ finding, results }: { finding: string; results: Results }) {
  return (
    <header className="grid items-start gap-8 border-b border-line pb-10 lg:grid-cols-[minmax(0,1fr)_18.5rem] lg:gap-12">
      <div>
        <p className="kicker text-oxide">v2 pre-registration</p>
        <div className="mt-3">
          <Markdown source={finding} firstParagraphAs="h1" />
        </div>
        <p className="mt-5 max-w-xl text-[0.98rem] leading-relaxed text-muted">
          Paper, Table 2, GPT-2: sheaf H⁰ {roundHalfUp(results.paper.M, 1)}%, raw full state{" "}
          {roundHalfUp(results.paper.B0, 1)}%. {results.authors}, arXiv:{results.arxiv}
          {results.arxivVersion}.
        </p>
      </div>
      <div className="stamp-stack">
        <p className="stamp">
          <span className="stamp-kicker">v2 pre-registration</span>
          <span className="stamp-word">{results.verdicts.v2.label}</span>
        </p>
        <p className="stamp">
          <span className="stamp-kicker">v1 pre-registration</span>
          <span className="stamp-word">{results.verdicts.v1.label}</span>
        </p>
        <ul className="check-list">
          <li>
            P2 fails on {results.verdicts.v2.nP2FailConfirmatory} of {results.v2Models.length} and{" "}
            {results.verdicts.v2.nP2FailHoldout} of {results.v2Models.length}
          </li>
          <li>v1 stays {results.verdicts.v1.label}, and Table 2 is {results.verdicts.v1.reproduction}</li>
        </ul>
      </div>
    </header>
  );
}
