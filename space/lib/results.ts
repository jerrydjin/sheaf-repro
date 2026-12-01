import fs from "node:fs";
import path from "node:path";
import { formatPercent, formatSci, formatSeeds, roundHalfUp } from "@/lib/format";

export type Contrast = {
  estimate: number;
  ci95: [number, number];
  ciLoGt0: boolean;
  nSeeds: number;
};

export type Accuracies = {
  M: number;
  M_authors: number;
  B0: number;
  B3_full: number;
  B3_20: number;
};

export type SplitBlock = {
  accuracies: Accuracies;
  contrasts: {
    M_minus_B3_20: Contrast;
    B3_full_minus_M: Contrast;
    M_minus_B0: Contrast;
  };
  edgeDimCounts?: Record<string, number>;
};

export type V2Model = {
  id: string;
  hubId: string;
  label: string;
  confirmatory: SplitBlock;
  holdout: SplitBlock;
  random: { accuracies: Accuracies; M_minus_B0: Contrast };
};

export type V1Stat = { mean: number; sd: number };

export type V1Arm = { id: string; name: string };

export type LayerRow = { layer: number; M_authors: number; B3_full: number; B3_20: number };

export type FigureSlot = {
  id: string;
  role: "confirmatory" | "exploratory";
  image: string;
  source: string;
};

export type Results = {
  title: string;
  authors: string;
  arxiv: string;
  arxivVersion: string;
  venue: string;
  links: { paper: string; project: string; code: string; repo: string };
  paper: { M: number; B0: number; meanGapPp: number; nArchitectures: number; source: string };
  verdicts: {
    v1: {
      label: string;
      onRecord: string;
      reproduction: string;
      gapMMinusB3Pp: number;
      ciOverlap: boolean;
      source: string;
    };
    v2: {
      label: string;
      reason: string;
      nP2FailConfirmatory: number;
      nP2FailHoldout: number;
      nP1HoldConfirmatory: number;
      nP3FailRandom: number;
      positiveControlPass: boolean;
      shuffledLabelPass: boolean;
      source: string;
    };
  };
  p4: { M_authors: number; B0: number; reproduced: boolean; unit: string; source: string };
  rules: {
    p3FailIfCiLoGt: number;
    p4WithinPp: number;
    v1WithinPp: number;
    v1ClaimHoldsAbovePp: number;
    falsifiedIfAtLeast: number;
    source: string;
  };
  protocol: {
    k: number;
    nFacts: number;
    split: string;
    layerFactor: string;
    edgeDims: number[];
    authorEdgeDim: number;
    validationTrainPct: number;
    validationPermOffset: number;
    shrinkage: string;
    epsGrid: string[];
    confirmatorySeeds: string;
    holdoutSeeds: string;
    randomSeeds: string;
    v1Seeds: number[];
    leakageSeed: number;
    nBootInner: number;
    nBootOuter: number;
    layerCurveFacts: number;
    exploratorySeed: number;
    fairDimTrainFrac: number;
    source: string;
  };
  commands: { v2: string[]; v1: string; v1Random: string; exploratory: string; source: string };
  v2Models: V2Model[];
  layers: {
    seed: number;
    edgeDim: number;
    nLayers: number;
    rows: LayerRow[];
    holmWorst: { layer: number; contrast: string; pHolm: number };
    nHolm: number;
    source: string;
  };
  shuffled: {
    arms: { arm: string; mean: number; ci: [number, number]; covers: boolean; chance: number }[];
    source: string;
  };
  positiveControl: { oracle: number; raw: number; ci95: [number, number]; source: string };
  v1: {
    pretrained: Record<string, V1Stat>;
    randomWeights: Record<string, V1Stat>;
    t95: { M: { lo: number; hi: number }; B0: { lo: number; hi: number } };
    source: string;
  };
  v1Arms: V1Arm[];
  figures: FigureSlot[];
  view: Record<string, unknown>;
};

const CONTRASTS = ["M_minus_B3_20", "B3_full_minus_M", "M_minus_B0"] as const;
const ACC_KEYS = ["M", "M_authors", "B0", "B3_full", "B3_20"] as const;
const V1_ARMS = ["M", "B0", "B1", "B2", "B3"] as const;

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

function readBool(source: Record<string, unknown>, key: string, where: string): boolean {
  const value = source[key];
  if (typeof value !== "boolean") fail(`${where}.${key} must be a boolean`);
  return value;
}

