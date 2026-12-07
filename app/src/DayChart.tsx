export interface ChartDay {
  day: string;
  lo: number;
  point: number;
  hi: number;
  seen: number;
}

const WIDTH = 640;
const HEIGHT = 170;
const LEFT = 36;
const RIGHT = 10;
const TOP = 10;
const BOTTOM = 22;

export function DayChart({ days, label }: { days: ChartDay[]; label: string }) {
  if (days.length === 0) return null;
  const max = Math.max(1, ...days.map((d) => d.hi)) * 1.1;
  const x = (i: number) =>
    days.length === 1
      ? (LEFT + WIDTH - RIGHT) / 2
      : LEFT + (i / (days.length - 1)) * (WIDTH - LEFT - RIGHT);
  const y = (value: number) => TOP + (1 - value / max) * (HEIGHT - TOP - BOTTOM);
  const line = (pick: (d: ChartDay) => number) =>
    days.map((d, i) => `${x(i).toFixed(1)},${y(pick(d)).toFixed(1)}`).join(" ");
  const band = [
    ...days.map((d, i) => `${x(i).toFixed(1)},${y(d.hi).toFixed(1)}`),
    ...days.map((_, i) => days.length - 1 - i).map((i) => `${x(i).toFixed(1)},${y(days[i]?.lo ?? 0).toFixed(1)}`),
  ].join(" ");
  return (
    <svg className="chart" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={label}>
      {[0, 0.5, 1].map((f) => (
        <g key={f}>
          <line className="grid" x1={LEFT} x2={WIDTH - RIGHT} y1={y(max * f)} y2={y(max * f)} />
          <text x={0} y={y(max * f) + 3}>
            {Math.round(max * f)}
          </text>
        </g>
      ))}
      <polygon className="band" points={band} />
      <polyline className="seenl" points={line((d) => d.seen)} />
      <polyline className="line" points={line((d) => d.point)} />
      {days.map((d, i) => (
        <text key={d.day} x={x(i)} y={HEIGHT - 6} textAnchor="middle">
          {Number(d.day.slice(8))}
        </text>
      ))}
    </svg>
  );
}
