import type { NetworkSnapshot } from '../../api/types';
import { focus } from '../../lib/derive';

export const invOf = (snap: NetworkSnapshot, f: NonNullable<ReturnType<typeof focus>>) => {
  const r = f.risk;
  return r?.current_inventory && r.current_inventory > 0 ? r.current_inventory : snap.stations.find((s) => s.id === f.station_id)?.inventory[f.fuel] ?? 0;
};
