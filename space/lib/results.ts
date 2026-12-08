import fs from "node:fs";
import path from "node:path";
import { formatPercent, formatSci } from "@/lib/format";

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

export type LeaceRow = {
  id: string;
  label: string;
  split: "confirmatory" | "holdout";
  M: number;
  B0: number;
  LEACE_full: number;
  B3_full: number;
  nSeeds: number;
  relMinusRaw: { estimatePp: number; ci95Pp: [number, number] };
};

export type Table2Model = { label: string; hubId: string; gated: boolean };

export type IntervalPp = { estimatePp: number; ci95Pp: [number, number] };
export type AccuracyPct = { meanPct: number; ci95Pct: [number, number] };

export type V3Split = {
  zcaMinusSheaf: IntervalPp;
  sheafMinusZca20: IntervalPp;
  deltaPp: IntervalPp;
  full: AccuracyPct;
  h0: AccuracyPct;
  leaceFull: AccuracyPct;
  zcaFull: AccuracyPct;
  p2Fails: boolean;
  p1Holds: boolean;
  leaceEqualsRaw: boolean;
  nSeeds: number;
};

export type V3Label = "falsified" | "not_falsified" | "inconclusive";

export type V3Model = {
  hubId: string;
  label: string;
  verdict: V3Label;
  paper: { Full: number; H0_20D: number; LEACE_full: number; delta: number };
  confirmatory: V3Split;
  holdout: V3Split;
};

export type V3 = {
  verdict: "falsified" | "inconclusive";
  reason: string;
  preregCommit: string;
  models: V3Model[];
  source: string;
};

export type V3bLabel = "consistent_with_v3" | "mixed" | "contradicts_v3" | "inconclusive";

/** v3b: the gated Table 2 models that were accessible when the run was launched. */
export type V3b = {
  verdict: V3bLabel;
  reason: string;
  preregCommit: string;
  models: V3Model[];
  notRun: { label: string; hubId: string; status: string }[];
  source: string;
};

export type V4Stat = {
  estimatePp: number;
  ci95Pp: [number, number];
  seedCi95Pp: [number, number];
  nSeedsNonpositive?: number;
};

export type V4RealLeaceSplit = {
  meanPrimary: V4Stat & { nModels: number };
  meanIdentityArm: V4Stat;
  meanCanon: V4Stat;
  meanRel: V4Stat;
  meanPair20: V4Stat;
  meanLeaceMinusB0: V4Stat;
};

export type V4PcAccuracies = {
  M_authors: number;
  B0: number;
  LEACE_pair_full: number;
  B0_rm_top1: number;
  B0_rm_top2: number;
};

export type V4PcSplitSummary = {
  mean8Model: {
    nModels: number;
    accuracyPct: V4PcAccuracies;
    h0MinusB0: V4Stat;
    h0MinusLeacePair: V4Stat;
    h0MinusRmTop1: V4Stat;
    h0MinusRmTop2: V4Stat;
    leaceMinusRmTop1: V4Stat;
    leaceMinusB0: V4Stat;
    rmTop1MinusB0: V4Stat;
    rmTop2MinusB0: V4Stat;
  };
  mean6Model: {
    nModels: number;
    h0MinusRmTop1: V4Stat;
  };
  archLevelTCi95Pp: [number, number];
  fracRemoved: {
    B0_rm_top1: number;
    LEACE_pair_full: number;
    B0_rm_top2: number;
  };
};

export type V4PcModelSplit = {
  nSeedsValid: number;
  accuracyPct: V4PcAccuracies;
  h0MinusB0: V4Stat;
  h0MinusLeacePair: V4Stat;
  h0MinusRmTop1: V4Stat;
  h0MinusRmTop2: V4Stat;
  pc1VarShare: number;
};

export type V4PcModel = {
  hubId: string;
  label: string;
  inSixModelSubset: boolean;
  perModelLabel: "h0_better_both_splits" | "h0_not_better_in_at_least_one_split" | "inconclusive";
  confirmatory: V4PcModelSplit;
  holdout: V4PcModelSplit;
};

export type V4 = {
  verdict: {
    label: "falsified";
    scope: string;
    problemType: string;
    canonicalClaim: string;
    verdictDoc: string;
  };
  realLeace: {
    prereg: string;
    paperMeanDeltaPp: number;
    marginPp: number;
    verdict: "fails" | "supported" | "inconclusive";
    verdictReason: string;
    sensitivityVerdicts: {
      pair: "fails" | "supported" | "inconclusive";
      canon: "fails" | "supported" | "inconclusive";
      rel: "fails" | "supported" | "inconclusive";
    };
    confirmatory: V4RealLeaceSplit;
    holdout: V4RealLeaceSplit;
    source: string;
  };
  pcBaseline: {
    prereg: string;
    thresholdPp: number;
    verdict: "largely_explained" | "survives" | "partially_explained" | "inconclusive";
    verdictReason: string;
    secondaryVerdictRmTop2: "largely_explained" | "survives" | "partially_explained" | "inconclusive";
    perModelCounts: {
      h0BetterBothSplits: number;
      h0NotBetterInAtLeastOneSplit: number;
      inconclusive: number;
    };
    confirmatory: V4PcSplitSummary;
    holdout: V4PcSplitSummary;
    models: V4PcModel[];
    source: string;
  };
  source: string;
};

/** How the pre-registered models relate to the paper's Table 2 roster. */
export type Table2Scope = {
  /** Table 2 models that a pre-registration (v2, v3 or v3b) ran. */
  run: Table2Model[];
  /** Table 2 models that no pre-registered run covers. */
  notRun: Table2Model[];
  /** v2 models that are not in Table 2. */
  extra: V2Model[];
};

export function table2Scope(results: Results): Table2Scope {
  const ran = new Set([...results.v2Models, ...(results.v3?.models ?? []), ...(results.v3b?.models ?? [])].map((model) => model.hubId));
  const roster = new Set(results.paper.table2Models.map((model) => model.hubId));
  return {
    run: results.paper.table2Models.filter((model) => ran.has(model.hubId)),
    notRun: results.paper.table2Models.filter((model) => !ran.has(model.hubId)),
    extra: results.v2Models.filter((model) => !roster.has(model.hubId)),
  };
}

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
  paper: {
    M: number;
    B0: number;
    meanGapPp: number;
    nArchitectures: number;
    table2Models: Table2Model[];
    source: string;
  };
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
      nP1HoldHoldout: number;
      nP3FailRandom: number;
      source: string;
    };
  };
  p4: { M_authors: number; B0: number; reproduced: boolean; source: string };
  rules: {
    p3FailIfCiLoGt: number;
    p4WithinPp: number;
    v1WithinPp: number;
    v1ClaimHoldsAbovePp: number;
    falsifiedIfAtLeast: number;
    paperSeed: number;
    svdTol: number;
    source: string;
  };
  protocol: {
    k: number;
    nFacts: number;
    split: string;
    layerFactor: string;
    authorEdgeDim: number;
    confirmatorySeeds: string;
    holdoutSeeds: string;
    randomSeeds: string;
    v1Seeds: number[];
    weightDtype: string;
    poolingDtype: string;
    nBootInner: number;
    nBootOuter: number;
    source: string;
  };
  v2Models: V2Model[];
  v3: V3 | null;
  v3b: V3b | null;
  v4: V4;
  leace: {
    nRuns: number;
    maxClassMeanGap: number;
    eraserMeanRelChange: number;
    eraserMaxRelChange: number;
    agreeWithRaw: number;
    maxAbsDiffVsStoredV2: number;
    relIntervalsEntirelyBelowRaw: number;
    relCells: number;
    maxMatchAt: { label: string; split: string; value: number };
    maxGapAt: { label: string; split: string; value: number };
    gpt2: {
      confirmatorySeedMean: number;
      holdoutSeedMean: number;
      confirmatoryCi: [number, number, number];
      holdoutCi: [number, number, number];
      paperCheck: {
        oursMeanPp: number;
        ci95Pp: [number, number];
        paperPp: number;
        within5: boolean;
        coversPaper: boolean;
      };
    };
    rows: LeaceRow[];
    source: string;
  };
  shuffled: { chance: number; allCover: boolean; pass: boolean; source: string };
  positiveControl: { oracle: number; raw: number; ci95: [number, number]; pass: boolean; source: string };
  v1: {
    pretrained: Record<string, { mean: number; sd: number }>;
    t95: { M: { lo: number; hi: number }; B0: { lo: number; hi: number } };
    source: string;
  };
  terms: Record<string, string>;
  figures: FigureSlot[];
  commands: { v2: string[]; leace: string[]; v1: string; source: string };
  caveats: {
    exactMatchSeeds: number;
    comparedSeeds: number;
    itemDiffLo: number;
    itemDiffHi: number;
    itemsAbout: number;
    source: string;
  };
};

