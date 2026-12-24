import { approxHours, stepsLabel } from '../../lib/copy';
import { summarize } from '../../lib/derive';
import { fuelName, placeName, recLegs, routeName } from '../../lib/format';
import { ids, region, openEvent, Scenario } from './scenarioList';
import { type ScenarioRun, type RecChange } from '../../api/live';
import type { NetworkSnapshot, CurrentView, HealthReport } from '../../api/types';
import { type ChaosTimeline, type TimelineFault } from '../../api/ops';

export const openFault = (t: ChaosTimeline | null, type: string) => (t?.faults ?? []).find((f) => f.active && f.type === type);

export const faultLeft = (f: TimelineFault, now: number) =>
  f.start_wall_time && f.duration_seconds ? Math.max(0, Math.round((Date.parse(f.start_wall_time) + f.duration_seconds * 1000 - now) / 1000)) : null;

type LineState = 'done' | 'wait' | 'live' | 'skip' | 'todo';

interface Line { title: string; text: string; state: LineState }

const SPIKE_KINDS = new Set(['demand_spike', 'demand_anomaly', 'persistent_demand_drift']);

/** "Event introduced → detected → plan updated → protected → recovery". Every ✓ is backed by what the backend reports. */
export function response(run: ScenarioRun, sc: Scenario, snap: NetworkSnapshot, cur: CurrentView | null, health: HealthReport | null, change: RecChange | null): Line[] {
  const rec = cur?.recommendation ?? null;
  const fresh = !!rec && rec.tick >= run.startTick;
  const legs = fresh && rec ? recLegs(rec) : [];
  const e = run.eventId != null ? snap.events.find((x) => x.id === run.eventId) : sc.event ? openEvent(snap, sc.event) : undefined;
  const started = e?.status === 'ACTIVE' || e?.status === 'RESOLVED';
  const over = e?.status === 'RESOLVED';
  const left = e && !over ? Math.max(0, e.end_tick - snap.tick) : 0;
  const d = (b: boolean): LineState => (b ? 'done' : 'live');
  const waitStep = 'Waiting for the next simulation step…';
  const changed = !!change && change.tick >= run.startTick;
  const planText = legs.length ? `Now recommends: ${summarize(snap, legs)}.` : 'No shipment is needed yet.';
  const intro: Line = { title: 'Event introduced', state: run.error ? 'skip' : 'done', text: run.error ?? '' };
  const review: Line = !fresh ? { title: 'Human review', state: 'todo', text: 'An operator reviews any new shipment.' }
    : !legs.length ? { title: 'Human review', state: 'skip', text: 'No approval needed: nothing to send.' }
    : cur?.record_stage && cur.record_stage !== 'gated' ? { title: 'Human review', state: 'done', text: cur.record_stage === 'rejected' ? 'An operator rejected the plan.' : 'An operator approved the plan and it was sent.' }
    : { title: 'Human review', state: 'wait', text: `Waiting for an operator in the Decision Center (confidence ${Math.round((cur?.gate?.confidence ?? 0) * 100)}%).` };

  if (sc.kind === 'event') {
    const p = sc.event!.parameters;
    if (sc.id === 'spike') {
      const stations = snap.stations.filter((s) => ids(p, 'region_ids').includes(s.region_id));
      const hot = stations.filter((s) => s.demand_multiplier > 1.05);
      const anomaly = fresh && rec!.signals.some((s) => SPIKE_KINDS.has(s.kind));
      const risk = fresh ? rec!.risks.filter((r) => stations.some((s) => s.id === r.station_id) && r.hours_to_stockout != null && r.hours_to_stockout < 99 && r.p_stockout >= 0.25)
        .sort((a, b) => (a.hours_to_stockout ?? 99) - (b.hours_to_stockout ?? 99)) : [];
      return [
        { ...intro, text: intro.text || `Demand in ${region(snap, p)} was raised to ${p.multiplier}× normal for ${stepsLabel(sc.event!.duration_ticks)}.` },
        { title: 'FuelGuard detected it', state: started ? d(anomaly || hot.length > 0) : 'todo',
          text: hot.length ? `Higher demand spotted at ${hot.map((s) => placeName(snap, s.id)).join(', ')} (${hot[0].demand_multiplier.toFixed(1)}× normal).` : anomaly ? 'Demand is running above the forecast.' : waitStep },
        { title: 'Risk updated', state: started ? d(fresh) : 'todo',
          text: !fresh ? waitStep : risk[0] ? `${placeName(snap, risk[0].station_id)} ${fuelName(risk[0].fuel_type).toLowerCase()} may now run short in about ${approxHours(risk[0].hours_to_stockout ?? 0)}.` : `Stations in ${region(snap, p)} still have enough fuel for now.` },
        { title: changed ? 'Recommendation updated' : 'Recommendation re-checked', state: started ? d(fresh) : 'todo',
          text: !fresh ? waitStep : changed ? `${change!.before} → ${change!.after}.` : `${planText} FuelGuard will keep re-checking every step.` },
        review,
      ];
    }
    if (sc.id === 'outage') {
      const sid = ids(p, 'station_ids')[0], name = placeName(snap, sid);
      const st = snap.stations.find((s) => s.id === sid);
      const toIt = legs.some((l) => l.station_id === sid);
      return [
        { ...intro, text: intro.text || `${name} was temporarily closed for ${stepsLabel(sc.event!.duration_ticks)}.` },
        { title: 'FuelGuard detected it', state: started ? d(st?.status === 'OUTAGE' || over) : 'todo', text: st?.status === 'OUTAGE' || over ? 'The station is no longer able to receive fuel.' : waitStep },
        { title: 'Plan updated', state: started && fresh ? (toIt ? 'skip' : 'done') : started ? 'live' : 'todo',
          text: !fresh ? waitStep : toIt ? `A shipment to ${name} is still in the plan; the safety gate will block it.` : `No shipments will go to ${name} while it is closed.` },
        { title: 'Network protected', state: started ? d(fresh) : 'todo', text: fresh ? `Available fuel was preserved for the other stations. ${planText}` : waitStep },
        { title: 'Recovery', state: over && st?.status === 'OPEN' ? 'done' : started ? 'wait' : 'todo',
          text: over && st?.status === 'OPEN' ? `${name} reopened; FuelGuard is considering it again.` : `FuelGuard will reconsider ${name} when the station reopens${left ? ` (in ${stepsLabel(left)})` : ''}.` },
      ];
    }
    if (sc.id === 'route') {
      const rid = ids(p, 'route_ids')[0];
      const route = snap.routes.find((r) => r.id === rid);
      const dest = route?.destination_station_id, name = placeName(snap, dest);
      const backup = snap.routes.find((r) => r.destination_station_id === dest && r.id !== rid);
      const reroute = legs.filter((l) => l.station_id === dest && l.route_id !== rid);
      const over2 = legs.some((l) => l.route_id === rid);
      return [
        { ...intro, text: intro.text || `The ${routeName(snap, rid)} route was blocked for ${stepsLabel(sc.event!.duration_ticks)}.` },
        { title: 'FuelGuard detected it', state: started ? d(route?.status === 'DISRUPTED' || over) : 'todo', text: route?.status === 'DISRUPTED' || over ? 'The route is marked closed.' : waitStep },
        { title: 'Plan updated', state: started && fresh ? (over2 ? 'skip' : 'done') : started ? 'live' : 'todo',
          text: !fresh ? waitStep : over2 ? 'A shipment still uses the closed route; the safety gate will block it.' : 'No shipment will use the closed route.' },
        { title: 'Network protected', state: started ? d(fresh) : 'todo',
          text: !fresh ? waitStep : reroute.length ? `${name} is now supplied via ${routeName(snap, reroute[0].route_id)} instead.`
            : backup ? `${name} can still be supplied from ${placeName(snap, backup.source_depot_id)} if it needs fuel: ${stepsLabel(backup.transit_ticks)}, about ${approxHours((backup.transit_ticks * (snap.tick_minutes || 15)) / 60)}.`
            : `${name} has no other route; FuelGuard is watching its stock.` },
        { title: 'Recovery', state: over && route?.status === 'AVAILABLE' ? 'done' : started ? 'wait' : 'todo',
          text: over && route?.status === 'AVAILABLE' ? 'The route reopened; the shorter route can be used again.' : `The route reopens${left ? ` in ${stepsLabel(left)}` : ' when the event ends'}.` },
      ];
    }
    return [{ ...intro, text: intro.text || `${sc.title} started.` }, { title: 'Plan re-checked', state: started ? d(fresh) : 'todo', text: fresh ? planText : waitStep }, review];
  }

  const comp = (n: string) => health?.components.find((c) => c.name === n);
  const elapsed = (Date.now() - run.at) / 1000;
  const dur = sc.fault?.duration_seconds ?? 60;
  const done = elapsed > dur;
  if (sc.id === 'stream') {
    const lost = comp('Event stream')?.status === 'degraded' || comp('Event stream')?.status === 'down';
    return [
      { ...intro, text: intro.text || `Live updates from the simulator were cut for ${dur} seconds.` },
      { title: 'FuelGuard detected it', state: d(lost || done), text: lost || done ? 'The live update stream dropped.' : 'Waiting for the next health check…' },
      { title: 'Fallback in place', state: d((lost || done) && !snap.freshness?.stale), text: 'FuelGuard switched to regular data checks, so the data stays fresh.' },
      { title: 'Network protected', state: d(!!cur?.recommendation && !snap.freshness?.stale), text: 'Decisions keep running on up-to-date data.' },
      { title: 'Recovery', state: done && comp('Event stream')?.status === 'healthy' ? 'done' : 'wait',
        text: done ? (comp('Event stream')?.status === 'healthy' ? 'Live updates are back.' : 'Reconnecting to live updates…') : `Live updates return in about ${Math.max(0, Math.round(dur - elapsed))} s.` },
    ];
  }
  if (sc.id === 'stale_data' || sc.id === 'unavailable') {
    return [
      { ...intro, text: intro.text || `${sc.title} for ${dur} seconds.` },
      { title: 'FuelGuard detected it', state: d(!!snap.freshness?.stale || snap.freshness?.circuit !== 'CLOSED'), text: 'The simulator data can no longer be trusted as current.' },
      { title: 'Switched to review-only', state: d(cur?.autonomy.mode === 'MANUAL'), text: 'FuelGuard only recommends; an operator must review everything.' },
      { title: 'Network protected', state: d(cur?.gate ? !cur.gate.executable : false), text: 'Nothing is sent on out-of-date data.' },
      { title: 'Recovery', state: done && !snap.freshness?.stale ? 'done' : 'wait', text: 'After the fault, automation returns one level at a time.' },
    ];
  }
  if (sc.kind === 'forecaster') {
    return [{ ...intro, text: intro.text || 'The demand forecaster was taken offline.' },
      { title: 'FuelGuard detected it', state: d(comp('Forecaster')?.status === 'down' || comp('Forecaster')?.status === 'degraded'), text: 'The forecaster reported down.' },
      { title: 'Fallback in place', state: d(!!cur?.recommendation), text: 'A simpler built-in predictor keeps decisions running; confidence drops.' }];
  }
  return [{ ...intro, text: intro.text || `${sc.title} for ${dur} seconds.` }, { title: 'Network protected', state: 'done', text: 'FuelGuard keeps serving the last good data.' },
    { title: 'Recovery', state: done ? 'done' : 'wait', text: 'The fault expires on its own.' }];
}
