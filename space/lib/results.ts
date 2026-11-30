import fs from "node:fs";
import path from "node:path";
import { formatNumber, formatPercentStat, formatSeeds, formatStat } from "@/lib/format";

export type Stat = { mean: number; sd: number };

export type Arm = {
  id: string;
  name: string;
};

export type ModelResult = {
  id: string;
  label: string;
  seeds?: number[];
  nFacts?: number;
  randomWeightsControl?: boolean;
  paper?: Record<string, number>;
  pretrained: Record<string, Stat> | null;
  randomWeights: Record<string, Stat> | null;
  image?: string;
};

export type SeriesSpec = { key: string; label: string };

export type Point = Record<string, string | number>;

export type ModelSlot = {
  id: string;
  type: "models";
  title: string;
  detail: string;
  modelIds: string[];
};

export type SeriesSlot = {
  id: string;
  type: "series";
  title: string;
  detail: string;
  image: string;
  kind: "lines" | "bars";
  xKey: string;
  series: SeriesSpec[];
  points: Point[] | null;
};

export type Slot = ModelSlot | SeriesSlot;

export type Results = {
  title: string;
  authors: string;
  arxiv: string;
  arxivVersion: string;
  venue: string;
  links: {
    paper: string;
    project: string;
    code: string;
    repo: string;
  };
  verdict: {
    label: string;
    checks: string[];
  };
  protocol: {
    command: string;
    randomWeightsFlag: string;
    summary: string;
    randomWeightsCommand: string;
  };
  arms: Arm[];
  models: ModelResult[];
  slots: Slot[];
  view: Record<string, unknown>;
};

const REQUIRED_ARMS = ["M", "B0", "B1", "B2", "B3"] as const;

function fail(message: string): never {
  throw new Error(`data/results.json: ${message}`);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readString(source: Record<string, unknown>, key: string, where: string): string {
  const value = source[key];
  if (typeof value !== "string" || value.trim() === "") fail(`${where}.${key} must be a non-empty string`);
  return value;
}

function readNumber(value: unknown, where: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) fail(`${where} must be a finite number`);
  return value;
}

function readStat(value: unknown, where: string): Stat {
  if (!isRecord(value)) fail(`${where} must be { mean, sd }`);
  const mean = readNumber(value.mean, `${where}.mean`);
  const sd = readNumber(value.sd, `${where}.sd`);
  if (mean < 0 || mean > 100) fail(`${where}.mean is outside 0–100`);
  if (sd < 0) fail(`${where}.sd must be ≥ 0`);
  return { mean, sd };
}

function readStatMap(value: unknown, where: string): Record<string, Stat> | null {
  if (value === null) return null;
  if (!isRecord(value)) fail(`${where} must be an object or null`);
  const stats: Record<string, Stat> = {};
  for (const [arm, stat] of Object.entries(value)) {
    stats[arm] = readStat(stat, `${where}.${arm}`);
  }
  return stats;
}

function readPaper(value: unknown, where: string): Record<string, number> | undefined {
  if (value === undefined) return undefined;
  if (!isRecord(value)) fail(`${where} must be an object of arm → number`);
  const paper: Record<string, number> = {};
  for (const [arm, score] of Object.entries(value)) {
    const number = readNumber(score, `${where}.${arm}`);
    if (number < 0 || number > 100) fail(`${where}.${arm} is outside 0–100`);
    paper[arm] = number;
  }
  return paper;
}

function readPoints(value: unknown, slot: { xKey: string; series: SeriesSpec[] }, where: string): Point[] | null {
  if (value === null) return null;
  if (!Array.isArray(value)) fail(`${where}.points must be an array or null`);
  return value.map((point, index) => {
    if (!isRecord(point)) fail(`${where}.points[${index}] must be an object`);
    const x = point[slot.xKey];
    if (typeof x !== "string" && typeof x !== "number") {
      fail(`${where}.points[${index}].${slot.xKey} must be a string or number`);
    }
    const next: Point = { [slot.xKey]: x };
    for (const series of slot.series) {
      next[series.key] = readNumber(point[series.key], `${where}.points[${index}].${series.key}`);
      const sdKey = `${series.key}Sd`;
      if (point[sdKey] !== undefined) next[sdKey] = readNumber(point[sdKey], `${where}.points[${index}].${sdKey}`);
    }
    return next;
  });
}