function readProportion(value: unknown, where: string): number {
  const number = readNumber(value, where);
  if (number < 0 || number > 1) fail(`${where} is outside 0–1`);
  return number;
}

function readContrast(value: unknown, where: string): Contrast {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const ci = value.ci95;
  if (!Array.isArray(ci) || ci.length !== 2) fail(`${where}.ci95 must be a pair`);
  const lo = readNumber(ci[0], `${where}.ci95[0]`);
  const hi = readNumber(ci[1], `${where}.ci95[1]`);
  if (lo > hi) fail(`${where}.ci95 is reversed`);
  const nSeeds = readNumber(value.nSeeds, `${where}.nSeeds`);
  if (!Number.isInteger(nSeeds) || nSeeds <= 0) fail(`${where}.nSeeds must be a positive integer`);
  return {
    estimate: readNumber(value.estimate, `${where}.estimate`),
    ci95: [lo, hi],
    ciLoGt0: readBool(value, "ciLoGt0", where),
    nSeeds,
  };
}

function readAccuracies(value: unknown, where: string): Accuracies {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const accuracies = {} as Accuracies;
  for (const key of ACC_KEYS) accuracies[key] = readProportion(value[key], `${where}.${key}`);
  return accuracies;
}

function readSplit(value: unknown, where: string, withEdges: boolean): SplitBlock {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const contrastsRaw = value.contrasts;
  if (!isRecord(contrastsRaw)) fail(`${where}.contrasts must be an object`);
  const contrasts = {} as SplitBlock["contrasts"];
  for (const key of CONTRASTS) contrasts[key] = readContrast(contrastsRaw[key], `${where}.contrasts.${key}`);
  let edgeDimCounts: Record<string, number> | undefined;
  if (withEdges) {
    if (!isRecord(value.edgeDimCounts)) fail(`${where}.edgeDimCounts must be an object`);
    edgeDimCounts = {};
    for (const [dim, count] of Object.entries(value.edgeDimCounts)) {
      const number = readNumber(count, `${where}.edgeDimCounts.${dim}`);
      if (!Number.isInteger(number) || number < 0) fail(`${where}.edgeDimCounts.${dim} must be a non-negative integer`);
      edgeDimCounts[dim] = number;
    }
  }
  return { accuracies: readAccuracies(value.accuracies, `${where}.accuracies`), contrasts, edgeDimCounts };
}

function readV1Stats(value: unknown, where: string): Record<string, V1Stat> {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const stats: Record<string, V1Stat> = {};
  for (const arm of V1_ARMS) {
    const stat = value[arm];
    if (!isRecord(stat)) fail(`${where}.${arm} must be { mean, sd }`);
    const mean = readProportion(stat.mean, `${where}.${arm}.mean`);
    const sd = readProportion(stat.sd, `${where}.${arm}.sd`);
    stats[arm] = { mean, sd };
  }
  return stats;
}

function countWhere(models: V2Model[], pick: (model: V2Model) => boolean): number {
  return models.filter(pick).length;
}

