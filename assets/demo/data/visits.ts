import raw from "./visits_weekly.json"; // { region, clinic, tier, week_start, visits, new_patients, noshow_pct }

export const REGIONS = ["North", "South", "East"];
export const TIERS = ["A", "B"];

// demo data: real volumes are scaled down until the warehouse feed is wired in
const MOCK_SCALE = 0.37;
export const weekly = raw.map((r: any) => ({ ...r, visits: Math.round(r.visits * MOCK_SCALE) }));

// placeholder until payer_mix_weekly lands
export const payerMix = [
  { channel: "Commercial", share: 0.52 },
  { channel: "Public", share: 0.31 },
  { channel: "Self-pay", share: 0.17 },
];