function readSlot(value: unknown, index: number): Slot {
  if (!isRecord(value)) fail(`slots[${index}] must be an object`);
  const type = readString(value, "type", `slots[${index}]`);
  const id = readString(value, "id", `slots[${index}]`);
  const title = readString(value, "title", `slots[${index}]`);
  const detail = readString(value, "detail", `slots[${index}]`);
  if (type === "models") {
    if (!Array.isArray(value.modelIds) || value.modelIds.some((item) => typeof item !== "string")) {
      fail(`slots[${index}].modelIds must be a string array`);
    }
    return { id, type, title, detail, modelIds: value.modelIds };
  }
  if (type !== "series") fail(`slots[${index}].type must be "models" or "series"`);
  const kind = value.kind;
  if (kind !== "lines" && kind !== "bars") fail(`slots[${index}].kind must be "lines" or "bars"`);
  if (!Array.isArray(value.series)) fail(`slots[${index}].series must be an array`);
  const series = value.series.map((item, seriesIndex) => {
    if (!isRecord(item)) fail(`slots[${index}].series[${seriesIndex}] must be an object`);
    return {
      key: readString(item, "key", `slots[${index}].series[${seriesIndex}]`),
      label: readString(item, "label", `slots[${index}].series[${seriesIndex}]`),
    };
  });
  const xKey = readString(value, "xKey", `slots[${index}]`);
  return {
    id,
    type: "series",
    title,
    detail,
    image: readString(value, "image", `slots[${index}]`),
    kind,
    xKey,
    series,
    points: readPoints(value.points, { xKey, series }, `slots[${index}]`),
  };
}

function statFields(stat: Stat | undefined): Record<string, string> | null {
  if (!stat) return null;
  return {
    mean: formatNumber(stat.mean),
    sd: formatNumber(stat.sd),
    text: formatStat(stat),
    pct: formatPercentStat(stat),
  };
}

function conditionView(stats: Record<string, Stat> | null, arms: Arm[]): Record<string, unknown> {
  const view: Record<string, unknown> = {};
  for (const arm of arms) view[arm.id] = statFields(stats?.[arm.id]);
  return view;
}

function buildView(results: Omit<Results, "view">): Record<string, unknown> {
  const models: Record<string, unknown> = {};
  for (const model of results.models) {
    const paper: Record<string, string> = {};
    for (const [arm, value] of Object.entries(model.paper ?? {})) {
      paper[arm] = formatNumber(value);
    }
    models[model.id] = {
      label: model.label,
      seeds: model.seeds ? formatSeeds(model.seeds) : "",
      nFacts: model.nFacts === undefined ? "" : String(model.nFacts),
      paper,
      pretrained: conditionView(model.pretrained, results.arms),
      random: conditionView(model.randomWeights, results.arms),
    };
  }
  return {
    verdict: { label: results.verdict.label },
    protocol: {
      command: results.protocol.command,
      randomWeightsFlag: results.protocol.randomWeightsFlag,
      randomWeightsCommand: results.protocol.randomWeightsCommand,
      summary: results.protocol.summary,
    },
    models,
  };
}

export function modelHasStats(model: ModelResult): boolean {
  return Object.keys(model.pretrained ?? {}).length > 0 || Object.keys(model.randomWeights ?? {}).length > 0;
}

