import { Chip } from '../../components/ui';
import { uniqueSignals, type DemandEvidence } from '../../lib/derive';
import type { NetworkSnapshot, Recommendation } from '../../api/types';

export function Detected({ snap, rec, ev, live }: { snap: NetworkSnapshot; rec: Recommendation; ev: DemandEvidence | null; live: boolean }) {
  const signals = uniqueSignals(snap, rec);
  return (
    <div className="stack" style={{ gap: 12, marginTop: 10 }}>
      {ev ? (
        <dl className="stat">
          <dt>Current demand (average of the last 4 steps)</dt><dd>{Math.round(ev.current)} L per step</dd>
          <dt>Normal demand (typical range over the previous {ev.baselineTicks} steps)</dt><dd>{Math.round(ev.low)}–{Math.round(ev.high)} L per step</dd>
          <dt>Change vs typical (median {Math.round(ev.median)} L)</dt><dd>{ev.changePct >= 0 ? '+' : ''}{Math.round(ev.changePct * 100)}%</dd>
          <dt>Flagged as unusual</dt><dd>{ev.anomaly ? 'Yes (outside the p10–p90 band by more than 10%)' : 'No'}</dd>
        </dl>
      ) : <p className="small muted">{live ? 'No per-station demand comparison for this situation.' : 'The demand comparison needs the live backend (example data now).'}</p>}
      <div>
        <span className="kicker">Detector signals ({signals.length})</span>
        {signals.length ? <div className="list">{signals.slice(0, 8).map((s, i) => (
          <div key={i} className="row" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}><Chip tone={s.severity === 'crit' ? 'crit' : s.severity === 'warn' ? 'warn' : 'idle'}>{s.kind.replace(/_/g, ' ')}</Chip><span className="small grow mono" style={{ fontSize: 12 }}>{s.text}</span></div>))}</div>
          : <p className="empty">Nothing unusual detected at this step.</p>}
      </div>
      <p className="xsmall muted">Source: the simulator’s demand history (<code>/v1/demand-history</code>). The intelligence service’s detector flags residual z-scores against the forecast and reads live station, route and event status changes.</p>
    </div>
  );
}

export function DemandSpark({ ev }: { ev: DemandEvidence }) {
  const W = 560, H = 130, p = 6;
  const max = Math.max(ev.high * 1.2, ...ev.series.map((s) => s.v), 1);
  const x = (i: number) => p + (i / Math.max(1, ev.series.length - 1)) * (W - 2 * p);
  const y = (v: number) => H - p - (v / max) * (H - 2 * p);
  const pts = ev.series.map((s, i) => `${x(i)},${y(s.v)}`).join(' ');
  const last = ev.series.length - 4;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label="Demand per step against the normal range">
      <rect x={p} y={y(ev.high)} width={W - 2 * p} height={Math.max(1, y(ev.low) - y(ev.high))} fill="var(--lime-soft)" />
      <text x={W - p} y={y(ev.high) - 4} textAnchor="end" style={{ font: '600 10px var(--f-body)', fill: 'var(--ok)' }}>normal demand</text>
      <polyline points={pts} fill="none" stroke="var(--ink-3)" strokeWidth={1.6} />
      <polyline points={ev.series.slice(last).map((s, i) => `${x(last + i)},${y(s.v)}`).join(' ')} fill="none" stroke={ev.anomaly ? 'var(--crit)' : 'var(--ink)'} strokeWidth={2.6} />
      <circle cx={x(ev.series.length - 1)} cy={y(ev.series[ev.series.length - 1].v)} r={4} fill={ev.anomaly ? 'var(--crit)' : 'var(--ink)'} />
      <text x={x(ev.series.length - 1) - 8} y={y(ev.series[ev.series.length - 1].v) - 8} textAnchor="end" style={{ font: '600 11px var(--f-body)', fill: ev.anomaly ? 'var(--crit)' : 'var(--ink)' }}>now</text>
    </svg>
  );
}
