import { fuelName, litres, placeName } from '../../lib/format';
import { invOf } from './stock';
import type { NetworkSnapshot, Recommendation } from '../../api/types';
import { focus } from '../../lib/derive';

export function Forecast({ snap, rec, f }: { snap: NetworkSnapshot; rec: Recommendation; f: NonNullable<ReturnType<typeof focus>> }) {
  const r = f.risk!;
  const risks = rec.risks.filter((x) => x.hours_to_stockout != null && x.hours_to_stockout < 99).sort((a, b) => b.p_stockout - a.p_stockout).slice(0, 6);
  return (
    <div className="stack" style={{ gap: 12, marginTop: 10 }}>
      <dl className="stat">
        <dt>Probability of running out within the forecast window</dt><dd>{Math.round(r.p_stockout * 100)}%</dd>
        <dt>Time until shortage</dt><dd>{r.hours_to_stockout != null ? `${r.hours_to_stockout.toFixed(1)} h` : '—'}</dd>
        <dt>In the tank now</dt><dd>{litres(invOf(snap, f))}</dd>
        <dt>Already on the way</dt><dd>{litres(snap.in_transit_totals[f.station_id]?.[f.fuel] ?? 0)}</dd>
        <dt>Backup route</dt><dd>{snap.routes.filter((x) => x.destination_station_id === f.station_id).length > 1 ? 'Yes' : 'No, single route'}</dd>
        <dt>Forecast model</dt><dd className="mono">{rec.versions.forecast_model ?? '—'}</dd>
      </dl>
      <div>
        <span className="kicker">Risk ranking</span>
        <div className="list">{risks.map((x) => (
          <div key={x.station_id + x.fuel_type} className="row between small">
            <span>{placeName(snap, x.station_id)} · {fuelName(x.fuel_type)}</span>
            <span className="mono xsmall">{x.hours_to_stockout?.toFixed(1)} h · P={x.p_stockout.toFixed(2)}</span>
          </div>))}</div>
      </div>
      <p className="xsmall muted">The forecaster predicts demand per station and fuel with p10–p90 bands. The risk engine projects stock step by step (current stock + fuel on the way + scheduled supply − forecast demand) and reports the time to a stockout and its probability.</p>
    </div>
  );
}

export function InventoryProjection({ inv, hrs, capacity }: { inv: number; hrs: number; capacity: number }) {
  const W = 560, H = 170, pl = 48, pr = 14, pt = 12, pb = 26;
  const span = Math.max(4, Math.ceil(hrs * 1.35));
  const x = (h: number) => pl + (h / span) * (W - pl - pr);
  const y = (v: number) => pt + (1 - v / Math.max(inv, 1)) * (H - pt - pb);
  const crit = Math.min(inv * 0.9, 0.1 * capacity);
  const stepH = Math.max(1, Math.ceil(span / 8));
  const ticks = Array.from({ length: Math.floor(span / stepH) + 1 }, (_, i) => i * stepH);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label={`Stock projected to run out in about ${hrs.toFixed(1)} hours`}>
      <rect x={pl} y={y(crit)} width={W - pl - pr} height={H - pb - y(crit)} fill="var(--crit-bg)" />
      {[0, 0.5, 1].map((g) => <text key={g} x={pl - 6} y={y(inv * g) + 3} textAnchor="end" style={{ font: '500 10px var(--f-mono)', fill: 'var(--ink-3)' }}>{Math.round(inv * g).toLocaleString()}</text>)}
      <line x1={x(0)} y1={y(inv)} x2={x(hrs)} y2={y(0)} stroke="var(--ink)" strokeWidth={2.4} />
      <line x1={x(hrs)} y1={pt} x2={x(hrs)} y2={H - pb} stroke="var(--crit)" strokeDasharray="4 4" />
      <text x={x(hrs)} y={pt + 10} textAnchor={x(hrs) > W - 90 ? 'end' : 'start'} dx={x(hrs) > W - 90 ? -6 : 6} style={{ font: '600 11px var(--f-body)', fill: 'var(--crit)' }}>runs short ≈ {hrs.toFixed(1)} h</text>
      {ticks.map((h) => <text key={h} x={x(h)} y={H - 8} textAnchor="middle" style={{ font: '500 10px var(--f-mono)', fill: 'var(--ink-3)' }}>{h === 0 ? 'now' : `+${h}h`}</text>)}
    </svg>
  );
}
