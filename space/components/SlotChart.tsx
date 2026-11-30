import { formatNumber } from "@/lib/format";
import type { Point, SeriesSlot } from "@/lib/results";

const COLORS = ["#1a1814", "#8c3a2f", "#2f5d50", "#8a6a2f"];
const WIDTH = 720;
const HEIGHT = 280;
const PAD = { top: 16, right: 16, bottom: 42, left: 40 };

function axisLabel(value: string | number): string {
  if (typeof value === "number") {
    if (Number.isInteger(value)) return String(value);
    return formatNumber(value);
  }
  const numeric = Number(value);
  if (value.trim() !== "" && Number.isFinite(numeric) && Number.isInteger(numeric)) return String(numeric);
  return value;
}

function domain(values: number[]): [number, number] {
  if (values.length === 0) return [0, 1];
  if (values.every((value) => value >= 0 && value <= 100)) return [0, 100];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = (max - min || 1) * 0.08;
  return [min - pad, max + pad];
}

export function SlotChart({ slot }: { slot: SeriesSlot }) {
  const points = slot.points;
  if (!points || points.length === 0) return null;

  const yValues = points.flatMap((point) =>
    slot.series.map((series) => point[series.key]).filter((value): value is number => typeof value === "number"),
  );
  const [yMin, yMax] = domain(yValues);
  const innerW = WIDTH - PAD.left - PAD.right;
  const innerH = HEIGHT - PAD.top - PAD.bottom;
  const yOf = (value: number) => PAD.top + ((yMax - value) / (yMax - yMin || 1)) * innerH;

  const rawX = points.map((point) => point[slot.xKey]);
  const numericX = rawX.every((value) => typeof value === "number");
  const xNumbers = numericX ? (rawX as number[]) : [];
  const xMin = numericX ? Math.min(...xNumbers) : 0;
  const xMax = numericX ? Math.max(...xNumbers) : Math.max(points.length - 1, 1);
  const xSpan = xMax - xMin || 1;
  const xOf = (point: Point, index: number) => {
    if (numericX) return PAD.left + (((point[slot.xKey] as number) - xMin) / xSpan) * innerW;
    return PAD.left + ((index + 0.5) / points.length) * innerW;
  };

  const yTicks = yMin === 0 && yMax === 100 ? [0, 25, 50, 75, 100] : [yMin, (yMin + yMax) / 2, yMax];
  const titleId = `slot-${slot.id}`;

  return (
    <div className="chart-scroll mt-4">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-labelledby={titleId} className="w-full">
        <title id={titleId}>{slot.title}</title>
        {yTicks.map((tick) => (
          <g key={tick}>
            <line x1={PAD.left} x2={WIDTH - PAD.right} y1={yOf(tick)} y2={yOf(tick)} stroke="#e4ddd2" />
            <text x={PAD.left - 8} y={yOf(tick) + 4} textAnchor="end" fill="#5e584f" fontSize={11}>{formatTick(tick)}</text>
          </g>
        ))}
        {slot.kind === "lines"
          ? slot.series.map((series, seriesIndex) => {
              const color = COLORS[seriesIndex % COLORS.length];
              const coords = points.map((point, index) => `${xOf(point, index)},${yOf(point[series.key] as number)}`);
              return (
                <g key={series.key}>
                  <polyline fill="none" stroke={color} strokeWidth={1.75} points={coords.join(" ")} />
                  {points.map((point, index) => (
                    <circle
                      key={`${series.key}-${index}`}
                      cx={xOf(point, index)}
                      cy={yOf(point[series.key] as number)}
                      r={3}
                      fill={color}
                    />
                  ))}
                </g>
              );
            })
          : points.map((point, index) => {
              const groupW = Math.min(48, innerW / (points.length * 1.6));
              const barW = groupW / slot.series.length;
              return (
                <g key={index}>
                  {slot.series.map((series, seriesIndex) => {
                    const value = point[series.key] as number;
                    const x = xOf(point, index) - groupW / 2 + seriesIndex * barW;
                    return (
                      <rect
                        key={series.key}
                        x={x}
                        y={yOf(value)}
                        width={Math.max(barW - 2, 2)}
                        height={Math.max(0, yOf(yMin) - yOf(value))}
                        fill={COLORS[seriesIndex % COLORS.length]}
                      />
                    );
                  })}
                </g>
              );
            })}
        {points.map((point, index) => (
          <text key={`x-${index}`} x={xOf(point, index)} y={HEIGHT - 16} textAnchor="middle" fill="#5e584f" fontSize={11}>{axisLabel(point[slot.xKey])}</text>
        ))}
      </svg>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted">
        {slot.series.map((series, index) => (
          <li key={series.key} className="inline-flex items-center gap-2">
            <span
              className="inline-block h-2 w-5"
              style={{ background: COLORS[index % COLORS.length] }}
              aria-hidden="true"
            />
            {series.label}
          </li>
        ))}
      </ul>
    </div>
  );
}

function formatTick(value: number): string {
  if (Number.isInteger(value)) return String(value);
  return formatNumber(value);
}

export function SlotTable({ slot }: { slot: SeriesSlot }) {
  const points = slot.points;
  if (!points || points.length === 0) return null;
  return (
    <div className="chart-scroll mt-4">
      <table className="results-table">
        <caption>{slot.title}, from data/results.json.</caption>
        <thead>
          <tr>
            <th scope="col">{slot.xKey}</th>
            {slot.series.map((series) => (
              <th key={series.key} scope="col">
                {series.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {points.map((point, index) => (
            <tr key={index}>
              <th scope="row" className="text-left font-normal">
                {axisLabel(point[slot.xKey])}
              </th>
              {slot.series.map((series) => {
                const value = point[series.key];
                const sd = point[`${series.key}Sd`];
                return (
                  <td key={series.key}>
                    {typeof value === "number" ? formatNumber(value) : value}
                    {typeof sd === "number" ? ` ± ${formatNumber(sd)}` : ""}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