const CONTRASTS = ["M_minus_B3_20", "B3_full_minus_M", "M_minus_B0"] as const;
const ACC = ["M", "M_authors", "B0", "B3_full", "B3_20"] as const;

function fail(message: string): never {
  throw new Error(`data/results.json: ${message}`);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function str(source: Record<string, unknown>, key: string, where: string): string {
  const value = source[key];
  if (typeof value !== "string" || value.trim() === "") fail(`${where}.${key} must be a non-empty string`);
  return value;
}

function num(value: unknown, where: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) fail(`${where} must be a finite number`);
  return value;
}

function bool(source: Record<string, unknown>, key: string, where: string): boolean {
  const value = source[key];
  if (typeof value !== "boolean") fail(`${where}.${key} must be a boolean`);
  return value;
}

function proportion(value: unknown, where: string): number {
  const number = num(value, where);
  if (number < 0 || number > 1) fail(`${where} is outside 0–1`);
  return number;
}

function pair(value: unknown, where: string): [number, number] {
  if (!Array.isArray(value) || value.length !== 2) fail(`${where} must be a pair`);
  return [num(value[0], `${where}[0]`), num(value[1], `${where}[1]`)];
}

function triple(value: unknown, where: string): [number, number, number] {
  if (!Array.isArray(value) || value.length !== 3) fail(`${where} must be a triple`);
  return [num(value[0], `${where}[0]`), num(value[1], `${where}[1]`), num(value[2], `${where}[2]`)];
}

function readContrast(value: unknown, where: string): Contrast {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const ci = pair(value.ci95, `${where}.ci95`);
  if (ci[0] > ci[1]) fail(`${where}.ci95 is reversed`);
  const nSeeds = num(value.nSeeds, `${where}.nSeeds`);
  if (!Number.isInteger(nSeeds) || nSeeds <= 0) fail(`${where}.nSeeds must be a positive integer`);
  return { estimate: num(value.estimate, `${where}.estimate`), ci95: ci, ciLoGt0: bool(value, "ciLoGt0", where), nSeeds };
}

function readAcc(value: unknown, where: string): Accuracies {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const accuracies = {} as Accuracies;
  for (const key of ACC) accuracies[key] = proportion(value[key], `${where}.${key}`);
  return accuracies;
}

function readSplit(value: unknown, where: string, edges: boolean): SplitBlock {
  if (!isRecord(value)) fail(`${where} must be an object`);
  if (!isRecord(value.contrasts)) fail(`${where}.contrasts must be an object`);
  const contrasts = {} as SplitBlock["contrasts"];
  for (const key of CONTRASTS) contrasts[key] = readContrast(value.contrasts[key], `${where}.contrasts.${key}`);
  let edgeDimCounts: Record<string, number> | undefined;
  if (edges) {
    if (!isRecord(value.edgeDimCounts)) fail(`${where}.edgeDimCounts must be an object`);
    edgeDimCounts = {};
    for (const [dim, count] of Object.entries(value.edgeDimCounts)) {
      const number = num(count, `${where}.edgeDimCounts.${dim}`);
      if (!Number.isInteger(number) || number < 0) fail(`${where}.edgeDimCounts.${dim} must be a count`);
      edgeDimCounts[dim] = number;
    }
  }
  return { accuracies: readAcc(value.accuracies, `${where}.accuracies`), contrasts, edgeDimCounts };
}

export function formatContrast(contrast: Contrast): string {
  const body = `${formatPercent(contrast.estimate)} [${formatPercent(contrast.ci95[0])}, ${formatPercent(contrast.ci95[1])}]`;
  return body;
}

function intervalPp(value: unknown, where: string): IntervalPp {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const estimatePp = num(value.estimatePp, `${where}.estimatePp`);
  const ci95Pp = pair(value.ci95Pp, `${where}.ci95Pp`);
  if (ci95Pp[0] > estimatePp || estimatePp > ci95Pp[1]) fail(`${where} estimate is outside its interval`);
  return { estimatePp, ci95Pp };
}

function accuracyPct(value: unknown, where: string): AccuracyPct {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const meanPct = num(value.meanPct, `${where}.meanPct`);
  const ci95Pct = pair(value.ci95Pct, `${where}.ci95Pct`);
  if (meanPct < 0 || meanPct > 100 || ci95Pct[0] > meanPct || meanPct > ci95Pct[1]) fail(`${where} is not a valid accuracy interval`);
  return { meanPct, ci95Pct };
}

function v3Split(value: unknown, where: string): V3Split {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const zcaMinusSheaf = intervalPp(value.zcaMinusSheaf, `${where}.zcaMinusSheaf`);
  const p2Fails = bool(value, "p2Fails", where);
  if (p2Fails !== zcaMinusSheaf.ci95Pp[0] > 0) fail(`${where}.p2Fails does not match its interval`);
  const nSeeds = num(value.nSeeds, `${where}.nSeeds`);
  if (nSeeds !== 10) fail(`${where} must cover 10 seeds`);
  const sheafMinusZca20 = intervalPp(value.sheafMinusZca20, `${where}.sheafMinusZca20`);
  const p1Holds = bool(value, "p1Holds", where);
  if (p1Holds !== sheafMinusZca20.ci95Pp[0] > 0) fail(`${where}.p1Holds does not match its interval`);
  return {
    zcaMinusSheaf,
    sheafMinusZca20,
    p1Holds,
    leaceEqualsRaw: bool(value, "leaceEqualsRaw", where),
    deltaPp: intervalPp(value.deltaPp, `${where}.deltaPp`),
    full: accuracyPct(value.full, `${where}.full`),
    h0: accuracyPct(value.h0, `${where}.h0`),
    leaceFull: accuracyPct(value.leaceFull, `${where}.leaceFull`),
    zcaFull: accuracyPct(value.zcaFull, `${where}.zcaFull`),
    p2Fails,
    nSeeds,
  };
}

