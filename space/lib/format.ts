export function formatNumber(value: number): string {
  if (!Number.isFinite(value)) {
    throw new Error(`Expected a finite number, received ${String(value)}`);
  }
  const rounded = Math.round(value * 1000) / 1000;
  const tenths = rounded.toFixed(1);
  if (Math.abs(rounded - Number(tenths)) < 1e-9) return tenths;
  return String(rounded);
}

export function formatStat(stat: { mean: number; sd: number }): string {
  return `${formatNumber(stat.mean)} ± ${formatNumber(stat.sd)}`;
}

export function formatPercentStat(stat: { mean: number; sd: number }): string {
  return `${formatNumber(stat.mean)}% ± ${formatNumber(stat.sd)}`;
}

export function formatSeeds(seeds: number[]): string {
  if (seeds.length === 0) return "";
  const sorted = [...seeds].sort((a, b) => a - b);
  const contiguous = sorted.every((value, index) => index === 0 || value === sorted[index - 1] + 1);
  if (contiguous && sorted.length > 1) return `${sorted[0]}–${sorted[sorted.length - 1]}`;
  return sorted.join(", ");
}