export function loadResults(): Results {
  const file = path.join(process.cwd(), "data", "results.json");
  const parsed: unknown = JSON.parse(fs.readFileSync(file, "utf8"));
  if (!isRecord(parsed)) fail("root must be an object");

  const linksRaw = parsed.links;
  if (!isRecord(linksRaw)) fail("links must be an object");
  const verdictRaw = parsed.verdict;
  if (!isRecord(verdictRaw)) fail("verdict must be an object");
  const checks = verdictRaw.checks;
  if (!Array.isArray(checks) || checks.some((item) => typeof item !== "string" || item.trim() === "")) {
    fail("verdict.checks must be a non-empty string array");
  }
  const label = readString(verdictRaw, "label", "verdict");
  if (label !== "inconclusive") fail("verdict.label must stay 'inconclusive'");

  const protocolRaw = parsed.protocol;
  if (!isRecord(protocolRaw)) fail("protocol must be an object");
  const command = readString(protocolRaw, "command", "protocol");
  const randomWeightsFlag = readString(protocolRaw, "randomWeightsFlag", "protocol");

  if (!Array.isArray(parsed.arms) || parsed.arms.length === 0) fail("arms must be a non-empty array");
  const arms = parsed.arms.map((arm, index) => {
    if (!isRecord(arm)) fail(`arms[${index}] must be an object`);
    return { id: readString(arm, "id", `arms[${index}]`), name: readString(arm, "name", `arms[${index}]`) };
  });
  const armIds = new Set(arms.map((arm) => arm.id));
  if (armIds.size !== arms.length) fail("arm ids must be unique");
  for (const id of REQUIRED_ARMS) {
    if (!armIds.has(id)) fail(`arms must include ${id}`);
  }

  if (!Array.isArray(parsed.models)) fail("models must be an array");
  const models: ModelResult[] = parsed.models.map((model, index) => {
    if (!isRecord(model)) fail(`models[${index}] must be an object`);
    const id = readString(model, "id", `models[${index}]`);
    const seeds = model.seeds;
    if (seeds !== undefined) {
      if (!Array.isArray(seeds) || seeds.some((seed) => typeof seed !== "number")) {
        fail(`models[${index}].seeds must be a number array`);
      }
    }
    const nFacts = model.nFacts;
    if (nFacts !== undefined && (typeof nFacts !== "number" || !Number.isInteger(nFacts) || nFacts <= 0)) {
      fail(`models[${index}].nFacts must be a positive integer`);
    }
    return {
      id,
      label: readString(model, "label", `models[${index}]`),
      seeds: seeds as number[] | undefined,
      nFacts: nFacts as number | undefined,
      randomWeightsControl: model.randomWeightsControl === true,
      paper: readPaper(model.paper, `models[${index}].paper`),
      pretrained: readStatMap(model.pretrained, `models[${index}].pretrained`),
      randomWeights: readStatMap(model.randomWeights, `models[${index}].randomWeights`),
    };
  });

  const gpt2 = models.find((model) => model.id === "gpt2");
  if (!gpt2) fail("models must include gpt2");
  for (const id of REQUIRED_ARMS) {
    if (!gpt2.pretrained?.[id]) fail(`gpt2.pretrained.${id} is required`);
    if (!gpt2.randomWeights?.[id]) fail(`gpt2.randomWeights.${id} is required`);
  }
  if (gpt2.paper?.M === undefined || gpt2.paper?.B0 === undefined) {
    fail("gpt2.paper must record Table 2 for M and B0");
  }

  if (!Array.isArray(parsed.slots)) fail("slots must be an array");
  const slots = parsed.slots.map((slot, index) => readSlot(slot, index));

  const base: Omit<Results, "view"> = {
    title: readString(parsed, "title", "root"),
    authors: readString(parsed, "authors", "root"),
    arxiv: readString(parsed, "arxiv", "root"),
    arxivVersion: readString(parsed, "arxivVersion", "root"),
    venue: readString(parsed, "venue", "root"),
    links: {
      paper: readString(linksRaw, "paper", "links"),
      project: readString(linksRaw, "project", "links"),
      code: readString(linksRaw, "code", "links"),
      repo: readString(linksRaw, "repo", "links"),
    },
    verdict: { label, checks: checks as string[] },
    protocol: {
      command,
      randomWeightsFlag,
      summary: readString(protocolRaw, "summary", "protocol"),
      randomWeightsCommand: `${command} ${randomWeightsFlag}`,
    },
    arms,
    models,
    slots,
  };

  return { ...base, view: buildView(base) };
}