function parseV3Models(value: Record<string, unknown>, roster: Table2Model[], name: string): V3Model[] {
  if (!Array.isArray(value.models)) fail(`${name} must be an object with models`);
  const rosterIds = new Set(roster.map((model) => model.hubId));
  return value.models.map((model, index) => {
    const where = `${name}.models[${index}]`;
    if (!isRecord(model) || !isRecord(model.paper)) fail(`${where} is malformed`);
    const hubId = str(model, "hubId", where);
    if (!rosterIds.has(hubId)) fail(`${where} is not a Table 2 model`);
    const verdict = str(model, "verdict", where);
    if (verdict !== "falsified" && verdict !== "not_falsified" && verdict !== "inconclusive") fail(`${where}.verdict is invalid`);
    const confirmatory = v3Split(model.confirmatory, `${where}.confirmatory`);
    const holdout = v3Split(model.holdout, `${where}.holdout`);
    if (verdict === "falsified" && !(confirmatory.p2Fails && holdout.p2Fails)) fail(`${where} is falsified without P2 failing on both splits`);
    if (verdict === "not_falsified" && (confirmatory.p2Fails || holdout.p2Fails)) fail(`${where} is not falsified but P2 fails`);
    return {
      hubId,
      label: str(model, "label", where),
      verdict,
      paper: {
        Full: num(model.paper.Full, `${where}.paper.Full`),
        H0_20D: num(model.paper.H0_20D, `${where}.paper.H0_20D`),
        LEACE_full: num(model.paper.LEACE_full, `${where}.paper.LEACE_full`),
        delta: num(model.paper.delta, `${where}.paper.delta`),
      },
      confirmatory,
      holdout,
    };
  });
}

function parseV3(value: unknown, roster: Table2Model[]): V3 | null {
  if (value === undefined) return null;
  if (!isRecord(value) || !Array.isArray(value.models)) fail("v3 must be an object with models");
  const models = parseV3Models(value, roster, "v3");
  const verdict = str(value, "verdict", "v3");
  const nFalsified = models.filter((model) => model.verdict === "falsified").length;
  if (verdict === "falsified" ? nFalsified < 3 : verdict !== "inconclusive" || nFalsified >= 3) {
    fail("v3.verdict does not follow the 3-of-4 rule");
  }
  return {
    verdict: verdict as V3["verdict"],
    reason: str(value, "reason", "v3"),
    preregCommit: str(value, "preregCommit", "v3"),
    models,
    source: str(value, "source", "v3"),
  };
}

function parseV3b(value: unknown, roster: Table2Model[], v3: V3 | null): V3b | null {
  if (value === undefined) return null;
  if (!isRecord(value) || !Array.isArray(value.models) || !Array.isArray(value.notRun)) fail("v3b must be an object with models and notRun");
  const models = parseV3Models(value, roster, "v3b");
  if (models.length === 0) fail("v3b has no model that was run");
  const earlier = new Set((v3?.models ?? []).map((model) => model.hubId));
  if (models.some((model) => earlier.has(model.hubId))) fail("v3b repeats a v3 model");
  const notRun = value.notRun.map((entry, index) => {
    if (!isRecord(entry)) fail(`v3b.notRun[${index}] is malformed`);
    const hubId = str(entry, "hubId", `v3b.notRun[${index}]`);
    if (models.some((model) => model.hubId === hubId)) fail(`v3b.notRun[${index}] is also in models`);
    return { label: str(entry, "label", `v3b.notRun[${index}]`), hubId, status: str(entry, "status", `v3b.notRun[${index}]`) };
  });
  const verdict = str(value, "verdict", "v3b");
  const nFalsified = models.filter((model) => model.verdict === "falsified").length;
  const nNot = models.filter((model) => model.verdict === "not_falsified").length;
  const expected: V3bLabel =
    nFalsified === models.length ? "consistent_with_v3" : nFalsified >= 1 ? "mixed" : nNot >= 1 ? "contradicts_v3" : "inconclusive";
  if (verdict !== expected) fail("v3b.verdict does not follow the pre-registered v3b rule");
  return {
    verdict: expected,
    reason: str(value, "reason", "v3b"),
    preregCommit: str(value, "preregCommit", "v3b"),
    models,
    notRun,
    source: str(value, "source", "v3b"),
  };
}

function v4Stat(value: unknown, where: string): V4Stat {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const estimatePp = num(value.estimatePp, `${where}.estimatePp`);
  const ci95Pp = pair(value.ci95Pp, `${where}.ci95Pp`);
  const seedCi95Pp = pair(value.seedCi95Pp, `${where}.seedCi95Pp`);
  if (ci95Pp[0] > ci95Pp[1]) fail(`${where}.ci95Pp is reversed`);
  if (seedCi95Pp[0] > estimatePp + 1e-6 || estimatePp - 1e-6 > seedCi95Pp[1]) {
    fail(`${where} estimate is outside its seed t-CI`);
  }
  const out: V4Stat = { estimatePp, ci95Pp, seedCi95Pp };
  if (value.nSeedsNonpositive !== undefined) {
    const n = num(value.nSeedsNonpositive, `${where}.nSeedsNonpositive`);
    if (!Number.isInteger(n) || n < 0 || n > 10) fail(`${where}.nSeedsNonpositive out of range`);
    out.nSeedsNonpositive = n;
  }
  return out;
}

function v4PcAcc(value: unknown, where: string): V4PcAccuracies {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const readPct = (k: keyof V4PcAccuracies) => {
    const v = num(value[k], `${where}.${k}`);
    if (v < 0 || v > 100) fail(`${where}.${k} is outside 0–100`);
    return v;
  };
  return {
    M_authors: readPct("M_authors"),
    B0: readPct("B0"),
    LEACE_pair_full: readPct("LEACE_pair_full"),
    B0_rm_top1: readPct("B0_rm_top1"),
    B0_rm_top2: readPct("B0_rm_top2"),
  };
}

function assertClose(actual: number, expected: number, tol: number, label: string): void {
  if (Math.abs(actual - expected) > tol) {
    fail(`${label} mismatch: got ${actual}, expected ${expected} (tol ${tol})`);
  }
}

function parseV4RealLeaceSplit(value: unknown, where: string): V4RealLeaceSplit {
  if (!isRecord(value)) fail(`${where} must be an object`);
  if (!isRecord(value.meanPrimary)) fail(`${where}.meanPrimary must be an object`);
  const nModels = num(value.meanPrimary.nModels, `${where}.meanPrimary.nModels`);
  if (!Number.isInteger(nModels) || nModels !== 8) fail(`${where}.meanPrimary.nModels must be 8`);
  return {
    meanPrimary: { ...v4Stat(value.meanPrimary, `${where}.meanPrimary`), nModels },
    meanIdentityArm: v4Stat(value.meanIdentityArm, `${where}.meanIdentityArm`),
    meanCanon: v4Stat(value.meanCanon, `${where}.meanCanon`),
    meanRel: v4Stat(value.meanRel, `${where}.meanRel`),
    meanPair20: v4Stat(value.meanPair20, `${where}.meanPair20`),
    meanLeaceMinusB0: v4Stat(value.meanLeaceMinusB0, `${where}.meanLeaceMinusB0`),
  };
}

