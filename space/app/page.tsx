import { Evidence } from "@/components/Evidence";
import { Hero } from "@/components/Hero";
import { Leace } from "@/components/Leace";
import { Limits } from "@/components/Limits";
import { Table2 } from "@/components/Table2";
import { loadResults } from "@/lib/results";

const NAV = [
  ["chart", "Chart"],
  ["table2", "Table 2 models"],
  ["leace", "LEACE"],
  ["limits", "Limits"],
  ["holds", "What holds"],
  ["numbers", "Numbers"],
  ["v1", "v1"],
  ["figures", "Figures"],
  ["reproduce", "Reproduce"],
] as const;

export default function Page() {
  const results = loadResults();
  return (
    <>
      <div className="top">
        <header className="site-header">
          <div className="frame header-row">
            <a className="wordmark" href="#story-title">
              Sheaf readout
            </a>
            <nav className="header-links" aria-label="Sources">
              <a href="/explain">Explainer</a>
              <a href={results.links.paper}>Paper</a>
              <a href={results.links.project}>Project</a>
              <a href={results.links.code}>Code</a>
              <a href={results.links.repo}>Repo</a>
            </nav>
          </div>
        </header>
        <div className="section-nav">
          <nav className="frame section-links" aria-label="On this page">
            {NAV.map(([id, label]) => (
              <a key={id} href={`#${id}`}>
                {label}
              </a>
            ))}
          </nav>
        </div>
      </div>
      <main className="frame">
        <Hero results={results} />
        <Table2 results={results} />
        <Leace results={results} />
        <Limits results={results} />
        <Evidence results={results} />
      </main>
    </>
  );
}
