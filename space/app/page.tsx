import { Figures } from "@/components/Figures";
import { Hero } from "@/components/Hero";
import { Markdown } from "@/components/Markdown";
import { Results } from "@/components/Results";
import { loadContent } from "@/lib/content";
import { loadFigureIndex } from "@/lib/figures";
import { loadResults } from "@/lib/results";

const NAV = [
  ["results", "Results"],
  ["exploratory", "Exploratory"],
  ["method", "Method"],
  ["preregistration", "Pre-registration"],
  ["figures", "Figures"],
  ["reproduce", "Reproduce"],
] as const;

export default function Page() {
  const files = loadFigureIndex();
  const results = loadResults();
  const content = loadContent(results.view);
  const primary = results.models.find((model) => model.id === "gpt2");
  if (!primary) throw new Error("gpt2 is required");

  return (
    <>
      <header className="site-header border-b border-line">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-end justify-between gap-x-8 gap-y-3 px-5 py-4">
          <div>
            <p className="kicker text-muted">{results.venue}</p>
            <p className="mt-1 font-serif text-lg leading-tight">
              {results.title}
            </p>
          </div>
          <nav className="flex flex-wrap gap-x-4 gap-y-1 text-sm" aria-label="Sources">
            <a href={results.links.paper}>Paper</a>
            <a href={results.links.project}>Project</a>
            <a href={results.links.code}>Authors’ code</a>
            <a href={results.links.repo}>Repo</a>
          </nav>
        </div>
      </header>
      <nav className="section-nav border-b border-line" aria-label="Sections">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap gap-x-5 gap-y-1 px-5 py-2 text-sm text-muted">
          {NAV.map(([id, label]) => (
            <a key={id} href={`#${id}`}>
              {label}
            </a>
          ))}
        </div>
      </nav>
      <main className="mx-auto w-full max-w-6xl px-5 pb-20">
        <div className="pt-10">
          <Hero finding={content.hero} results={results} primary={primary} />
        </div>
        <Results results={results} />
        <section id="exploratory" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="exploratory-title">
          <p className="kicker text-oxide">Post-hoc</p>
          <h2 id="exploratory-title" className="section-title mt-2">
            Exploratory
          </h2>
          <Markdown source={content.exploratory} />
        </section>
        <section id="method" className="scroll-mt-8 border-b border-line py-12" aria-labelledby="method-title">
          <h2 id="method-title" className="section-title">
            Method
          </h2>
          <Markdown source={content.method} />
        </section>
        <section
          id="preregistration"
          className="scroll-mt-8 border-b border-line py-12"
          aria-labelledby="preregistration-title"
        >
          <h2 id="preregistration-title" className="section-title">
            What the pre-registration said
          </h2>
          <Markdown source={content.preregistration} />
        </section>
        <Figures intro={content.figures} results={results} files={files} />
        <section id="reproduce" className="scroll-mt-8 py-12" aria-labelledby="reproduce-title">
          <h2 id="reproduce-title" className="section-title">
            Reproduce it
          </h2>
          <Markdown source={content.reproduce} />
          <p className="mt-8 text-sm text-muted">
            <a className="underline" href={results.links.paper}>
              Paper, arXiv:{results.arxiv}
            </a>
            {" · "}
            <a className="underline" href={results.links.project}>
              Project page
            </a>
            {" · "}
            <a className="underline" href={results.links.code}>
              Authors’ code
            </a>
            {" · "}
            <a className="underline" href={results.links.repo}>
              This repo
            </a>
          </p>
        </section>
      </main>
    </>
  );
}
