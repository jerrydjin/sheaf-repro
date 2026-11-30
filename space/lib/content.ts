import fs from "node:fs";
import path from "node:path";

/**
 * Prose lives in markdown so a later explainer can replace it without editing JSX.
 *
 * Drafts: `content/<section>.md`.
 * Override, first file that exists:
 *   1. `../docs/space_explainer.md` (repo path `docs/space_explainer.md`)
 *   2. `content/space_explainer.md`
 *
 * The override is split on headings. A heading matches a section when its text,
 * lowercased, is one of the aliases below. Unrecognized headings are ignored.
 * Sections the override does not contain keep the draft.
 *
 * Tokens such as `{{models.gpt2.pretrained.M.pct}}` are filled from the view
 * built in `lib/results.ts`. The numbers stay in `data/results.json`.
 */

export const SECTION_IDS = [
  "hero",
  "exploratory",
  "method",
  "preregistration",
  "reproduce",
  "figures",
] as const;

export type SectionId = (typeof SECTION_IDS)[number];

const ALIASES: Record<string, SectionId> = {
  hero: "hero",
  finding: "hero",
  "one-line finding": "hero",
  "the finding": "hero",
  exploratory: "exploratory",
  "post-hoc": "exploratory",
  "exploratory, post-hoc": "exploratory",
  "exploratory post-hoc": "exploratory",
  method: "method",
  methods: "method",
  arms: "method",
  preregistration: "preregistration",
  "pre-registration": "preregistration",
  "pre registration": "preregistration",
  "what the pre-registration said": "preregistration",
  "what the preregistration said": "preregistration",
  reproduce: "reproduce",
  "reproduce it": "reproduce",
  reproduction: "reproduce",
  figures: "figures",
  figure: "figures",
  "further results": "figures",
  slots: "figures",
};

function lookup(root: unknown, tokenPath: string): string | undefined {
  let current: unknown = root;
  for (const part of tokenPath.split(".")) {
    if (typeof current !== "object" || current === null || !(part in current)) return undefined;
    current = (current as Record<string, unknown>)[part];
  }
  if (typeof current === "string") return current;
  if (typeof current === "number" && Number.isFinite(current)) return String(current);
  return undefined;
}

export function interpolate(source: string, view: Record<string, unknown>, where: string): string {
  return source.replace(/\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g, (match, token: string) => {
    const value = lookup(view, token);
    if (value === undefined) {
      throw new Error(`${where}: unknown content token {{${token}}}`);
    }
    return value;
  });
}

function stripLeadingHeading(markdown: string): string {
  return markdown.replace(/^\s*#{1,3}\s+[^\n]+\n+/, "");
}

function parseOverride(markdown: string): Partial<Record<SectionId, string>> {
  const lines = markdown.split(/\r?\n/);
  const sections: Partial<Record<SectionId, string[]>> = {};
  let current: SectionId | null = null;
  const heading = /^(#{1,3})\s+(.+?)\s*#*\s*$/;
  for (const line of lines) {
    const match = heading.exec(line);
    if (match) {
      const key = match[2].trim().toLowerCase();
      current = ALIASES[key] ?? null;
      if (current && !sections[current]) sections[current] = [];
      continue;
    }
    if (current) sections[current]?.push(line);
  }
  const parsed: Partial<Record<SectionId, string>> = {};
  for (const id of SECTION_IDS) {
    const body = sections[id];
    if (!body) continue;
    const text = body.join("\n").trim();
    if (text) parsed[id] = text;
  }
  return parsed;
}

function readDraft(id: SectionId): string {
  const file = path.join(process.cwd(), "content", `${id}.md`);
  if (!fs.existsSync(file)) throw new Error(`Missing draft content file content/${id}.md`);
  return stripLeadingHeading(fs.readFileSync(file, "utf8")).trim();
}

export function loadContent(view: Record<string, unknown>): Record<SectionId, string> {
  const drafts = Object.fromEntries(SECTION_IDS.map((id) => [id, readDraft(id)])) as Record<SectionId, string>;
  const candidates = [
    path.join(process.cwd(), "..", "docs", "space_explainer.md"),
    path.join(process.cwd(), "content", "space_explainer.md"),
  ];
  for (const candidate of candidates) {
    if (!fs.existsSync(candidate)) continue;
    const override = parseOverride(fs.readFileSync(candidate, "utf8"));
    for (const id of SECTION_IDS) {
      if (override[id]) drafts[id] = override[id];
    }
    break;
  }
  return Object.fromEntries(
    SECTION_IDS.map((id) => [id, interpolate(drafts[id], view, `content:${id}`)]),
  ) as Record<SectionId, string>;
}
