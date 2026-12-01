export function roundHalfUp(value: number, digits: number): string {
  if (!Number.isFinite(value)) {
    throw new Error(`Expected a finite number, received ${String(value)}`);
  }
  const factor = 10 ** digits;
  const scaled = Math.abs(value) * factor;
  const rounded = Math.floor(scaled + 0.5 + 1e-9);
  const signed = value < 0 ? -rounded : rounded;
  return (signed / factor).toFixed(digits);
}

/** `proportion` is a fraction in [0, 1]. The result is a percent string. */
export function formatPercent(proportion: number, digits = 2): string {
  return roundHalfUp(proportion * 100, digits);
}

export function formatSeeds(seeds: number[]): string {
  if (seeds.length === 0) return "";
  const sorted = [...seeds].sort((a, b) => a - b);
  const contiguous = sorted.every((value, index) => index === 0 || value === sorted[index - 1] + 1);
  if (contiguous && sorted.length > 1) return `${sorted[0]}–${sorted[sorted.length - 1]}`;
  return sorted.join(", ");
}

/** Two significant figures in the mantissa, matching the note’s 3.67e-8 style. */
export function formatSci(value: number): string {
  if (!Number.isFinite(value) || value === 0) {
    throw new Error(`Expected a non-zero finite number, received ${String(value)}`);
  }
  const exp = Math.floor(Math.log10(Math.abs(value)));
  const mantissa = value / 10 ** exp;
  return `${roundHalfUp(mantissa, 2)}e${exp}`;
}
