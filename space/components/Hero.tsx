import { Markdown } from "@/components/Markdown";
import { formatNumber } from "@/lib/format";
import type { ModelResult, Results } from "@/lib/results";

export function Hero({
  finding,
  results,
  primary,
}: {
  finding: string;
  results: Results;
  primary: ModelResult;
}) {
  const paperM = primary.paper?.M;
  const paperB0 = primary.paper?.B0;

  return (
    <header className="grid items-start gap-8 border-b border-line pb-10 lg:grid-cols-[minmax(0,1fr)_17.5rem] lg:gap-12">
      <div>
        <p className="kicker text-oxide">Exploratory, post-hoc</p>
        <div className="mt-3">
          <Markdown source={finding} firstParagraphAs="h1" />
        </div>
        {paperM !== undefined && paperB0 !== undefined ? (
          <p className="mt-5 max-w-xl text-[0.98rem] leading-relaxed text-muted">
            Paper, Table 2, {primary.label}: sheaf H⁰ {formatNumber(paperM)}%, raw full embedding{" "}
            {formatNumber(paperB0)}%. {results.authors}, arXiv:{results.arxiv}
            {results.arxivVersion}.
          </p>
        ) : null}
      </div>
      <div>
        <p className="stamp">
          <span className="stamp-kicker">Pre-registered verdict</span>
          <span className="stamp-word">{results.verdict.label}</span>
        </p>
        <ul className="check-list">
          {results.verdict.checks.map((check) => (
            <li key={check}>{check}</li>
          ))}
        </ul>
      </div>
    </header>
  );
}
