interface AxisProps {
  lo: number;
  point: number;
  hi: number;
  label: string;
}

export function Axis({ lo, point, hi, label }: AxisProps) {
  const min = Math.min(0, lo);
  const max = Math.max(0, hi);
  const span = max - min || 1;
  const at = (value: number) => `${((value - min) / span) * 100}%`;
  return (
    <div className="axis" role="img" aria-label={label}>
      <span className="zero" style={{ left: at(0) }} />
      <span className="range" style={{ left: at(lo), width: `${((hi - lo) / span) * 100}%` }} />
      <span className="pt" style={{ left: at(point) }} />
      <span className="zero-label" style={{ left: at(0) }}>
        0
      </span>
    </div>
  );
}
