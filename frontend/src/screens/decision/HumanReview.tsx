import { Review } from '../../components/Decision';
import type { Recommendation, CurrentView } from '../../api/types';

export function HumanReview({ rec, cur }: { rec: Recommendation; cur: CurrentView }) {
  const g = cur.gate;
  const conf = g?.confidence ?? cur.autonomy.confidence;
  const min = cur.autonomy.thresholds.autonomous_min;
  const reasons = g?.reasons ?? [];
  const why = !g ? 'The approval gate hasn’t evaluated this recommendation yet.'
    : !g.executable ? (reasons.some((r) => r.includes('stale')) ? 'The simulator data is out of date, so this recommendation can’t be carried out. It is shown for review only.' : 'Every shipment in this plan is blocked by a safety check, so it can’t be carried out.')
    : !g.requires_human ? 'Confidence is high and the shipment is routine, so FuelGuard may send it automatically. You can still reject it.'
    : conf < min ? `Because confidence is below the automatic-action threshold (${Math.round(min * 100)}%), a human must review this recommendation.`
    : g.mode === 'MANUAL' ? 'FuelGuard is in review-everything mode, so every action needs a human.'
    : reasons.some((r) => r.startsWith('containment')) ? 'Plans that share a shortage between stations always need a human.'
    : reasons.some((r) => r.includes('auto limit') || r.includes('routine')) ? 'This shipment is larger than FuelGuard may send on its own, so a human must approve it.'
    : 'A safety rule requires a human to approve this recommendation.';
  return (
    <div className="mc" style={{ marginTop: 8 }}>
      <div className="s5 stack" style={{ gap: 8 }}>
        <span className="small muted">FuelGuard confidence</span>
        <span className="big" style={{ color: conf >= min ? 'var(--ok)' : conf >= cur.autonomy.thresholds.manual_below ? 'var(--warn)' : 'var(--crit)' }}>{Math.round(conf * 100)}%</span>
        <div className="confbar"><i style={{ width: `${conf * 100}%` }} /><b style={{ left: `${min * 100}%` }} title={`Automatic-action threshold ${Math.round(min * 100)}%`} /></div>
        <p className="small">{why}</p>
        {reasons.length > 0 && <details className="more"><summary>Technical details: approval gate</summary>
          <ul className="xsmall muted" style={{ margin: '8px 0 0', paddingLeft: 18 }}>{reasons.map((r, i) => <li key={i} className="mono">{r}</li>)}</ul></details>}
      </div>
      <div className="s7">
        <Review rec={rec} gate={g} stage={cur.record_stage} />
      </div>
    </div>
  );
}
