import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type MarkdownProps = {
  source: string;
  firstParagraphAs?: "p" | "h1";
};

export function Markdown({ source, firstParagraphAs = "p" }: MarkdownProps) {
  let firstParagraph = true;

  return (
    <div className="prose-note">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: ({ children }) => {
            if (firstParagraph && firstParagraphAs === "h1") {
              firstParagraph = false;
              return <h1 className="hero-title">{children}</h1>;
            }
            firstParagraph = false;
            return <p>{children}</p>;
          },
          a: ({ href, children }) => {
            if (!href) return <>{children}</>;
            const external = href.startsWith("http");
            return (
              <a href={href} rel={external ? "noreferrer" : undefined} target={external ? "_blank" : undefined}>
                {children}
              </a>
            );
          },
        }}
      >
        {source}
      </ReactMarkdown>
    </div>
  );
}
