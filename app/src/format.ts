const whole = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const cents = new Intl.NumberFormat(undefined, {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const small = new Intl.NumberFormat(undefined, { maximumSignificantDigits: 3 });

export const count = (n: number) => whole.format(n);
export const money = (n: number) => (Math.abs(n) < 1 && n !== 0 ? small : cents).format(n);

export function day(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  if (!y || !m || !d) return iso;
  return new Date(y, m - 1, d).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

const percentage = new Intl.NumberFormat(undefined, {
  style: "percent",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const share = new Intl.NumberFormat(undefined, { style: "percent", maximumFractionDigits: 0 });

export const percent = (n: number) => percentage.format(n);
const share1 = new Intl.NumberFormat(undefined, {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

export const wholePercent = (n: number) => share.format(n);
export const onePercent = (n: number) => share1.format(n);

export function dayShort(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  if (!y || !m || !d) return iso;
  return new Date(y, m - 1, d).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}

const WILSON_Z = 1.959963984540054;

export function wilson(share: number, n: number): [number, number] {
  const z2 = WILSON_Z ** 2;
  const centre = (share + z2 / (2 * n)) / (1 + z2 / n);
  const half =
    (WILSON_Z * Math.sqrt((share * (1 - share)) / n + z2 / (4 * n * n))) / (1 + z2 / n);
  return [centre - half, centre + half];
}

export type Metric = "conversions" | "clicks" | "ctr" | "cvr" | "cpa";

export const METRIC_NAMES: Record<Metric, string> = {
  conversions: "conversions",
  clicks: "clicks",
  ctr: "click rate",
  cvr: "conversion rate",
  cpa: "cost per conversion",
};

export function metricValue(metric: Metric, n: number): string {
  if (metric === "ctr" || metric === "cvr") return percent(n);
  if (metric === "cpa") return money(n);
  return count(n);
}
