import { formatStat } from "@/lib/format";
import type { Arm, ModelResult, Stat } from "@/lib/results";

type Condition = {
  id: string;
  label: string;
  stats: Record<string, Stat>;
  showPaper: boolean;
};

const WIDTH = 760;
const LABEL_W = 148;
const STAT_W = 112;
const PAD_R = 8;
const AXIS_H = 26;
const BAR_H = 8;
const TRACK = 20;

function conditionsFor(model: ModelResult): Condition[] {
  const conditions: Condition[] = [];
  if (model.pretrained && Object.keys(model.pretrained).length > 0) {
    conditions.push({ id: "pretrained", label: "Pretrained", stats: model.pretrained, showPaper: true });
  }
  if (model.randomWeights && Object.keys(model.randomWeights).length > 0) {
    conditions.push({
      id: "random",
      label: "Random weights",
      stats: model.randomWeights,
      showPaper: false,
    });
  }
  return conditions;
}

export function ResultsChart({ model, arms }: { model: ModelResult; arms: Arm[] }) {
  const conditions = conditionsFor(model);
  if (conditions.length === 0) return null;

  const rowH = 14 + conditions.length * TRACK;
  const height = arms.length * rowH + AXIS_H + 8;
  const plotX = LABEL_W;
  const plotW = WIDTH - LABEL_W - STAT_W - PAD_R;
  const xOf = (value: number) => plotX + (Math.min(100, Math.max(0, value)) / 100) * plotW;
  const titleId = `chart-${model.id}`;

  return (
    <div className="chart-scroll mt-6">
      <svg
        viewBox={`0 0 ${WIDTH} ${height}`}
        role="img"
        aria-labelledby={titleId}
        className="w-full"
      >
        <title id={titleId}>{`${model.label} retrieval by arm. Bars are the mean. Whiskers are one standard deviation.`}</title>
        {[0, 25, 50, 75, 100].map((tick) => (
          <g key={tick}>
            <line
              x1={xOf(tick)}
              x2={xOf(tick)}
              y1={0}
              y2={arms.length * rowH}
              stroke="#e4ddd2"
              strokeWidth={1}
            />
            <text x={xOf(tick)} y={height - 6} textAnchor="middle" fill="#5e584f" fontSize={11}>{tick}</text>
          </g>
        ))}
        {arms.map((arm, armIndex) => {
          const top = armIndex * rowH;
          return (
            <g key={arm.id}>
              <text x={0} y={top + rowH / 2 + 4} fill="#1a1814" fontSize={13} fontWeight={650}>{arm.id}</text>
              {conditions.map((condition, conditionIndex) => {
                const stat = condition.stats[arm.id];
                const y = top + 26 + conditionIndex * TRACK;
                const paper = condition.showPaper ? model.paper?.[arm.id] : undefined;
                return (
                  <g key={condition.id}>
                    <text x={36} y={y + 8} fill="#5e584f" fontSize={11}>{condition.label}</text>
                    {stat ? (
                      <>
                        <rect
                          x={plotX}
                          y={y}
                          width={Math.max(0, xOf(stat.mean) - plotX)}
                          height={BAR_H}
                          fill={condition.id === "pretrained" ? "#1a1814" : "#c4bdb2"}
                        />
                        <line
                          x1={xOf(stat.mean - stat.sd)}
                          x2={xOf(stat.mean + stat.sd)}
                          y1={y + BAR_H / 2}
                          y2={y + BAR_H / 2}
                          stroke={condition.id === "pretrained" ? "#1a1814" : "#8a8478"}
                          strokeWidth={1.25}
                        />
                        <line
                          x1={xOf(stat.mean - stat.sd)}
                          x2={xOf(stat.mean - stat.sd)}
                          y1={y + 1}
                          y2={y + BAR_H - 1}
                          stroke={condition.id === "pretrained" ? "#1a1814" : "#8a8478"}
                          strokeWidth={1.25}
                        />
                        <line
                          x1={xOf(stat.mean + stat.sd)}
                          x2={xOf(stat.mean + stat.sd)}
                          y1={y + 1}
                          y2={y + BAR_H - 1}
                          stroke={condition.id === "pretrained" ? "#1a1814" : "#8a8478"}
                          strokeWidth={1.25}
                        />
                      </>
                    ) : null}
                    {paper !== undefined ? (
                      <line
                        x1={xOf(paper)}
                        x2={xOf(paper)}
                        y1={y - 3}
                        y2={y + BAR_H + 3}
                        stroke="#8c3a2f"
                        strokeWidth={1.5}
                      />
                    ) : null}
                    <text x={WIDTH - PAD_R} y={y + 8} textAnchor="end" fill="#1a1814" fontSize={12}>{stat ? formatStat(stat) : "—"}</text>
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
