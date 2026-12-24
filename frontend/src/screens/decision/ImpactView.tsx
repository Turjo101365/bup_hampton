import { litres, pct } from '../../lib/format';
import { type Impact } from '../../lib/derive';

export const dedupe = <T extends { label: string }>(xs: T[]) => xs.filter((x, i) => xs.findIndex((y) => y.label === x.label) === i);

export function ImpactView({ im, shipping }: { im: Impact; shipping: boolean }) {
  const benefit = !shipping ? `No shipment is recommended, so the expected outcome is the same as doing nothing.`
    : im.avoided > 0.5 ? null
    : im.avoided < -0.5 ? `This plan is expected to leave ${litres(-im.avoided)} more unmet demand than doing nothing.`
    : im.without.network_unmet_liters <= 0.5 ? `No shortage is expected in ${im.horizon} either way; the shipment builds stock ahead of demand.`
    : `The recommendation doesn’t change the expected shortage in ${im.horizon}.`;
  const col = (label: string, cls: string, fut: Impact['with'], affected: number) => (
    <div className={cls}>
      <span className="kicker">{label}</span>
      <div className="impact-rows">
        <div><span>Expected shortage</span><b>{litres(fut.network_unmet_liters)}</b></div>
        <div><span>Stations affected</span><b>{affected}</b></div>
        <div><span>Service level</span><b>{pct(fut.service_level, 0)}</b></div>
      </div>
    </div>
  );
  return (
    <div className="stack" style={{ gap: 14, marginTop: 6 }}>
      <p className="small muted">Projected over {im.horizon} of simulated time for the whole network. A projection, not a guarantee.</p>
      {shipping ? (
        <div className="vs">
          {col('Without this action', 'before', im.without, im.affectedWithout)}
          {col('With recommendation', 'after', im.with, im.affectedWith)}
        </div>
      ) : <div className="vs one">{col('Expected outcome', 'neutral', im.without, im.affectedWithout)}</div>}
      {benefit ? <p className="benefit plain">{benefit}</p>
        : <p className="benefit"><span className="kicker">Expected benefit</span><b>{litres(im.avoided)}</b> of unmet demand avoided.</p>}
    </div>
  );
}