function parseV4PcSplitSummary(value: unknown, where: string): V4PcSplitSummary {
  if (!isRecord(value)) fail(`${where} must be an object`);
  if (!isRecord(value.mean8Model) || !isRecord(value.mean6Model) || !isRecord(value.fracRemoved)) {
    fail(`${where} requires mean8Model, mean6Model, and fracRemoved`);
  }
  const nModels8 = num(value.mean8Model.nModels, `${where}.mean8Model.nModels`);
  const nModels6 = num(value.mean6Model.nModels, `${where}.mean6Model.nModels`);
  if (nModels8 !== 8 || nModels6 !== 6) fail(`${where} model counts must be 8 and 6`);
  const accuracyPct = v4PcAcc(value.mean8Model.accuracyPct, `${where}.mean8Model.accuracyPct`);
  const h0MinusB0 = v4Stat(value.mean8Model.h0MinusB0, `${where}.mean8Model.h0MinusB0`);
  const h0MinusLeacePair = v4Stat(value.mean8Model.h0MinusLeacePair, `${where}.mean8Model.h0MinusLeacePair`);
  const h0MinusRmTop1 = v4Stat(value.mean8Model.h0MinusRmTop1, `${where}.mean8Model.h0MinusRmTop1`);
  const h0MinusRmTop2 = v4Stat(value.mean8Model.h0MinusRmTop2, `${where}.mean8Model.h0MinusRmTop2`);
  const leaceMinusRmTop1 = v4Stat(value.mean8Model.leaceMinusRmTop1, `${where}.mean8Model.leaceMinusRmTop1`);
  const leaceMinusB0 = v4Stat(value.mean8Model.leaceMinusB0, `${where}.mean8Model.leaceMinusB0`);
  const rmTop1MinusB0 = v4Stat(value.mean8Model.rmTop1MinusB0, `${where}.mean8Model.rmTop1MinusB0`);
  const rmTop2MinusB0 = v4Stat(value.mean8Model.rmTop2MinusB0, `${where}.mean8Model.rmTop2MinusB0`);

  assertClose(accuracyPct.M_authors - accuracyPct.B0, h0MinusB0.estimatePp, 1e-6, `${where}.h0MinusB0`);
  assertClose(accuracyPct.M_authors - accuracyPct.LEACE_pair_full, h0MinusLeacePair.estimatePp, 1e-6, `${where}.h0MinusLeacePair`);
  assertClose(accuracyPct.M_authors - accuracyPct.B0_rm_top1, h0MinusRmTop1.estimatePp, 1e-6, `${where}.h0MinusRmTop1`);
  assertClose(accuracyPct.M_authors - accuracyPct.B0_rm_top2, h0MinusRmTop2.estimatePp, 1e-6, `${where}.h0MinusRmTop2`);
  assertClose(accuracyPct.LEACE_pair_full - accuracyPct.B0_rm_top1, leaceMinusRmTop1.estimatePp, 1e-6, `${where}.leaceMinusRmTop1`);

  const frac = {
    B0_rm_top1: num(value.fracRemoved.B0_rm_top1, `${where}.fracRemoved.B0_rm_top1`),
    LEACE_pair_full: num(value.fracRemoved.LEACE_pair_full, `${where}.fracRemoved.LEACE_pair_full`),
    B0_rm_top2: num(value.fracRemoved.B0_rm_top2, `${where}.fracRemoved.B0_rm_top2`),
  };
  assertClose(frac.B0_rm_top1, rmTop1MinusB0.estimatePp / h0MinusB0.estimatePp, 1e-6, `${where}.fracRemoved.B0_rm_top1`);
  assertClose(frac.LEACE_pair_full, leaceMinusB0.estimatePp / h0MinusB0.estimatePp, 1e-6, `${where}.fracRemoved.LEACE_pair_full`);
  assertClose(frac.B0_rm_top2, rmTop2MinusB0.estimatePp / h0MinusB0.estimatePp, 1e-6, `${where}.fracRemoved.B0_rm_top2`);

  const archLevelTCi95Pp = pair(value.archLevelTCi95Pp, `${where}.archLevelTCi95Pp`);
  if (archLevelTCi95Pp[0] > h0MinusRmTop1.estimatePp || h0MinusRmTop1.estimatePp > archLevelTCi95Pp[1]) {
    fail(`${where}.archLevelTCi95Pp does not contain 8-model mean`);
  }

  return {
    mean8Model: {
      nModels: nModels8,
      accuracyPct,
      h0MinusB0,
      h0MinusLeacePair,
      h0MinusRmTop1,
      h0MinusRmTop2,
      leaceMinusRmTop1,
      leaceMinusB0,
      rmTop1MinusB0,
      rmTop2MinusB0,
    },
    mean6Model: {
      nModels: nModels6,
      h0MinusRmTop1: v4Stat(value.mean6Model.h0MinusRmTop1, `${where}.mean6Model.h0MinusRmTop1`),
    },
    archLevelTCi95Pp,
    fracRemoved: frac,
  };
}

function parseV4PcModelSplit(value: unknown, where: string): V4PcModelSplit {
  if (!isRecord(value)) fail(`${where} must be an object`);
  const nSeedsValid = num(value.nSeedsValid, `${where}.nSeedsValid`);
  if (!Number.isInteger(nSeedsValid) || nSeedsValid !== 10) fail(`${where}.nSeedsValid must be 10`);
  const accuracyPct = v4PcAcc(value.accuracyPct, `${where}.accuracyPct`);
  const h0MinusB0 = v4Stat(value.h0MinusB0, `${where}.h0MinusB0`);
  const h0MinusLeacePair = v4Stat(value.h0MinusLeacePair, `${where}.h0MinusLeacePair`);
  const h0MinusRmTop1 = v4Stat(value.h0MinusRmTop1, `${where}.h0MinusRmTop1`);
  const h0MinusRmTop2 = v4Stat(value.h0MinusRmTop2, `${where}.h0MinusRmTop2`);
  assertClose(accuracyPct.M_authors - accuracyPct.B0, h0MinusB0.estimatePp, 1e-6, `${where}.h0MinusB0`);
  assertClose(accuracyPct.M_authors - accuracyPct.B0_rm_top1, h0MinusRmTop1.estimatePp, 1e-6, `${where}.h0MinusRmTop1`);
  assertClose(accuracyPct.M_authors - accuracyPct.B0_rm_top2, h0MinusRmTop2.estimatePp, 1e-6, `${where}.h0MinusRmTop2`);
  const pc1VarShare = proportion(value.pc1VarShare, `${where}.pc1VarShare`);
  return { nSeedsValid, accuracyPct, h0MinusB0, h0MinusLeacePair, h0MinusRmTop1, h0MinusRmTop2, pc1VarShare };
}

function evalV4RealLeaceRule(
  conf: V4Stat,
  hold: V4Stat,
  paperMeanDeltaPp: number,
  marginPp: number,
): "fails" | "supported" | "inconclusive" {
  const thr = paperMeanDeltaPp - marginPp;
  if (
    conf.ci95Pp[1] < paperMeanDeltaPp &&
    conf.estimatePp <= thr &&
    hold.ci95Pp[1] < paperMeanDeltaPp &&
    hold.estimatePp <= thr
  ) {
    return "fails";
  }
  if (conf.ci95Pp[0] >= thr && hold.ci95Pp[0] >= thr) {
    return "supported";
  }
  return "inconclusive";
}

function evalV4PcRule(
  conf: V4Stat,
  hold: V4Stat,
  thresholdPp: number,
): "largely_explained" | "survives" | "partially_explained" {
  if (
    conf.ci95Pp[1] < thresholdPp &&
    conf.seedCi95Pp[1] < thresholdPp &&
    hold.ci95Pp[1] < thresholdPp &&
    hold.seedCi95Pp[1] < thresholdPp
  ) {
    return "largely_explained";
  }
  if (
    conf.ci95Pp[0] >= thresholdPp &&
    conf.seedCi95Pp[0] >= thresholdPp &&
    hold.ci95Pp[0] >= thresholdPp &&
    hold.seedCi95Pp[0] >= thresholdPp
  ) {
    return "survives";
  }
  return "partially_explained";
}

