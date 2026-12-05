import { formatPercent, roundHalfUp } from "@/lib/format";
import type { Contrast, Results } from "@/lib/results";

/** A proportion in [0, 1], printed as a percent. */
export function pp(proportion: number, digits = 2): string {
  return formatPercent(proportion, digits);
}

/** A value that is already in percent or percentage points. */
export function already(value: number, digits = 2): string {
  return roundHalfUp(value, digits);
}

export function interval(contrast: Contrast): string {
  return `${pp(contrast.estimate)} [${pp(contrast.ci95[0])}, ${pp(contrast.ci95[1])}]`;
}

export function count(value: number): string {
  if (!Number.isInteger(value)) {
    throw new Error(`Expected an integer, received ${value}`);
  }
  return String(value);
}

/** "A", "A and B", "A, B and C". */
export function listText(items: string[]): string {
  if (items.length === 0) throw new Error("listText needs at least one item");
  if (items.length === 1) return items[0];
  return `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
}

export function termText(results: Results): Record<"sheaf" | "zca" | "leace" | "matched" | "prereg" | "pp", string> {
  const k = count(results.protocol.k);
  return {
    sheaf: `Sheaf H⁰. ${results.terms.sheaf} It keeps ${k} of those directions.`,
    zca: `ZCA. ${results.terms.zca}`,
    leace: `LEACE. ${results.terms.leace}`,
    matched: `Matched ${k}D. ${results.terms.matched} That width is ${k}.`,
    prereg: `Pre-registration. ${results.terms.prereg}`,
    pp: `pp. ${results.terms.pp}`,
  };
}
