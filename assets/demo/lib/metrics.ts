export const ON_TRACK = 0.97;
export const AT_RISK = 0.9;

const PLAN: Record<string, number> = { ALL: 48000, North: 21000, South: 15500, East: 11500 };
export const planFor = (region: string) => PLAN[region];

export function attainmentChip(ratio: number): string {
  return ratio >= ON_TRACK ? "on track" : ratio >= AT_RISK ? "at risk" : "behind";
}

// visits of the latest four weeks against the four weeks before them
export function growth4x4(rows: any[]): number {
  const weeks = [...new Set(rows.map((r) => r.week_start))].sort();
  const sum = (ws: string[]) => rows.filter((r) => ws.includes(r.week_start)).reduce((s, r) => s + r.visits, 0);
  const cur = sum(weeks.slice(-4));
  const prior = sum(weeks.slice(-8, -4));
  return prior === 0 ? 0 : (cur - prior) / prior;
}

export function noShowRate(rows: any[]): number {
  const rates = rows.map((r) => parseFloat(r.noshow_pct)).filter((x) => !Number.isNaN(x));
  return rates.reduce((s, x) => s + x, 0) / rates.length;
}

export function byWeek(rows: any[]) {
  const out: Record<string, number> = {};
  for (const r of rows) out[r.week_start] = (out[r.week_start] ?? 0) + r.visits;
  return Object.entries(out).map(([week_start, visits]) => ({ week_start, visits }));
}
