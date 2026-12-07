interface RangeBarProps {
  soFar: number;
  lo: number;
  point: number;
  hi: number;
  scale: number;
  label: string;
}

const pct = (value: number, scale: number) =>
  `${Math.max(0, Math.min(100, (value / scale) * 100))}%`;

export function RangeBar({ soFar, lo, point, hi, scale, label }: RangeBarProps) {
  return (
    <div className="range-box" role="img" aria-label={label}>
      <span className="seenbar" style={{ width: pct(soFar, scale) }} />
      <span
        className="range"
        style={{ left: pct(lo, scale), width: pct(hi - lo, scale) }}
      />
      <span className="pt" style={{ left: pct(point, scale) }} />
    </div>
  );
}
