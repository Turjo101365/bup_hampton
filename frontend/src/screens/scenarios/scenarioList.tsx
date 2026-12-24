import { placeName, routeName } from '../../lib/format';
import { faultTitle } from '../../lib/copy';
import type { NetworkSnapshot, SimEvent } from '../../api/types';
import { type EventPreset, type FaultPreset, EVENT_PRESETS, FAULT_PRESETS } from '../../lib/playbooks';
import { type ReactNode } from 'react';

const svg = (d: ReactNode) => <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{d}</svg>;

export const ICON: Record<string, ReactNode> = {
  spike: svg(<><path d="M3 17l6-6 4 4 8-8" /><path d="M15 7h6v6" /></>),
  outage: svg(<><path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16" /><path d="M3 21h12M7 8h4" /><path d="M14 10h2a2 2 0 0 1 2 2v4a1.5 1.5 0 0 0 3 0V9l-3-3" /></>),
  route: svg(<><circle cx="6" cy="19" r="2" /><circle cx="18" cy="5" r="2" /><path d="M8 19h5a4 4 0 0 0 0-8H11a4 4 0 0 1 0-8h5" /><path d="M9 9l6 6M15 9l-6 6" /></>),
  stream: svg(<><path d="M2 8.8a15 15 0 0 1 20 0M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0" /><path d="M3 3l18 18" /></>),
};

type Kind = 'event' | 'fault' | 'forecaster';

export interface Scenario {
  id: string; kind: Kind; title: string; icon?: string; event?: EventPreset; fault?: FaultPreset; forecaster?: 'disable' | 'exit';
  blurb: (s: NetworkSnapshot) => string; running: (s: NetworkSnapshot) => string;
}

const ev = (id: string) => EVENT_PRESETS.find((p) => p.id === id)!;

const ft = (id: string) => FAULT_PRESETS.find((p) => p.id === id)!;

export const ids = (p: Record<string, unknown>, k: string) => (p[k] as string[] | undefined) ?? [];

export const region = (s: NetworkSnapshot, p: Record<string, unknown>) => ids(p, 'region_ids').map((r) => s.regions.find((x) => x.id === r)?.name ?? r).join(', ');

export const FEATURED: Scenario[] = [
  { id: 'spike', kind: 'event', title: 'Demand surge', icon: 'spike', event: ev('spike'),
    blurb: (s) => `Increase demand in ${region(s, ev('spike').parameters)} to ${ev('spike').parameters.multiplier}× normal.`,
    running: (s) => `Demand surge in ${region(s, ev('spike').parameters)}` },
  { id: 'outage', kind: 'event', title: 'Station unavailable', icon: 'outage', event: ev('outage'),
    blurb: (s) => `Temporarily close ${placeName(s, ids(ev('outage').parameters, 'station_ids')[0])} station.`,
    running: (s) => `${placeName(s, ids(ev('outage').parameters, 'station_ids')[0])} station unavailable` },
  { id: 'route', kind: 'event', title: 'Route closed', icon: 'route', event: ev('route'),
    blurb: (s) => `Temporarily block the ${routeName(s, ids(ev('route').parameters, 'route_ids')[0])} route.`,
    running: (s) => `${routeName(s, ids(ev('route').parameters, 'route_ids')[0])} route closed` },
  { id: 'stream', kind: 'fault', title: 'Data connection lost', icon: 'stream', fault: ft('stream_disconnect'),
    blurb: () => 'Simulate loss of live simulator updates.', running: () => 'Live simulator updates lost' },
];

export const MORE: Scenario[] = [
  ...['depot', 'delay', 'short'].map((id) => ({ id, kind: 'event' as const, title: ev(id).name.replace('Depot constraint', 'Depot constrained').replace('Shipment delay', 'Shipment delayed'),
    event: ev(id), blurb: () => '', running: (s: NetworkSnapshot) => `${ev(id).name}: ${[...ids(ev(id).parameters, 'depot_ids')].map((d) => placeName(s, d)).join(', ')}` })),
  ...['stale_data', 'unavailable', 'error_rate', 'latency'].map((id) => ({ id, kind: 'fault' as const, title: faultTitle(id), fault: ft(id), blurb: () => '', running: () => faultTitle(id) })),
  { id: 'fc-disable', kind: 'forecaster', title: 'Forecaster offline (60 s)', forecaster: 'disable', blurb: () => '', running: () => 'Forecaster offline' },
  { id: 'fc-kill', kind: 'forecaster', title: 'Forecaster crash', forecaster: 'exit', blurb: () => '', running: () => 'Forecaster crashed' },
];

export const ALL = [...FEATURED, ...MORE];

/** The simulator's open event matching this preset (same type, overlapping targets), if any. */
export function openEvent(snap: NetworkSnapshot, p: EventPreset): SimEvent | undefined {
  const keys = ['station_ids', 'route_ids', 'region_ids', 'depot_ids'];
  return snap.events
    .filter((e) => e.status !== 'RESOLVED' && e.type === p.type && keys.every((k) => {
      const want = ids(p.parameters, k);
      return !want.length || want.some((w) => ids(e.parameters, k).includes(w));
    }))
    .sort((a, b) => b.end_tick - a.end_tick)[0];
}