function buildView(results: Omit<Results, "view">): Record<string, unknown> {
  const b3Gaps = results.v2Models.flatMap((model) => [
    model.confirmatory.contrasts.B3_full_minus_M.estimate,
    model.holdout.contrasts.B3_full_minus_M.estimate,
  ]);
  const matchedGaps = results.v2Models.flatMap((model) => [
    model.confirmatory.contrasts.M_minus_B3_20.estimate,
    model.holdout.contrasts.M_minus_B3_20.estimate,
  ]);
  const v1M = results.v1.pretrained.M;
  const v1B0 = results.v1.pretrained.B0;
  const chance = results.shuffled.arms[0]?.chance;
  return {
    verdict: {
      v1: results.verdicts.v1.label,
      v2: results.verdicts.v2.label,
      v2Reason: results.verdicts.v2.reason,
    },
    counts: {
      models: String(results.v2Models.length),
      p2Confirmatory: String(results.verdicts.v2.nP2FailConfirmatory),
      p2Holdout: String(results.verdicts.v2.nP2FailHoldout),
      p1Confirmatory: String(results.verdicts.v2.nP1HoldConfirmatory),
      p1Holdout: String(countWhere(results.v2Models, (model) => model.holdout.contrasts.M_minus_B3_20.ciLoGt0)),
      p3Fail: String(results.verdicts.v2.nP3FailRandom),
    },
    gaps: {
      b3FullMinusM: {
        low: formatPercent(Math.min(...b3Gaps)),
        high: formatPercent(Math.max(...b3Gaps)),
      },
      mMinusB320: {
        low: formatPercent(Math.min(...matchedGaps)),
        high: formatPercent(Math.max(...matchedGaps)),
      },
    },
    rules: {
      p3Pp: roundHalfUp(results.rules.p3FailIfCiLoGt * 100, 0),
      p4Pp: String(results.rules.p4WithinPp),
      v1ClosePp: String(results.rules.v1WithinPp),
      v1ClaimPp: String(results.rules.v1ClaimHoldsAbovePp),
      need: String(results.rules.falsifiedIfAtLeast),
    },
    paper: {
      M: roundHalfUp(results.paper.M, 1),
      B0: roundHalfUp(results.paper.B0, 1),
      meanGap: roundHalfUp(results.paper.meanGapPp, 1),
      nArchitectures: String(results.paper.nArchitectures),
    },
    p4: {
      M: roundHalfUp(results.p4.M_authors, 2),
      B0: roundHalfUp(results.p4.B0, 2),
    },
    protocol: {
      k: String(results.protocol.k),
      nFacts: String(results.protocol.nFacts),
      split: results.protocol.split,
      layer: results.protocol.layerFactor,
      edgeDims: results.protocol.edgeDims.join(", "),
      authorEdge: String(results.protocol.authorEdgeDim),
      validationPct: String(results.protocol.validationTrainPct),
      validationOffset: String(results.protocol.validationPermOffset),
      shrinkage: results.protocol.shrinkage,
      epsGrid: results.protocol.epsGrid.join(", "),
      confirmatorySeeds: results.protocol.confirmatorySeeds,
      holdoutSeeds: results.protocol.holdoutSeeds,
      randomSeeds: results.protocol.randomSeeds,
      v1Seeds: formatSeeds(results.protocol.v1Seeds),
      v1SeedCount: String(results.protocol.v1Seeds.length),
      leakageSeed: String(results.protocol.leakageSeed),
      nBootInner: String(results.protocol.nBootInner),
      nBootOuter: String(results.protocol.nBootOuter),
    },
    v1: {
      M: { one: formatPercent(v1M.mean, 1), two: formatPercent(v1M.mean, 2) },
      B0: { one: formatPercent(v1B0.mean, 1), two: formatPercent(v1B0.mean, 2) },
      tM: `${formatPercent(v1M.mean)} [${roundHalfUp(results.v1.t95.M.lo, 2)}, ${roundHalfUp(results.v1.t95.M.hi, 2)}]`,
      tB0: `${formatPercent(v1B0.mean)} [${roundHalfUp(results.v1.t95.B0.lo, 2)}, ${roundHalfUp(results.v1.t95.B0.hi, 2)}]`,
      gap: roundHalfUp(Math.abs(results.verdicts.v1.gapMMinusB3Pp), 2),
    },
    commands: {
      v2: results.commands.v2.join("\n"),
      v1: results.commands.v1,
      v1Random: results.commands.v1Random,
      exploratory: results.commands.exploratory,
    },
    figures: {
      layerFacts: String(results.protocol.layerCurveFacts),
    },
    layers: {
      seed: String(results.layers.seed),
    },
    controls: {
      chance: chance === undefined ? "" : formatPercent(chance),
      positive: results.verdicts.v2.positiveControlPass ? "passes" : "does not pass",
      shuffled: results.verdicts.v2.shuffledLabelPass ? "passes" : "does not pass",
    },
  };
}

