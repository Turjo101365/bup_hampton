import { useCallback, useEffect, useRef, useState } from 'react';
import { api, ApiError, operatorKey, DEFAULT_OPERATOR_KEY } from '../api/client';
import { useLive, useNow } from '../api/live';
import { ops, type ChaosTimeline, type PacerStatus, type PolicyStatus } from '../api/ops';
import type { ExplainResponse, SimEvent } from '../api/types';
import { Chip, RichText, Skeleton } from '../components/ui';
import { faultTitle, planName, stepsLabel, stepsWithTime, techName } from '../lib/copy';
import { describeActive, eventGroups } from '../lib/derive';
import { simClock } from '../lib/format';
import { go } from '../lib/router';
import { FEATURED, MORE, ALL, Scenario, ICON, openEvent } from './scenarios/scenarioList';
import { response, openFault, faultLeft } from './scenarios/response';

// ---------------------------------------------------------------- is this scenario already running?

// ---------------------------------------------------------------- the response timeline

// ---------------------------------------------------------------- page

export function ScenarioLab() {
  const { source, snap, current, health, refresh, scenario: run, setScenario: setRun, recChange } = useLive();
  const now = useNow();
  const [key, setKey] = useState(operatorKey.get());
  const [unlocked, setUnlocked] = useState(!!operatorKey.get());
  const [keyChecking, setKeyChecking] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<ChaosTimeline | null>(null);
  const [pacer, setPacer] = useState<PacerStatus | null>(null);
  const [policy, setPolicy] = useState<PolicyStatus | null>(null);
  const [report, setReport] = useState<ExplainResponse | null>(null);
  const [reportBusy, setReportBusy] = useState(false);
  const live = source === 'live';
  // Synchronous lock: a double click lands before React re-renders the disabled button.
  const inflight = useRef(false);

  useEffect(() => {
    if (!live) return;
    api.authStatus().then((st) => {
      if (st.is_valid) {
        setUnlocked(true);
      } else if (st.dev_key) {
        operatorKey.set(st.dev_key);
        setKey(st.dev_key);
        setUnlocked(true);
      }
    }).catch(() => undefined);
  }, [live]);

  const reload = useCallback(() => {
    if (!live) return;
    ops.timeline().then(setTimeline).catch(() => setTimeline(null));
    ops.pacer().then(setPacer).catch(() => undefined);
    ops.policy().then(setPolicy).catch(() => undefined);
  }, [live]);
  useEffect(() => { reload(); const t = setInterval(reload, 3000); return () => clearInterval(t); }, [reload]);

  if (!snap) return <div className="card"><Skeleton lines={5} /></div>;
  const sc = run ? ALL.find((s) => s.id === run.id) : undefined;
  const lines = !run || !sc ? [] : run.error ? [{ title: 'Scenario not started', text: run.error, state: 'skip' as const }] : response(run, sc, snap, current, health, recChange);
  const complete = lines.length > 0 && lines.every((l) => l.state === 'done' || l.state === 'skip' || l.state === 'wait');

  /** Active = the simulator (or fault injector) already has it; pending = we just asked and it hasn't shown up yet. */
  const status = (s: Scenario): { active: boolean; text: string | null } => {
    if (s.event) {
      const e = openEvent(snap, s.event);
      if (e) return { active: true, text: e.status === 'SCHEDULED' ? 'Starting at the next simulation step' : `Active · ${stepsWithTime(Math.max(0, e.end_tick - snap.tick), snap)} remaining` };
    }
    if (s.fault) {
      const f = openFault(timeline, s.fault.type);
      if (f) { const l = faultLeft(f, now); return { active: true, text: `Active${l != null ? ` · about ${l} s remaining` : ''}` }; }
    }
    if (run?.id === s.id && !run.error && Date.now() - run.at < 6000) return { active: true, text: 'Starting…' };
    return { active: false, text: null };
  };

  const start = async (s: Scenario) => {
    if (!unlocked) { setMsg('Enter the operator key first (top right) to start scenarios.'); return; }
    if (inflight.current || status(s).active) return; // never inject the same scenario twice while it is running
    inflight.current = true;
    setBusy(s.id); setMsg(null); setReport(null);
    const startTick = snap.tick + 1;
    const base = { id: s.id, title: s.running(snap), kind: s.kind, at: Date.now(), steps: 0 };
    try {
      let eventId: number | undefined;
      if (s.kind === 'event') eventId = ((await ops.injectEvent(s.event!.type, s.event!.duration_ticks, s.event!.parameters, 1)) as { id?: number })?.id;
      else if (s.kind === 'fault') await ops.injectFault(s.fault!.type, s.fault!.duration_seconds, s.fault!.parameters);
      else await ops.forecaster(s.forecaster!, 60);
      setRun(() => ({ ...base, startTick: s.kind === 'event' ? startTick : snap.tick, eventId }));
      refresh(); reload();
    } catch (e) {
      const text = e instanceof ApiError ? (e.status === 401 ? `Operator key missing or wrong (default is: ${DEFAULT_OPERATOR_KEY}).` : `${e.code}: ${e.message}`) : 'Request failed';
      setRun(() => ({ ...base, startTick, error: `Couldn’t start the scenario: ${text}` }));
    } finally { setBusy(null); inflight.current = false; }
  };

  const act = async (fn: () => Promise<unknown>, done?: string) => {
    setMsg(null);
    try { await fn(); refresh(); reload(); if (done) setMsg(done); } catch (e) { setMsg(e instanceof ApiError ? (e.status === 401 ? `Operator key missing or wrong (default is: ${DEFAULT_OPERATOR_KEY}).` : `${e.code}: ${e.message}`) : 'Request failed'); }
  };
  const genReport = () => {
    if (!live) return;
    setReportBusy(true);
    ops.incidentReport(run ? Math.max(0, run.startTick - 2) : undefined).then(setReport).catch(() => setReport(null)).finally(() => setReportBusy(false));
  };

  // One row per running scenario, even if an older build injected the same one several times.
  const groups = eventGroups(snap, ['ACTIVE', 'SCHEDULED']);
  const faults = (timeline?.faults ?? []).filter((f) => f.active);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Scenario Lab</h1>
          <p>Create a simulated disruption and see how FuelGuard responds.</p>
        </div>
        {unlocked ? (
          <div className="row"><Chip tone="ok">Operator key active</Chip><button className="btn ghost sm" onClick={() => setUnlocked(false)}>Change</button></div>
        ) : (
          <form className="row" onSubmit={async (e) => {
            e.preventDefault();
            const k = key.trim();
            if (!k) return;
            setKeyChecking(true);
            setMsg(null);
            try {
              const ok = await api.verifyKey(k);
              if (ok) {
                operatorKey.set(k);
                setUnlocked(true);
              } else {
                setMsg(`Incorrect operator key. For local development, use: ${DEFAULT_OPERATOR_KEY}`);
              }
            } catch {
              operatorKey.set(k);
              setUnlocked(true);
            } finally {
              setKeyChecking(false);
            }
          }}>
            <input
              className="field"
              style={{ width: 220 }}
              type="password"
              autoComplete="off"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder={`Key (dev: ${DEFAULT_OPERATOR_KEY})`}
              aria-label="Operator key"
            />
            <button className="btn dark" disabled={!key || keyChecking}>{keyChecking ? 'Checking…' : 'Unlock'}</button>
            <button
              type="button"
              className="btn ghost sm"
              onClick={() => {
                operatorKey.resetToDev();
                setKey(DEFAULT_OPERATOR_KEY);
                setUnlocked(true);
                setMsg(null);
              }}
            >
              Use dev key
            </button>
          </form>
        )}
      </div>
      <p className="simnote"><span className="hatch" />Simulation only — no real fuel is moved.</p>
      {!live && <p className="note warn" style={{ marginBottom: 14 }}>The Scenario Lab needs the live backend{source === 'mock' ? ' (showing example data now)' : ' (backend unreachable)'}.</p>}
      {msg && <p className="note" style={{ marginBottom: 14 }}>{msg}</p>}

      {run && sc && (
        <section className="result fade-in">
          <div className="row between" style={{ alignItems: 'flex-start' }}>
            <div className="stack" style={{ gap: 4 }}>
              <span className="kicker" style={{ color: run.error ? 'var(--crit)' : 'var(--lime)' }}>{run.error ? 'Scenario failed to start' : complete ? 'FuelGuard has responded' : 'Scenario running'}</span>
              <h2>{run.title}</h2>
              {!run.error && <span className="xsmall" style={{ color: 'var(--on-dark-2)' }}>{snap.tick >= run.startTick ? 'Started' : 'Starts'} at {simClock({ ...snap, tick: run.startTick })} · now {simClock(snap)}{run.steps ? ` · advanced ${stepsLabel(run.steps)} automatically` : ''}</span>}
            </div>
            <button className="btn ghost-dark sm" onClick={() => { setRun(() => null); setReport(null); }}>Dismiss</button>
          </div>
          <ol className="timeline">
            {lines.map((l, i) => (
              <li key={i} className={l.state}>
                <span className="dotc">{l.state === 'done' ? '✓' : l.state === 'live' ? <span className="spin" /> : l.state === 'skip' ? '–' : l.state === 'wait' ? '●' : i + 1}</span>
                <div><b>{i + 1}. {l.title}</b><p>{l.text}</p></div>
              </li>
            ))}
          </ol>
          <div className="row">
            {!run.error && <button className="btn primary" onClick={() => go('/decisions')}>View updated decision →</button>}
            {run.error && (
              <button
                className="btn primary"
                onClick={() => {
                  operatorKey.resetToDev();
                  setKey(DEFAULT_OPERATOR_KEY);
                  setUnlocked(true);
                  setRun(() => null);
                  if (sc) start(sc);
                }}
              >
                Reset to dev key &amp; retry
              </button>
            )}
            <button className="btn ghost-dark" onClick={genReport} disabled={!live || reportBusy}>{reportBusy ? 'Writing…' : 'Write incident report'}</button>
          </div>
          {report && (
            <div className="report fade-in"><RichText text={report.text} />
              <p className="xsmall" style={{ color: 'var(--on-dark-2)', marginTop: 8 }}>{report.source === 'llm' ? `Written by the copilot (${report.llm_model}) and checked against the facts` : 'Written from events and decision records'}.</p></div>
          )}
        </section>
      )}

      <div className="scenarios" style={{ marginBottom: 14 }}>
        {FEATURED.map((s) => {
          const st = status(s);
          return (
            <div key={s.id} className={`scenario ${st.active ? 'on' : ''}`}>
              <span className="ic">{ICON[s.icon!]}</span>
              <h3>{s.title}</h3>
              <p className="small muted" style={{ flex: 1 }}>{s.blurb(snap)}</p>
              <p className="xsmall" style={{ color: st.active ? 'var(--ok)' : 'var(--ink-3)', fontWeight: st.active ? 600 : 400 }}>
                {st.text ?? (s.event ? `Lasts ${stepsWithTime(s.event.duration_ticks, snap)}` : `Lasts ${s.fault?.duration_seconds ?? 60} seconds`)}</p>
              <button className={`btn ${st.active ? '' : 'primary'} sm`} disabled={!live || !!busy || st.active} onClick={() => start(s)}>
                {busy === s.id ? 'Starting…' : st.active ? 'Scenario active' : 'Start scenario'}</button>
            </div>
          );
        })}
      </div>

      <div className="mc">
        <section className="card s6">
          <span className="q">Happening now</span>
          {groups.length || faults.length ? (
            <div className="list" style={{ marginTop: 6 }}>
              {groups.map((g) => {
                const e = g[0];
                return (
                  <div key={e.id} className="row between" style={{ flexWrap: 'nowrap' }}>
                    <div className="stack" style={{ gap: 2 }}>
                      <b className="small">{describeActive(snap, e)}</b>
                      {g.length > 1 && <span className="xsmall faint">{g.length} overlapping injections, shown once</span>}
                    </div>
                    <Chip tone={e.status === 'ACTIVE' ? 'warn' : 'idle'}>{e.status === 'ACTIVE' ? `Active · ${stepsLabel(Math.max(0, e.end_tick - snap.tick))} remaining` : 'Starts next step'}</Chip>
                  </div>);
              })}
              {faults.map((f) => { const l = faultLeft(f, now); return (
                <div key={f.id} className="row between"><b className="small">{faultTitle(f.type)}</b><Chip tone="warn">Active{l != null ? ` · ${l} s remaining` : ''}</Chip></div>); })}
            </div>
          ) : <p className="small muted" style={{ marginTop: 8 }}>No scenarios running. Start one above to see FuelGuard respond.</p>}
        </section>
        <section className="card s6">
          <span className="q">How to read the response</span>
          <ol className="small muted" style={{ margin: '8px 0 0', paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 4 }}>
            <li>The simulator applies the disruption at the next simulation step.</li>
            <li>FuelGuard notices it from live data, not from the button you pressed.</li>
            <li>It re-forecasts risk and re-plans every step, then checks the impact first.</li>
            <li>Any shipment still waits for a human in the Decision Center.</li>
          </ol>
        </section>
      </div>

      <details className="more card" style={{ marginTop: 14 }}>
        <summary>More scenarios and simulation controls</summary>
        <div className="stack" style={{ gap: 16, marginTop: 14 }}>
          <div className="stack" style={{ gap: 8 }}>
            <span className="kicker">Simulation · {simClock(snap)} · {snap.sim_status === 'RUNNING' ? 'running' : pacer?.running ? 'stepping 1 per second' : 'paused'} <span className="faint">(technical: step {snap.tick})</span></span>
            <div className="row">
              <button className="btn sm" disabled={!live || !unlocked} onClick={() => act(() => ops.sim('step'))}>Advance 1 step</button>
              <button className="btn sm" disabled={!live || !unlocked} onClick={() => act(() => ops.setPacer(!pacer?.running, 1000))}>{pacer?.running ? 'Stop auto-advance' : 'Auto-advance 1 step/s'}</button>
              <button className="btn sm" disabled={!live || !unlocked} onClick={() => act(() => ops.sim(snap.sim_status === 'RUNNING' ? 'pause' : 'run'))}>{snap.sim_status === 'RUNNING' ? 'Pause' : 'Run fast'}</button>
              <button className="btn sm ghost" disabled={!live || !unlocked || !faults.length} onClick={() => act(ops.clearFaults, 'All data faults cleared.')}>Clear data faults</button>
              <button className="btn sm danger" disabled={!live || !unlocked} onClick={() => { if (confirm('Reset the simulated world to its starting state?')) act(() => ops.sim('reset'), 'Simulation reset.').then(() => setRun(() => null)); }}>Reset simulation</button>
            </div>
          </div>
          {policy && (
            <div className="stack" style={{ gap: 8 }}>
              <span className="kicker">Planning method</span>
              <div className="row">{['greedy-v1', 'lp-v2'].map((p) => (
                <button key={p} className={`btn sm ${policy.active === p ? 'dark' : ''}`} disabled={!live || !unlocked} onClick={() => act(() => ops.setPolicy(p), `Now using the ${planName(p).toLowerCase()}.`)}>
                  {planName(p)} <span className="faint">· {techName(p)}</span></button>))}
                <button className="btn sm ghost" disabled={!live || !unlocked || policy.active === policy.accepted} onClick={() => act(ops.rollbackPolicy, `Back to the ${planName(policy.accepted).toLowerCase()}.`)}>Undo switch</button></div>
            </div>
          )}
          <div className="stack" style={{ gap: 8 }}>
            <span className="kicker">More scenarios</span>
            <div className="row">{MORE.map((s) => { const st = status(s); return (
              <button key={s.id} className={`btn sm ${st.active ? 'dark' : ''}`} disabled={!live || !!busy || st.active} onClick={() => start(s)} title={st.text ?? undefined}>{s.title}{st.active ? ' · active' : ''}</button>); })}</div>
          </div>
          {(timeline?.events.length || timeline?.faults.length) ? (
            <div className="stack" style={{ gap: 6 }}>
              <span className="kicker">Everything injected so far</span>
              <div className="feed">{[...(timeline?.events ?? []).map((e) => ({ k: `e${e.id}`, t: `step ${e.start_tick}`, s: e.status === 'ACTIVE' ? 'crit' : e.status === 'SCHEDULED' ? 'warn' : 'ok', x: `${describeActive(snap, e as SimEvent)} · ${e.status.toLowerCase()}` })),
                ...(timeline?.faults ?? []).map((f) => ({ k: `f${f.id}`, t: 'fault', s: f.active ? 'crit' : 'ok', x: `${faultTitle(f.type)} · ${f.active ? 'active' : 'expired'}` }))].slice(0, 10)
                .map((r) => <div key={r.k}><span className="tk">{r.t}</span><span className={`d ${r.s}`} /><span>{r.x}</span></div>)}</div>
            </div>
          ) : null}
          <p className="xsmall muted">Technical: events go to the simulator’s <code>/admin/events</code>, data faults to <code>/admin/faults</code>, both through the backend with the operator key. Forecaster scenarios need the forecaster service deployed.</p>
        </div>
      </details>
    </>
  );
}