function parseV4(value: unknown, roster: Table2Model[]): V4 {
  if (!isRecord(value)) fail("v4 is required and must be an object");
  if (!isRecord(value.verdict) || !isRecord(value.realLeace) || !isRecord(value.pcBaseline)) {
    fail("v4 requires verdict, realLeace, and pcBaseline");
  }
  const vLabel = str(value.verdict, "label", "v4.verdict");
  if (vLabel !== "falsified") fail("v4.verdict.label must match docs/VERDICT.md ('falsified', scoped)");

  const rl = value.realLeace;
  const paperMeanDeltaPp = num(rl.paperMeanDeltaPp, "v4.realLeace.paperMeanDeltaPp");
  const marginPp = num(rl.marginPp, "v4.realLeace.marginPp");
  const rlConf = parseV4RealLeaceSplit(rl.confirmatory, "v4.realLeace.confirmatory");
  const rlHold = parseV4RealLeaceSplit(rl.holdout, "v4.realLeace.holdout");
  const rlExpected = evalV4RealLeaceRule(rlConf.meanPrimary, rlHold.meanPrimary, paperMeanDeltaPp, marginPp);
  const rlVerdict = str(rl, "verdict", "v4.realLeace");
  if (rlVerdict !== rlExpected) {
    fail(`v4.realLeace.verdict (${rlVerdict}) disagrees with pre-registered rule (${rlExpected})`);
  }
  if (!isRecord(rl.sensitivityVerdicts)) fail("v4.realLeace.sensitivityVerdicts must be an object");
  const sensPair = str(rl.sensitivityVerdicts, "pair", "v4.realLeace.sensitivityVerdicts");
  const sensCanon = str(rl.sensitivityVerdicts, "canon", "v4.realLeace.sensitivityVerdicts");
  const sensRel = str(rl.sensitivityVerdicts, "rel", "v4.realLeace.sensitivityVerdicts");
  if (sensPair !== rlExpected) fail("v4.realLeace.sensitivityVerdicts.pair disagrees with primary rule");
  if (sensCanon !== evalV4RealLeaceRule(rlConf.meanCanon, rlHold.meanCanon, paperMeanDeltaPp, marginPp)) {
    fail("v4.realLeace.sensitivityVerdicts.canon disagrees with rule");
  }
  if (sensRel !== evalV4RealLeaceRule(rlConf.meanRel, rlHold.meanRel, paperMeanDeltaPp, marginPp)) {
    fail("v4.realLeace.sensitivityVerdicts.rel disagrees with rule");
  }

  const pc = value.pcBaseline;
  const thresholdPp = num(pc.thresholdPp, "v4.pcBaseline.thresholdPp");
  const pcConf = parseV4PcSplitSummary(pc.confirmatory, "v4.pcBaseline.confirmatory");
  const pcHold = parseV4PcSplitSummary(pc.holdout, "v4.pcBaseline.holdout");
  const pcExpected = evalV4PcRule(pcConf.mean8Model.h0MinusRmTop1, pcHold.mean8Model.h0MinusRmTop1, thresholdPp);
  const pcVerdict = str(pc, "verdict", "v4.pcBaseline");
  if (pcVerdict !== pcExpected) {
    fail(`v4.pcBaseline.verdict (${pcVerdict}) disagrees with pre-registered rule (${pcExpected})`);
  }
  const secExpected = evalV4PcRule(pcConf.mean8Model.h0MinusRmTop2, pcHold.mean8Model.h0MinusRmTop2, thresholdPp);
  const secVerdict = str(pc, "secondaryVerdictRmTop2", "v4.pcBaseline");
  if (secVerdict !== secExpected) {
    fail(`v4.pcBaseline.secondaryVerdictRmTop2 (${secVerdict}) disagrees with rule (${secExpected})`);
  }

  // Parity between v4_real_leace and v4_pcbaseline shared arms
  assertClose(rlConf.meanPrimary.estimatePp, pcConf.mean8Model.h0MinusLeacePair.estimatePp, 1e-6, "v4 confirmatory H0-LEACE parity");
  assertClose(rlHold.meanPrimary.estimatePp, pcHold.mean8Model.h0MinusLeacePair.estimatePp, 1e-6, "v4 holdout H0-LEACE parity");
  assertClose(rlConf.meanIdentityArm.estimatePp, pcConf.mean8Model.h0MinusB0.estimatePp, 1e-6, "v4 confirmatory H0-B0 parity");
  assertClose(rlHold.meanIdentityArm.estimatePp, pcHold.mean8Model.h0MinusB0.estimatePp, 1e-6, "v4 holdout H0-B0 parity");

  if (!Array.isArray(pc.models) || pc.models.length !== roster.length) {
    fail(`v4.pcBaseline.models must contain all ${roster.length} Table 2 models`);
  }
  const rosterIds = new Set(roster.map((m) => m.hubId));
  const seenIds = new Set<string>();
  const models: V4PcModel[] = pc.models.map((entry, idx) => {
    const where = `v4.pcBaseline.models[${idx}]`;
    if (!isRecord(entry)) fail(`${where} must be an object`);
    const hubId = str(entry, "hubId", where);
    if (!rosterIds.has(hubId)) fail(`${where}.hubId (${hubId}) is not in Table 2 roster`);
    if (seenIds.has(hubId)) fail(`${where}.hubId (${hubId}) is duplicated`);
    seenIds.add(hubId);
    const perModelLabel = str(entry, "perModelLabel", where);
    if (
      perModelLabel !== "h0_better_both_splits" &&
      perModelLabel !== "h0_not_better_in_at_least_one_split" &&
      perModelLabel !== "inconclusive"
    ) {
      fail(`${where}.perModelLabel (${perModelLabel}) is invalid`);
    }
    const confirmatory = parseV4PcModelSplit(entry.confirmatory, `${where}.confirmatory`);
    const holdout = parseV4PcModelSplit(entry.holdout, `${where}.holdout`);
    const expectedLbl =
      confirmatory.h0MinusRmTop1.seedCi95Pp[0] > 0 && holdout.h0MinusRmTop1.seedCi95Pp[0] > 0
        ? "h0_better_both_splits"
        : "h0_not_better_in_at_least_one_split";
    if (perModelLabel !== expectedLbl) {
      fail(`${where}.perModelLabel (${perModelLabel}) disagrees with seed t-CIs (${expectedLbl})`);
    }
    return {
      hubId,
      label: str(entry, "label", where),
      inSixModelSubset: bool(entry, "inSixModelSubset", where),
      perModelLabel,
      confirmatory,
      holdout,
    };
  });

  // Check 8-model and 6-model means match average of per-model estimates
  for (const [sp, spSummary] of [
    ["confirmatory", pcConf],
    ["holdout", pcHold],
  ] as const) {
    const mean8 = models.reduce((s, m) => s + m[sp].h0MinusRmTop1.estimatePp, 0) / models.length;
    assertClose(mean8, spSummary.mean8Model.h0MinusRmTop1.estimatePp, 1e-6, `v4.${sp}.mean8Model.h0MinusRmTop1`);
    const six = models.filter((m) => m.inSixModelSubset);
    if (six.length !== 6) fail("v4.pcBaseline must mark exactly 6 models in inSixModelSubset");
    const mean6 = six.reduce((s, m) => s + m[sp].h0MinusRmTop1.estimatePp, 0) / six.length;
    assertClose(mean6, spSummary.mean6Model.h0MinusRmTop1.estimatePp, 1e-6, `v4.${sp}.mean6Model.h0MinusRmTop1`);
  }

  if (!isRecord(pc.perModelCounts)) fail("v4.pcBaseline.perModelCounts must be an object");
  const h0BetterBothSplits = num(pc.perModelCounts.h0BetterBothSplits, "v4.pcBaseline.perModelCounts.h0BetterBothSplits");
  const h0NotBetter = num(
    pc.perModelCounts.h0NotBetterInAtLeastOneSplit,
    "v4.pcBaseline.perModelCounts.h0NotBetterInAtLeastOneSplit",
  );
  const inconclusive = num(pc.perModelCounts.inconclusive, "v4.pcBaseline.perModelCounts.inconclusive");
  const actualBetter = models.filter((m) => m.perModelLabel === "h0_better_both_splits").length;
  const actualNotBetter = models.filter((m) => m.perModelLabel === "h0_not_better_in_at_least_one_split").length;
  if (h0BetterBothSplits !== actualBetter || h0NotBetter !== actualNotBetter || inconclusive !== 0) {
    fail("v4.pcBaseline.perModelCounts disagrees with per-model labels");
  }

  return {
    verdict: {
      label: "falsified",
      scope: str(value.verdict, "scope", "v4.verdict"),
      problemType: str(value.verdict, "problemType", "v4.verdict"),
      canonicalClaim: str(value.verdict, "canonicalClaim", "v4.verdict"),
      verdictDoc: str(value.verdict, "verdictDoc", "v4.verdict"),
    },
    realLeace: {
      prereg: str(rl, "prereg", "v4.realLeace"),
      paperMeanDeltaPp,
      marginPp,
      verdict: rlExpected,
      verdictReason: str(rl, "verdictReason", "v4.realLeace"),
      sensitivityVerdicts: {
        pair: sensPair as "fails" | "supported" | "inconclusive",
        canon: sensCanon as "fails" | "supported" | "inconclusive",
        rel: sensRel as "fails" | "supported" | "inconclusive",
      },
      confirmatory: rlConf,
      holdout: rlHold,
      source: str(rl, "source", "v4.realLeace"),
    },
    pcBaseline: {
      prereg: str(pc, "prereg", "v4.pcBaseline"),
      thresholdPp,
      verdict: pcExpected,
      verdictReason: str(pc, "verdictReason", "v4.pcBaseline"),
      secondaryVerdictRmTop2: secExpected,
      perModelCounts: {
        h0BetterBothSplits,
        h0NotBetterInAtLeastOneSplit: h0NotBetter,
        inconclusive,
      },
      confirmatory: pcConf,
      holdout: pcHold,
      models,
      source: str(pc, "source", "v4.pcBaseline"),
    },
    source: str(value, "source", "v4"),
  };
}