export function loadResults(): Results {
  const file = path.join(process.cwd(), "data", "results.json");
  const parsed: unknown = JSON.parse(fs.readFileSync(file, "utf8"));
  if (!isRecord(parsed)) fail("root must be an object");

  const linksRaw = parsed.links;
  const paperRaw = parsed.paper;
  const verdictsRaw = parsed.verdicts;
  const p4Raw = parsed.p4;
  const rulesRaw = parsed.rules;
  const protocolRaw = parsed.protocol;
  const commandsRaw = parsed.commands;
  const layersRaw = parsed.layers;
  const shuffledRaw = parsed.shuffled;
  const positiveRaw = parsed.positiveControl;
  const v1Raw = parsed.v1;
  if (!isRecord(linksRaw) || !isRecord(paperRaw) || !isRecord(verdictsRaw)) fail("links, paper, and verdicts are required");
  if (!isRecord(p4Raw) || !isRecord(rulesRaw) || !isRecord(protocolRaw) || !isRecord(commandsRaw)) {
    fail("p4, rules, protocol, and commands are required");
  }
  if (!isRecord(layersRaw) || !isRecord(shuffledRaw) || !isRecord(positiveRaw) || !isRecord(v1Raw)) {
    fail("layers, shuffled, positiveControl, and v1 are required");
  }
  const v1VerdictRaw = verdictsRaw.v1;
  const v2VerdictRaw = verdictsRaw.v2;
  if (!isRecord(v1VerdictRaw) || !isRecord(v2VerdictRaw)) fail("verdicts.v1 and verdicts.v2 are required");

  const v1Label = readString(v1VerdictRaw, "label", "verdicts.v1");
  const v1OnRecord = readString(v1VerdictRaw, "onRecord", "verdicts.v1");
  if (v1Label !== "inconclusive" || v1OnRecord !== "inconclusive") {
    fail("the v1 label stays 'inconclusive'");
  }
  const v2Label = readString(v2VerdictRaw, "label", "verdicts.v2");
  if (v2Label !== "falsified") fail("the v2 label stays 'falsified'");

  if (!Array.isArray(parsed.v2Models) || parsed.v2Models.length === 0) fail("v2Models must be a non-empty array");
  const v2Models: V2Model[] = parsed.v2Models.map((model, index) => {
    if (!isRecord(model)) fail(`v2Models[${index}] must be an object`);
    const randomRaw = model.random;
    if (!isRecord(randomRaw)) fail(`v2Models[${index}].random must be an object`);
    return {
      id: readString(model, "id", `v2Models[${index}]`),
      hubId: readString(model, "hubId", `v2Models[${index}]`),
      label: readString(model, "label", `v2Models[${index}]`),
      confirmatory: readSplit(model.confirmatory, `v2Models[${index}].confirmatory`, true),
      holdout: readSplit(model.holdout, `v2Models[${index}].holdout`, false),
      random: {
        accuracies: readAccuracies(randomRaw.accuracies, `v2Models[${index}].random.accuracies`),
        M_minus_B0: readContrast(randomRaw.M_minus_B0, `v2Models[${index}].random.M_minus_B0`),
      },
    };
  });

  const p2Conf = countWhere(v2Models, (model) => model.confirmatory.contrasts.B3_full_minus_M.ciLoGt0);
  const p2Hold = countWhere(v2Models, (model) => model.holdout.contrasts.B3_full_minus_M.ciLoGt0);
  const p1Conf = countWhere(v2Models, (model) => model.confirmatory.contrasts.M_minus_B3_20.ciLoGt0);
  const p1Hold = countWhere(v2Models, (model) => model.holdout.contrasts.M_minus_B3_20.ciLoGt0);
  const p3Threshold = readNumber(rulesRaw.p3FailIfCiLoGt, "rules.p3FailIfCiLoGt");
  const p3Fail = countWhere(v2Models, (model) => model.random.M_minus_B0.ci95[0] > p3Threshold);
  const recorded = {
    p2Conf: readNumber(v2VerdictRaw.nP2FailConfirmatory, "verdicts.v2.nP2FailConfirmatory"),
    p2Hold: readNumber(v2VerdictRaw.nP2FailHoldout, "verdicts.v2.nP2FailHoldout"),
    p1Conf: readNumber(v2VerdictRaw.nP1HoldConfirmatory, "verdicts.v2.nP1HoldConfirmatory"),
    p3Fail: readNumber(v2VerdictRaw.nP3FailRandom, "verdicts.v2.nP3FailRandom"),
  };
  if (recorded.p2Conf !== p2Conf || recorded.p2Hold !== p2Hold || recorded.p1Conf !== p1Conf || recorded.p3Fail !== p3Fail) {
    fail("recorded pass/fail counts do not match the contrast flags");
  }
  if (p2Conf !== v2Models.length || p2Hold !== v2Models.length) fail("P2 does not fail on every model in both splits");
  if (p1Conf !== v2Models.length || p1Hold !== v2Models.length) fail("P1 does not hold on every model in both splits");
  if (v2Models.some((model) => !model.random.M_minus_B0.ciLoGt0)) fail("a random-init M−B0 interval does not stay above zero");
  if (p3Fail !== 0) fail("a random-init M−B0 interval fails the 10 pp rule");

  const paperM = readNumber(paperRaw.M, "paper.M");
  const paperB0 = readNumber(paperRaw.B0, "paper.B0");
  const v1Stats = readV1Stats(v1Raw.pretrained, "v1.pretrained");
  const t95Raw = v1Raw.t95;
  if (!isRecord(t95Raw) || !isRecord(t95Raw.M) || !isRecord(t95Raw.B0)) fail("v1.t95.M and v1.t95.B0 are required");
  const tM = { lo: readNumber(t95Raw.M.lo, "v1.t95.M.lo"), hi: readNumber(t95Raw.M.hi, "v1.t95.M.hi") };
  const tB0 = { lo: readNumber(t95Raw.B0.lo, "v1.t95.B0.lo"), hi: readNumber(t95Raw.B0.hi, "v1.t95.B0.hi") };
  const v1MeanM = Number(formatPercent(v1Stats.M.mean));
  const v1MeanB0 = Number(formatPercent(v1Stats.B0.mean));
  if (paperM < tM.lo || paperM > tM.hi || paperB0 < tB0.lo || paperB0 > tB0.hi) {
    fail("the paper Table 2 numbers are outside the v1 t intervals");
  }
  if (v1MeanM < tM.lo || v1MeanM > tM.hi || v1MeanB0 < tB0.lo || v1MeanB0 > tB0.hi) {
    fail("the v1 means are outside their t intervals");
  }

  const p4M = readNumber(p4Raw.M_authors, "p4.M_authors");
  const p4B0 = readNumber(p4Raw.B0, "p4.B0");
  const p4Window = readNumber(rulesRaw.p4WithinPp, "rules.p4WithinPp");
  if (!readBool(p4Raw, "reproduced", "p4")) fail("p4.reproduced must stay true");
  if (Math.abs(p4M - paperM) > p4Window || Math.abs(p4B0 - paperB0) > p4Window) {
    fail("P4 means are outside the paper window");
  }
  if (readString(v1VerdictRaw, "reproduction", "verdicts.v1") !== "reproduced") {
    fail("v1 reproduction must stay 'reproduced'");
  }
  if (readBool(v1VerdictRaw, "ciOverlap", "verdicts.v1")) fail("v1 intervals are recorded as non-overlapping");

  if (!Array.isArray(parsed.v1Arms)) fail("v1Arms must be an array");
  const v1Arms = parsed.v1Arms.map((arm, index) => {
    if (!isRecord(arm)) fail(`v1Arms[${index}] must be an object`);
    return { id: readString(arm, "id", `v1Arms[${index}]`), name: readString(arm, "name", `v1Arms[${index}]`) };
  });
  for (const id of V1_ARMS) {
    if (!v1Arms.some((arm) => arm.id === id)) fail(`v1Arms must include ${id}`);
  }

  const seeds = protocolRaw.v1Seeds;
  if (!Array.isArray(seeds) || seeds.some((seed) => typeof seed !== "number")) fail("protocol.v1Seeds must be a number array");
  const edgeDims = protocolRaw.edgeDims;
  if (!Array.isArray(edgeDims) || edgeDims.some((dim) => typeof dim !== "number")) fail("protocol.edgeDims must be a number array");
  const epsGrid = protocolRaw.epsGrid;
  if (!Array.isArray(epsGrid) || epsGrid.some((item) => typeof item !== "string")) fail("protocol.epsGrid must be a string array");
  const v2Commands = commandsRaw.v2;
  if (!Array.isArray(v2Commands) || v2Commands.some((item) => typeof item !== "string" || item.trim() === "")) {
    fail("commands.v2 must be a string array");
  }

  if (!Array.isArray(layersRaw.rows)) fail("layers.rows must be an array");
  const rows: LayerRow[] = layersRaw.rows.map((row, index) => {
    if (!isRecord(row)) fail(`layers.rows[${index}] must be an object`);
    return {
      layer: readNumber(row.layer, `layers.rows[${index}].layer`),
      M_authors: readProportion(row.M_authors, `layers.rows[${index}].M_authors`),
      B3_full: readProportion(row.B3_full, `layers.rows[${index}].B3_full`),
      B3_20: readProportion(row.B3_20, `layers.rows[${index}].B3_20`),
    };
  });
  const holmRaw = layersRaw.holmWorst;
  if (!isRecord(holmRaw)) fail("layers.holmWorst must be an object");

  if (!Array.isArray(shuffledRaw.arms) || shuffledRaw.arms.length === 0) fail("shuffled.arms must be a non-empty array");
  const shuffledArms = shuffledRaw.arms.map((row, index) => {
    if (!isRecord(row)) fail(`shuffled.arms[${index}] must be an object`);
    const ci = row.ci;
    if (!Array.isArray(ci) || ci.length !== 2) fail(`shuffled.arms[${index}].ci must be a pair`);
    return {
      arm: readString(row, "arm", `shuffled.arms[${index}]`),
      mean: readProportion(row.mean, `shuffled.arms[${index}].mean`),
      ci: [readNumber(ci[0], `shuffled.arms[${index}].ci[0]`), readNumber(ci[1], `shuffled.arms[${index}].ci[1]`)] as [number, number],
      covers: readBool(row, "covers", `shuffled.arms[${index}]`),
      chance: readProportion(row.chance, `shuffled.arms[${index}].chance`),
    };
  });
  if (shuffledArms.some((row) => !row.covers)) fail("a shuffled-label interval does not cover chance");
  if (!readBool(v2VerdictRaw, "positiveControlPass", "verdicts.v2") || !readBool(v2VerdictRaw, "shuffledLabelPass", "verdicts.v2")) {
    fail("a control is recorded as failing");
  }

  const positiveCi = positiveRaw.ci95;
  if (!Array.isArray(positiveCi) || positiveCi.length !== 2) fail("positiveControl.ci95 must be a pair");

  if (!Array.isArray(parsed.figures)) fail("figures must be an array");
  const figures: FigureSlot[] = parsed.figures.map((figure, index) => {
    if (!isRecord(figure)) fail(`figures[${index}] must be an object`);
    const role = figure.role;
    if (role !== "confirmatory" && role !== "exploratory") fail(`figures[${index}].role is invalid`);
    return {
      id: readString(figure, "id", `figures[${index}]`),
      role,
      image: readString(figure, "image", `figures[${index}]`),
      source: readString(figure, "source", `figures[${index}]`),
    };
  });
  if (!figures.some((figure) => figure.id === "v2-contrasts" && figure.role === "confirmatory")) {
    fail("figures must include the confirmatory v2 contrast plot");
  }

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
    paper: {
      M: paperM,
      B0: paperB0,
      meanGapPp: readNumber(paperRaw.meanGapPp, "paper.meanGapPp"),
      nArchitectures: readNumber(paperRaw.nArchitectures, "paper.nArchitectures"),
      source: readString(paperRaw, "source", "paper"),
    },
    verdicts: {
      v1: {
        label: v1Label,
        onRecord: v1OnRecord,
        reproduction: readString(v1VerdictRaw, "reproduction", "verdicts.v1"),
        gapMMinusB3Pp: readNumber(v1VerdictRaw.gapMMinusB3Pp, "verdicts.v1.gapMMinusB3Pp"),
        ciOverlap: readBool(v1VerdictRaw, "ciOverlap", "verdicts.v1"),
        source: readString(v1VerdictRaw, "source", "verdicts.v1"),
      },
      v2: {
        label: v2Label,
        reason: readString(v2VerdictRaw, "reason", "verdicts.v2"),
        nP2FailConfirmatory: recorded.p2Conf,
        nP2FailHoldout: recorded.p2Hold,
        nP1HoldConfirmatory: recorded.p1Conf,
        nP3FailRandom: recorded.p3Fail,
        positiveControlPass: readBool(v2VerdictRaw, "positiveControlPass", "verdicts.v2"),
        shuffledLabelPass: readBool(v2VerdictRaw, "shuffledLabelPass", "verdicts.v2"),
        source: readString(v2VerdictRaw, "source", "verdicts.v2"),
      },
    },
    p4: {
      M_authors: p4M,
      B0: p4B0,
      reproduced: true,
      unit: readString(p4Raw, "unit", "p4"),
      source: readString(p4Raw, "source", "p4"),
    },
    rules: {
      p3FailIfCiLoGt: p3Threshold,
      p4WithinPp: p4Window,
      v1WithinPp: readNumber(rulesRaw.v1WithinPp, "rules.v1WithinPp"),
      v1ClaimHoldsAbovePp: readNumber(rulesRaw.v1ClaimHoldsAbovePp, "rules.v1ClaimHoldsAbovePp"),
      falsifiedIfAtLeast: readNumber(rulesRaw.falsifiedIfAtLeast, "rules.falsifiedIfAtLeast"),
      source: readString(rulesRaw, "source", "rules"),
    },
    protocol: {
      k: readNumber(protocolRaw.k, "protocol.k"),
      nFacts: readNumber(protocolRaw.nFacts, "protocol.nFacts"),
      split: readString(protocolRaw, "split", "protocol"),
      layerFactor: readString(protocolRaw, "layerFactor", "protocol"),
      edgeDims: edgeDims as number[],
      authorEdgeDim: readNumber(protocolRaw.authorEdgeDim, "protocol.authorEdgeDim"),
      validationTrainPct: readNumber(protocolRaw.validationTrainPct, "protocol.validationTrainPct"),
      validationPermOffset: readNumber(protocolRaw.validationPermOffset, "protocol.validationPermOffset"),
      shrinkage: readString(protocolRaw, "shrinkage", "protocol"),
      epsGrid: epsGrid as string[],
      confirmatorySeeds: readString(protocolRaw, "confirmatorySeeds", "protocol"),
      holdoutSeeds: readString(protocolRaw, "holdoutSeeds", "protocol"),
      randomSeeds: readString(protocolRaw, "randomSeeds", "protocol"),
      v1Seeds: seeds as number[],
      leakageSeed: readNumber(protocolRaw.leakageSeed, "protocol.leakageSeed"),
      nBootInner: readNumber(protocolRaw.nBootInner, "protocol.nBootInner"),
      nBootOuter: readNumber(protocolRaw.nBootOuter, "protocol.nBootOuter"),
      layerCurveFacts: readNumber(protocolRaw.layerCurveFacts, "protocol.layerCurveFacts"),
      exploratorySeed: readNumber(protocolRaw.exploratorySeed, "protocol.exploratorySeed"),
      fairDimTrainFrac: readNumber(protocolRaw.fairDimTrainFrac, "protocol.fairDimTrainFrac"),
      source: readString(protocolRaw, "source", "protocol"),
    },
    commands: {
      v2: v2Commands as string[],
      v1: readString(commandsRaw, "v1", "commands"),
      v1Random: readString(commandsRaw, "v1Random", "commands"),
      exploratory: readString(commandsRaw, "exploratory", "commands"),
      source: readString(commandsRaw, "source", "commands"),
    },
    v2Models,
    layers: {
      seed: readNumber(layersRaw.seed, "layers.seed"),
      edgeDim: readNumber(layersRaw.edgeDim, "layers.edgeDim"),
      nLayers: readNumber(layersRaw.nLayers, "layers.nLayers"),
      rows,
      holmWorst: {
        layer: readNumber(holmRaw.layer, "layers.holmWorst.layer"),
        contrast: readString(holmRaw, "contrast", "layers.holmWorst"),
        pHolm: readNumber(holmRaw.pHolm, "layers.holmWorst.pHolm"),
      },
      nHolm: readNumber(layersRaw.nHolm, "layers.nHolm"),
      source: readString(layersRaw, "source", "layers"),
    },
    shuffled: { arms: shuffledArms, source: readString(shuffledRaw, "source", "shuffled") },
    positiveControl: {
      oracle: readProportion(positiveRaw.oracle, "positiveControl.oracle"),
      raw: readProportion(positiveRaw.raw, "positiveControl.raw"),
      ci95: [readNumber(positiveCi[0], "positiveControl.ci95[0]"), readNumber(positiveCi[1], "positiveControl.ci95[1]")],
      source: readString(positiveRaw, "source", "positiveControl"),
    },
    v1: {
      pretrained: v1Stats,
      randomWeights: readV1Stats(v1Raw.randomWeights, "v1.randomWeights"),
      t95: { M: tM, B0: tB0 },
      source: readString(v1Raw, "source", "v1"),
    },
    v1Arms,
    figures,
  };

  return { ...base, view: buildView(base) };
}

export function formatContrast(contrast: Contrast): string {
  return `${formatPercent(contrast.estimate)} [${formatPercent(contrast.ci95[0])}, ${formatPercent(contrast.ci95[1])}]`;
}

export function formatHolmP(value: number): string {
  return formatSci(value);
}
