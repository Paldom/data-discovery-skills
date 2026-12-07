import { growth4x4, attainmentChip, planFor, noShowRate, byWeek } from "../../lib/metrics";
import { REGIONS, TIERS, weekly, payerMix } from "../../data/visits";
import { Tile, LineChart, Sparkline, Donut } from "../../components";

type Params = { region?: string; tier?: string };

export default function VisitsPage({ searchParams }: { searchParams: Params }) {
  const region = searchParams.region ?? "ALL";
  const tier = searchParams.tier ?? "ALL";
  const inScope = weekly.filter(
    (r) => (region === "ALL" || r.region === region) && (tier === "ALL" || r.tier === tier),
  );
  const weeks = [...new Set(inScope.map((r) => r.week_start))].sort().slice(-13);
  const cur = inScope.filter((r) => weeks.includes(r.week_start));
  const visits = cur.reduce((s, r) => s + r.visits, 0);
  const ratio = visits / planFor(region);
  const board = Object.values(
    cur.reduce((acc: any, r) => {
      (acc[r.clinic] ??= { clinic: r.clinic, tier: r.tier, visits: 0, last8: [] }).visits += r.visits;
      acc[r.clinic].last8 = [...acc[r.clinic].last8, r.visits].slice(-8);
      return acc;
    }, {}),
  ).sort((a: any, b: any) => b.visits - a.visits);
  return (
    <main>
      <h1>Clinic visits</h1>
      <select name="region" defaultValue={region}>
        <option value="ALL">All regions</option>
        {REGIONS.map((r) => <option key={r} value={r}>{r}</option>)}
      </select>
      <select name="tier" defaultValue={tier}>
        <option value="ALL">All tiers</option>
        {TIERS.map((t) => <option key={t} value={t}>Tier {t}</option>)}
      </select>
      <Tile title="Visits, last 13 weeks" value={visits.toLocaleString()} />
      <Tile title="New patients" value={cur.reduce((s, r) => s + r.new_patients, 0).toLocaleString()} />
      <Tile title="No-show rate" value={noShowRate(cur).toFixed(1) + "%"} caption="average of weekly clinic rates" />
      <Tile title="4-week growth" value={(growth4x4(inScope) * 100).toFixed(1) + "%"} />
      <Tile title="Visits vs plan" value={Math.round(ratio * 100) + "%"} chip={attainmentChip(ratio)} />
      <LineChart title="Weekly visits" data={byWeek(cur)} x="week_start" y="visits" dashedLast />
      <Donut title="Payer mix" data={payerMix} />
      <table>
        <caption>Clinic leaderboard</caption>
        <thead><tr><th>Clinic</th><th>Tier</th><th>Visits</th><th>Trend</th></tr></thead>
        <tbody>
          {board.map((c: any, i) => (
            <tr key={c.clinic}>
              <td><a href={`/clinics/${c.clinic}?tier=${tier}`}>{i + 1}. {c.clinic}</a></td>
              <td>{c.tier}</td>
              <td>{c.visits.toLocaleString()}</td>
              <td><Sparkline points={c.last8} highlight="last" /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <footer>Data through {weeks[weeks.length - 1]}</footer>
    </main>
  );
}