export function v3GapRange(v3: Pick<V3, "models">, key: "zcaMinusSheaf" | "sheafMinusZca20"): { low: number; high: number } {
  const values = v3.models.flatMap((model) => [model.confirmatory[key].estimatePp, model.holdout[key].estimatePp]);
  return { low: Math.min(...values), high: Math.max(...values) };
}

export function gapRange(models: V2Model[], key: "B3_full_minus_M" | "M_minus_B3_20"): { low: string; high: string } {
  const values = models.flatMap((model) => [
    model.confirmatory.contrasts[key].estimate,
    model.holdout.contrasts[key].estimate,
  ]);
  return { low: formatPercent(Math.min(...values)), high: formatPercent(Math.max(...values)) };
}

export function loadResults(): Results {
  const file = path.join(process.cwd(), "data", "results.json");
  const parsed: unknown = JSON.parse(fs.readFileSync(file, "utf8"));
  if (!isRecord(parsed)) fail("root must be an object");

  const links = parsed.links;
  const paper = parsed.paper;
  const verdicts = parsed.verdicts;
  const p4 = parsed.p4;
  const rules = parsed.rules;
  const protocol = parsed.protocol;
  const leace = parsed.leace;
  const shuffled = parsed.shuffled;
  const positive = parsed.positiveControl;
  const v1 = parsed.v1;
  const commands = parsed.commands;
  const caveats = parsed.caveats;
  if (!isRecord(links) || !isRecord(paper) || !isRecord(verdicts) || !isRecord(p4)) fail("links, paper, verdicts, p4 are required");
  if (!isRecord(rules) || !isRecord(protocol) || !isRecord(leace) || !isRecord(shuffled)) fail("rules, protocol, leace, shuffled are required");
  if (!isRecord(positive) || !isRecord(v1) || !isRecord(commands) || !isRecord(parsed.terms) || !isRecord(caveats)) {
    fail("positiveControl, v1, commands, terms, caveats are required");
  }
  const v1v = verdicts.v1;
  const v2v = verdicts.v2;
  if (!isRecord(v1v) || !isRecord(v2v)) fail("both verdicts are required");
  if (str(v1v, "label", "verdicts.v1") !== "inconclusive" || str(v1v, "onRecord", "verdicts.v1") !== "inconclusive") {
    fail("v1 stays inconclusive");
  }
  if (str(v2v, "label", "verdicts.v2") !== "falsified") fail("v2 stays falsified");

  const nArchitectures = num(paper.nArchitectures, "paper.nArchitectures");
  if (!Array.isArray(paper.table2Models)) fail("paper.table2Models must be an array");
  const table2Models: Table2Model[] = paper.table2Models.map((model, index) => {
    if (!isRecord(model)) fail(`paper.table2Models[${index}] must be an object`);
    return {
      label: str(model, "label", `paper.table2Models[${index}]`),
      hubId: str(model, "hubId", `paper.table2Models[${index}]`),
      gated: bool(model, "gated", `paper.table2Models[${index}]`),
    };
  });
  if (table2Models.length !== nArchitectures) fail("paper.table2Models must list every Table 2 architecture");
  if (new Set(table2Models.map((model) => model.hubId)).size !== table2Models.length) {
    fail("paper.table2Models has a duplicate model");
  }
  if (!Array.isArray(parsed.v2Models) || parsed.v2Models.length === 0) fail("v2Models must be a non-empty array");
  const v2Models: V2Model[] = parsed.v2Models.map((model, index) => {
    if (!isRecord(model) || !isRecord(model.random)) fail(`v2Models[${index}] is malformed`);
    return {
      id: str(model, "id", `v2Models[${index}]`),
      hubId: str(model, "hubId", `v2Models[${index}]`),
      label: str(model, "label", `v2Models[${index}]`),
      confirmatory: readSplit(model.confirmatory, `v2Models[${index}].confirmatory`, true),
      holdout: readSplit(model.holdout, `v2Models[${index}].holdout`, false),
      random: {
        accuracies: readAcc(model.random.accuracies, `v2Models[${index}].random.accuracies`),
        M_minus_B0: readContrast(model.random.M_minus_B0, `v2Models[${index}].random.M_minus_B0`),
      },
    };
  });

  const count = (pick: (model: V2Model) => boolean) => v2Models.filter(pick).length;
  const p2c = count((model) => model.confirmatory.contrasts.B3_full_minus_M.ciLoGt0);
  const p2h = count((model) => model.holdout.contrasts.B3_full_minus_M.ciLoGt0);
  const p1c = count((model) => model.confirmatory.contrasts.M_minus_B3_20.ciLoGt0);
  const p1h = count((model) => model.holdout.contrasts.M_minus_B3_20.ciLoGt0);
  const p3Line = num(rules.p3FailIfCiLoGt, "rules.p3FailIfCiLoGt");
  const p3 = count((model) => model.random.M_minus_B0.ci95[0] > p3Line);
  if (num(v2v.nP2FailConfirmatory, "nP2c") !== p2c || num(v2v.nP2FailHoldout, "nP2h") !== p2h) fail("P2 counts do not match the intervals");
  if (num(v2v.nP1HoldConfirmatory, "nP1") !== p1c) fail("P1 count does not match the intervals");
  if (num(v2v.nP3FailRandom, "nP3") !== p3) fail("P3 count does not match the intervals");
  if (p2c !== v2Models.length || p2h !== v2Models.length || p1c !== v2Models.length || p1h !== v2Models.length) {
    fail("the v2 story requires P2 to fail and P1 to hold on every model, both splits");
  }
  if (v2Models.some((model) => !model.random.M_minus_B0.ciLoGt0) || p3 !== 0) {
    fail("random-init M−B0 must stay above zero and under the P3 line");
  }

  const zcaGap = gapRange(v2Models, "B3_full_minus_M");
  const matchedGap = gapRange(v2Models, "M_minus_B3_20");
  if (zcaGap.low !== "11.00" || zcaGap.high !== "15.83") fail(`ZCA gap range is ${zcaGap.low}–${zcaGap.high}, not the summary min and max`);
  if (matchedGap.low !== "44.15" || matchedGap.high !== "55.08") fail(`matched-20D range is ${matchedGap.low}–${matchedGap.high}`);

  if (!Array.isArray(leace.rows)) fail("leace.rows must be an array");
  const rows: LeaceRow[] = leace.rows.map((row, index) => {
    if (!isRecord(row)) fail(`leace.rows[${index}] must be an object`);
    const split = row.split;
    if (split !== "confirmatory" && split !== "holdout") fail(`leace.rows[${index}].split is invalid`);
    const B0 = proportion(row.B0, `leace.rows[${index}].B0`);
    const full = proportion(row.LEACE_full, `leace.rows[${index}].LEACE_full`);
    if (B0 !== full) fail(`LEACE-full and the raw state differ on ${String(row.label)} ${split}`);
    if (!isRecord(row.relMinusRaw)) fail(`leace.rows[${index}].relMinusRaw must be an object`);
    const relCi = pair(row.relMinusRaw.ci95Pp, `leace.rows[${index}].relMinusRaw.ci95Pp`);
    if (relCi[0] > relCi[1]) fail(`leace.rows[${index}].relMinusRaw.ci95Pp is reversed`);
    return {
      id: str(row, "id", `leace.rows[${index}]`),
      label: str(row, "label", `leace.rows[${index}]`),
      split,
      M: proportion(row.M, `leace.rows[${index}].M`),
      B0,
      LEACE_full: full,
      B3_full: proportion(row.B3_full, `leace.rows[${index}].B3_full`),
      nSeeds: num(row.nSeeds, `leace.rows[${index}].nSeeds`),
      relMinusRaw: { estimatePp: num(row.relMinusRaw.estimatePp, `leace.rows[${index}].relMinusRaw.estimatePp`), ci95Pp: relCi },
    };
  });
  const nRuns = rows.reduce((sum, row) => sum + row.nSeeds, 0);
  if (num(leace.nRuns, "leace.nRuns") !== nRuns) fail("leace.nRuns does not match the seed counts");
  if (num(leace.eraserMeanRelChange, "eraser mean") !== 0 || num(leace.eraserMaxRelChange, "eraser max") !== 0) {
    fail("the paper eraser is recorded as changing vectors");
  }
  if (num(leace.agreeWithRaw, "agree") !== 1) fail("LEACE-full does not agree with the raw state on every item");
  const relBelow = rows.filter((row) => row.relMinusRaw.ci95Pp[1] < 0).length;
  if (relBelow !== num(leace.relIntervalsEntirelyBelowRaw, "leace.relBelow") || rows.length !== num(leace.relCells, "leace.relCells")) {
    fail("the relation-LEACE interval count does not match the cells");
  }
  if (rows.some((row) => row.relMinusRaw.estimatePp >= 0)) fail("a relation-LEACE estimate is not below the raw state");
  if (!isRecord(leace.maxMatchAt) || !isRecord(leace.maxGapAt)) fail("leace maxima need a model and a split");
  const maxMatch = proportion(leace.maxMatchAt.value, "leace.maxMatchAt.value");
  const maxGap = num(leace.maxGapAt.value, "leace.maxGapAt.value");
  if (maxMatch !== proportion(leace.maxAbsDiffVsStoredV2, "leace.maxAbsDiffVsStoredV2")) fail("the stored v2 difference and its location disagree");
  if (maxGap !== num(leace.maxClassMeanGap, "leace.maxClassMeanGap")) fail("the class-mean gap and its location disagree");

  const gpt2 = leace.gpt2;
  if (!isRecord(gpt2) || !isRecord(gpt2.paperCheck)) fail("leace.gpt2.paperCheck is required");
  const paperM = num(paper.M, "paper.M");
  const paperB0 = num(paper.B0, "paper.B0");
  const p4M = num(p4.M_authors, "p4.M_authors");
  const p4B0 = num(p4.B0, "p4.B0");
  const window = num(rules.p4WithinPp, "rules.p4WithinPp");
  if (!bool(p4, "reproduced", "p4")) fail("P4 is recorded as reproduced");
  if (Math.abs(p4M - paperM) > window || Math.abs(p4B0 - paperB0) > window) fail("P4 is outside the paper window");
  if (!bool(gpt2.paperCheck, "coversPaper", "paperCheck") || !bool(gpt2.paperCheck, "within5", "paperCheck")) {
    fail("the GPT-2 LEACE interval is recorded as missing 43.1");
  }
  if (num(gpt2.paperCheck.paperPp, "paperCheck.paperPp") !== paperB0) fail("LEACE paper target is not the Table 2 raw number");
  const confirmatoryCi = triple(gpt2.confirmatoryCi, "leace.gpt2.confirmatoryCi");
  const paperCi = pair(gpt2.paperCheck.ci95Pp, "paperCheck.ci95Pp");
  const paperMean = num(gpt2.paperCheck.oursMeanPp, "paperCheck.oursMeanPp");
  if (paperMean !== confirmatoryCi[0] || paperCi[0] !== confirmatoryCi[1] || paperCi[1] !== confirmatoryCi[2]) {
    fail("the GPT-2 paper check and the confirmatory LEACE interval disagree");
  }

  if (!isRecord(v1.pretrained) || !isRecord(v1.t95) || !isRecord(v1.t95.M) || !isRecord(v1.t95.B0)) fail("v1 intervals are required");
  const tM = { lo: num(v1.t95.M.lo, "tM.lo"), hi: num(v1.t95.M.hi, "tM.hi") };
  const tB0 = { lo: num(v1.t95.B0.lo, "tB0.lo"), hi: num(v1.t95.B0.hi, "tB0.hi") };
  if (paperM < tM.lo || paperM > tM.hi || paperB0 < tB0.lo || paperB0 > tB0.hi) fail("paper numbers sit outside the v1 t intervals");
  if (bool(v1v, "ciOverlap", "verdicts.v1")) fail("v1 intervals are recorded as non-overlapping");
  if (str(v1v, "reproduction", "verdicts.v1") !== "reproduced") fail("v1 reproduction stays reproduced");

  const seeds = protocol.v1Seeds;
  if (!Array.isArray(seeds) || seeds.some((seed) => typeof seed !== "number")) fail("protocol.v1Seeds must be numbers");
  const v2Commands = commands.v2;
  const leaceCommands = commands.leace;
  if (!Array.isArray(v2Commands) || !Array.isArray(leaceCommands)) fail("commands must be arrays");

  if (!Array.isArray(parsed.figures)) fail("figures must be an array");
  const figures: FigureSlot[] = parsed.figures.map((figure, index) => {
    if (!isRecord(figure)) fail(`figures[${index}] must be an object`);
    const role = figure.role;
    if (role !== "confirmatory" && role !== "exploratory") fail(`figures[${index}].role is invalid`);
    return {
      id: str(figure, "id", `figures[${index}]`),
      role,
      image: str(figure, "image", `figures[${index}]`),
      source: str(figure, "source", `figures[${index}]`),
    };
  });

  const pretrained: Results["v1"]["pretrained"] = {};
  for (const arm of ["M", "B0", "B3"] as const) {
    const stat = v1.pretrained[arm];
    if (!isRecord(stat)) fail(`v1.pretrained.${arm} is required`);
    pretrained[arm] = { mean: proportion(stat.mean, `v1.${arm}.mean`), sd: proportion(stat.sd, `v1.${arm}.sd`) };
  }

  const positiveCi = pair(positive.ci95, "positiveControl.ci95");
  if (num(caveats.comparedSeeds, "caveats.comparedSeeds") !== nRuns) fail("the caveat seed count does not match the LEACE runs");
  const terms: Record<string, string> = {};
  for (const key of ["sheaf", "zca", "leace", "matched", "prereg", "pp"]) {
    terms[key] = str(parsed.terms, key, "terms");
  }

  const v3Parsed = parseV3(parsed.v3, table2Models);
  return {
    title: str(parsed, "title", "root"),
    authors: str(parsed, "authors", "root"),
    arxiv: str(parsed, "arxiv", "root"),
    arxivVersion: str(parsed, "arxivVersion", "root"),
    venue: str(parsed, "venue", "root"),
    links: {
      paper: str(links, "paper", "links"),
      project: str(links, "project", "links"),
      code: str(links, "code", "links"),
      repo: str(links, "repo", "links"),
    },
    paper: {
      M: paperM,
      B0: paperB0,
      meanGapPp: num(paper.meanGapPp, "paper.meanGapPp"),
      nArchitectures,
      table2Models,
      source: str(paper, "source", "paper"),
    },
    verdicts: {
      v1: {
        label: "inconclusive",
        onRecord: "inconclusive",
        reproduction: "reproduced",
        gapMMinusB3Pp: num(v1v.gapMMinusB3Pp, "verdicts.v1.gapMMinusB3Pp"),
        ciOverlap: false,
        source: str(v1v, "source", "verdicts.v1"),
      },
      v2: {
        label: "falsified",
        reason: str(v2v, "reason", "verdicts.v2"),
        nP2FailConfirmatory: p2c,
        nP2FailHoldout: p2h,
        nP1HoldConfirmatory: p1c,
        nP1HoldHoldout: p1h,
        nP3FailRandom: p3,
        source: str(v2v, "source", "verdicts.v2"),
      },
    },
    p4: { M_authors: p4M, B0: p4B0, reproduced: true, source: str(p4, "source", "p4") },
    rules: {
      p3FailIfCiLoGt: p3Line,
      p4WithinPp: window,
      v1WithinPp: num(rules.v1WithinPp, "rules.v1WithinPp"),
      v1ClaimHoldsAbovePp: num(rules.v1ClaimHoldsAbovePp, "rules.v1ClaimHoldsAbovePp"),
      falsifiedIfAtLeast: num(rules.falsifiedIfAtLeast, "rules.falsifiedIfAtLeast"),
      paperSeed: num(rules.paperSeed, "rules.paperSeed"),
      svdTol: num(rules.svdTol, "rules.svdTol"),
      source: str(rules, "source", "rules"),
    },
    protocol: {
      k: num(protocol.k, "protocol.k"),
      nFacts: num(protocol.nFacts, "protocol.nFacts"),
      split: str(protocol, "split", "protocol"),
      layerFactor: str(protocol, "layerFactor", "protocol"),
      authorEdgeDim: num(protocol.authorEdgeDim, "protocol.authorEdgeDim"),
      confirmatorySeeds: str(protocol, "confirmatorySeeds", "protocol"),
      holdoutSeeds: str(protocol, "holdoutSeeds", "protocol"),
      randomSeeds: str(protocol, "randomSeeds", "protocol"),
      v1Seeds: seeds as number[],
      weightDtype: str(protocol, "weightDtype", "protocol"),
      poolingDtype: str(protocol, "poolingDtype", "protocol"),
      nBootInner: num(protocol.nBootInner, "protocol.nBootInner"),
      nBootOuter: num(protocol.nBootOuter, "protocol.nBootOuter"),
      source: str(protocol, "source", "protocol"),
    },
    v2Models,
    v3: v3Parsed,
    v3b: parseV3b(parsed.v3b, table2Models, v3Parsed),
    v4: parseV4(parsed.v4, table2Models),
    leace: {
      nRuns,
      maxClassMeanGap: num(leace.maxClassMeanGap, "leace.maxClassMeanGap"),
      eraserMeanRelChange: 0,
      eraserMaxRelChange: 0,
      agreeWithRaw: 1,
      maxAbsDiffVsStoredV2: proportion(leace.maxAbsDiffVsStoredV2, "leace.maxAbsDiffVsStoredV2"),
      relIntervalsEntirelyBelowRaw: relBelow,
      relCells: rows.length,
      maxMatchAt: { label: str(leace.maxMatchAt, "label", "leace.maxMatchAt"), split: str(leace.maxMatchAt, "split", "leace.maxMatchAt"), value: maxMatch },
      maxGapAt: { label: str(leace.maxGapAt, "label", "leace.maxGapAt"), split: str(leace.maxGapAt, "split", "leace.maxGapAt"), value: maxGap },
      gpt2: {
        confirmatorySeedMean: proportion(gpt2.confirmatorySeedMean, "leace.gpt2.confirmatorySeedMean"),
        holdoutSeedMean: proportion(gpt2.holdoutSeedMean, "leace.gpt2.holdoutSeedMean"),
        confirmatoryCi: triple(gpt2.confirmatoryCi, "leace.gpt2.confirmatoryCi"),
        holdoutCi: triple(gpt2.holdoutCi, "leace.gpt2.holdoutCi"),
        paperCheck: {
          oursMeanPp: num(gpt2.paperCheck.oursMeanPp, "paperCheck.oursMeanPp"),
          ci95Pp: pair(gpt2.paperCheck.ci95Pp, "paperCheck.ci95Pp"),
          paperPp: paperB0,
          within5: true,
          coversPaper: true,
        },
      },
      rows,
      source: str(leace, "source", "leace"),
    },
    shuffled: {
      chance: proportion(shuffled.chance, "shuffled.chance"),
      allCover: bool(shuffled, "allCover", "shuffled") || fail("shuffled-label intervals are recorded as missing chance"),
      pass: bool(shuffled, "pass", "shuffled") || fail("shuffled-label check is recorded as failed"),
      source: str(shuffled, "source", "shuffled"),
    },
    positiveControl: {
      oracle: proportion(positive.oracle, "positiveControl.oracle"),
      raw: proportion(positive.raw, "positiveControl.raw"),
      ci95: positiveCi,
      pass: bool(positive, "pass", "positiveControl") || fail("positive control is recorded as failed"),
      source: str(positive, "source", "positiveControl"),
    },
    v1: { pretrained, t95: { M: tM, B0: tB0 }, source: str(v1, "source", "v1") },
    terms,
    figures,
    commands: {
      v2: v2Commands as string[],
      leace: leaceCommands as string[],
      v1: str(commands, "v1", "commands"),
      source: str(commands, "source", "commands"),
    },
    caveats: {
      exactMatchSeeds: num(caveats.exactMatchSeeds, "caveats.exactMatchSeeds"),
      comparedSeeds: num(caveats.comparedSeeds, "caveats.comparedSeeds"),
      itemDiffLo: num(caveats.itemDiffLo, "caveats.itemDiffLo"),
      itemDiffHi: num(caveats.itemDiffHi, "caveats.itemDiffHi"),
      itemsAbout: num(caveats.itemsAbout, "caveats.itemsAbout"),
      source: str(caveats, "source", "caveats"),
    },
  };
}

export function classGapText(value: number): string {
  return formatSci(value);
}
