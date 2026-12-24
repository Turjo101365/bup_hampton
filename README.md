<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/banner-dark.svg?v=2">
    <img alt="FuelGuard: Resilient decision support for fuel operations." src="docs/brand/banner-light.svg?v=2" width="100%">
  </picture>
</p>

<h1 align="center">FuelGuard</h1>

<p align="center">Resilient decision support for fuel supply operations: forecast, plan, keep a human in the loop, and stay up when the data source fails</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-TypeScript-20232A?logo=react&logoColor=61DAFB" alt="React and TypeScript">
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/LightGBM-forecaster-9ACD32" alt="LightGBM forecaster">
  <img src="https://img.shields.io/badge/LangGraph-copilot-1C3C3C?logo=langchain&logoColor=white" alt="LangGraph copilot">
  <img src="https://img.shields.io/badge/Prometheus-Grafana-E6522C?logo=prometheus&logoColor=white" alt="Prometheus and Grafana">
  <img src="https://img.shields.io/badge/tests-83%20passing-2ea44f" alt="83 tests passing">
  <img src="https://img.shields.io/badge/app-live%20on%20Render-46E3B7?logo=render&logoColor=black" alt="Live on Render">
</p>

<p align="center">Built for the <b>BUP CSE Fest 2026</b> Software &amp; AI Hackathon finals, where it placed in the top 20 of 600.</p>

| | |
|---|---|
| **Live app** | <https://fuelguard-mission-control.onrender.com> (free hosting: the first visit can take a few minutes) |
| **Upstream** | [fairuz-anadi/bup_hampton](https://github.com/fairuz-anadi/bup_hampton) |
| **Repository** | <https://github.com/Turjo101365/bup_hampton> |

> **Simulated environment.** FuelGuard runs only against the organizer-provided BUP Fuel Supply Simulator. It never touches real fuel infrastructure.

<p align="center">
  <img src="docs/screens/overview.webp" width="1200" alt="FuelGuard Mission Control: network status, what needs attention and the fuel network map">
</p>

## Contents

- [Overview](#overview)
- [Screenshots](#screenshots)
- [Architecture](#architecture)
- [One decision, end to end](#one-decision-end-to-end)
- [Confidence gate and autonomy](#confidence-gate-and-autonomy)
- [Reinforcement learning](#reinforcement-learning)
- [Results](#results)
- [Quick start](#quick-start)
- [Deploy](#deploy)
- [Configuration](#configuration)
- [Reliability](#reliability)
- [Limitations](#limitations)
- [Security and privacy](#security-and-privacy)
- [Credits](#credits)
- [Team](#team)

## Overview

Operators must move diesel, petrol and octane between depots and stations under shifting demand, route disruptions and outages, and the tooling must keep working when its own data source fails. FuelGuard watches the simulator, forecasts demand, estimates stockout risk, proposes shipments, projects what each plan would do, and lets an operator approve, modify or reject it.

Two rules hold everywhere: **guardrails run in every mode**, and **models propose, rules and humans decide**. The RL agent and the LLM copilot can never dispatch fuel on their own.

### Key features

- **Mission control:** network status, what needs attention, a fuel network map and the current recommendation.
- **Decisions:** a queue of recommended shipments with approve / modify litres / reject, and the reason for every gate.
- **Intelligence:** LightGBM demand forecasts, time to stockout and stockout probability per station, LP and greedy plans.
- **Decision Twin:** three projected futures (do nothing, greedy, LP) for every recommendation, checked later against what actually happened.
- **Scenario lab:** inject crisis events and simulator faults, step or run the simulator, and replay outcomes.
- **Copilot:** explains decisions, investigates a station, summarizes the network and writes incident reports, from structured facts only.
- **System health:** Prometheus metrics, Grafana dashboards and component health, with k6 load tests and a policy gauntlet.

### Endpoints

All routes are under `/api`; write routes need the `X-Operator-Key` header.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Health of every component |
| `GET /api/state`, `GET /api/state/in-transit`, `GET /api/demand-history` | Cached network snapshot (never blocks), fuel in transit, demand history |
| `POST /api/allocations`, `POST /api/allocations/{id}/cancel` | Submit or cancel shipments to the simulator (idempotent) |
| `GET /api/recommendations/current` | Recommendation for this tick with its gate and autonomy mode |
| `GET /api/decisions`, `POST /api/decisions`, `POST /api/decisions/{id}/approve`, `/reject` | Decision history and human review |
| `GET /api/autonomy`, `POST /api/autonomy/rearm`, `POST /api/autonomy/mode` | Autonomy mode, confidence factors, re-arm or step down |
| `GET /api/policy`, `PUT /api/policy`, `POST /api/policy/rollback` | Active allocation policy and rollback |
| `POST /api/explain`, `/api/copilot/investigate`, `/api/copilot/summary`, `GET /api/copilot/incident-report` | Copilot explanations and reports |
| `POST /api/rag/search`, `/api/rag/ask`, `/api/rag/ingest`, `GET /api/rag/stats` | Knowledge base search and grounded answers |
| `POST /api/rl/recommend`, `GET /api/rl/stats` | Guarded RL candidate and model status |
| `GET /api/scoreboard`, `GET /api/policy-runs` | Counterfactual scoreboard and policy gauntlet results |
| `POST /api/chaos/events`, `/api/chaos/faults`, `/api/chaos/sim/{action}`, `/api/pacer` | Scenario lab: crises, faults, pause / run / step / reset, demo pacing |
| `GET /metrics` | Prometheus metrics |

## Screenshots

Every page, one picture each. Captured from the live site.

<table>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/mission.webp" alt="Mission control"><br><sub><b>Mission control</b></sub></td><td width="50%" valign="top"><img src="docs/screens/pages/decisions.webp" alt="Decisions"><br><sub><b>Decisions</b></sub></td></tr>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/intelligence.webp" alt="Intelligence"><br><sub><b>Intelligence</b></sub></td><td width="50%" valign="top"><img src="docs/screens/pages/lab.webp" alt="Scenario lab"><br><sub><b>Scenario lab</b></sub></td></tr>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/architecture.webp" alt="Architecture"><br><sub><b>Architecture</b></sub></td><td width="50%" valign="top"><img src="docs/screens/pages/health.webp" alt="System health"><br><sub><b>System health</b></sub></td></tr>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/history.webp" alt="History"><br><sub><b>History</b></sub></td><td></td></tr>
</table>

## Architecture

```mermaid
flowchart LR
    S["Official simulator<br/>(never modified)"] -- "REST + SSE" --> C["Simulator client<br/>timeouts · retries · circuit breaker"]
    C --> ST["State store<br/>last-good snapshot · in-transit ledger"]
    ST --> I["Intelligence<br/>forecast · risk · LP · greedy · Twin"]
    F["LightGBM forecaster"] --> I
    I --> E["Decision engine<br/>policy · confidence · gate"]
    RL["PPO agent"] -. "candidates only" .-> E
    E --> H["Operator<br/>approve · modify · reject"]
    H --> W["Allocation writer<br/>pre-checks · idempotency keys"]
    W --> S
    E --> DB[("PostgreSQL<br/>decisions, policy runs")]
    X["Copilot (LangGraph) + RAG"] --> UI["Operator UI"]
    ST --> UI
    M["Prometheus + Grafana"] --- C
```

| File | Responsibility |
|---|---|
| `backend/app/contracts.py` | Shared Pydantic contracts: the source of truth for every part |
| `backend/app/sim/` | Simulator client, circuit breaker, allocation writer |
| `backend/app/state/` | Last-known-good snapshot, in-transit ledger, REST poller and SSE listener |
| `backend/app/intel/` | Detection, risk, LP and greedy plans, Decision Twin |
| `backend/app/decisions/` | Decision lifecycle, engine, confidence gate, autonomy, autopilot, Twin verification |
| `backend/app/explain/` | Copilot: template explanations, LangGraph layer, faithfulness check |
| `backend/app/rag/`, `rag_data/` | Knowledge base and source documents |
| `backend/app/rl/`, `rl/` | PPO agent, fuel environment, training and evaluation |
| `backend/app/db/` | PostgreSQL repository with outage buffering |
| `backend/app/api/`, `backend/app/ops/` | Routes, operator key, scenario lab proxy, pacer, policy switch |
| `backend/app/obs/`, `monitoring/` | Prometheus metrics, JSON logs, alert rules, Grafana dashboards |
| `forecaster/` | LightGBM forecaster service with a model registry |
| `frontend/src/` | React + TypeScript operator UI (mock-first) |
| `gauntlet/`, `loadtest/` | Policy gauntlet scenarios and k6 workloads |
| `backend/tests/` | pytest suite (no Docker needed) |

## One decision, end to end

```mermaid
sequenceDiagram
    participant S as Simulator
    participant B as Backend
    participant I as Intelligence
    participant O as Operator
    S->>B: new tick (SSE), snapshot via REST
    B->>I: forecast, risk, LP and greedy plans
    I-->>B: three Twin futures with their shipments
    B->>B: active policy picks one; score confidence; gate
    B-->>O: recommendation with gate reason
    O->>B: approve (or modify litres, or reject)
    B->>S: POST /v1/allocations, key fg-{decision}-{leg}
    S-->>B: accepted
    B->>B: after the horizon, compare Twin vs actual unmet demand
```

1. **Observe:** the state store refreshes the snapshot every tick; REST is the truth, SSE only triggers a refresh.
2. **Recommend:** the engine runs once per tick, whether or not anyone has the UI open.
3. **Choose:** the active policy (`greedy-v1` by default, with rollback) selects one Twin future.
4. **Gate and record:** confidence and guardrails decide whether a human must approve; the decision is stored in PostgreSQL.
5. **Submit:** legs are split to the maximum shipment size, tank headroom and disruptions are re-checked, and each leg gets a deterministic idempotency key.
6. **Verify:** when the horizon ends, actual unmet demand is compared with the Twin's prediction, and that error feeds back into confidence.

## Confidence gate and autonomy

| Part | Definition |
|---|---|
| Confidence | Six live factors: forecast fit 0.25, Twin accuracy 0.20, data freshness 0.20, demand normality 0.15, component health 0.10, no active crisis 0.10 |
| Modes | Autonomous (≥ 0.80, fresh, healthy, no crisis), Supervised, Manual (< 0.60 or stale data) |
| Changes | Drops are immediate; climbing takes 3 healthy ticks per level; Autonomous needs an operator to re-arm it |
| Guardrails (every mode) | No disrupted route, no station in outage, no depot below a 10 % reserve |
| Human required | Manual mode, confidence < 0.80, a containment plan, a leg above 5,000 L, a total above 6,000 L in Supervised, or a blocked leg |
| Stale data | The recommendation becomes recommend-only |

## Reinforcement learning

The PPO agent (PyTorch, Gymnasium environment) is a candidate generator only. Every proposed action is checked before it reaches the decision engine:

| # | Check |
|---|---|
| 1 | Source depot keeps at least a 10 % reserve after dispatch |
| 2 | The route is available (no active disruption) |
| 3 | Quantity is within the depot's remaining per-tick capacity |
| 4 | Quantity fits the station's tank headroom minus fuel already in transit |
| 5 | Quantity is greater than zero |

If an action breaks a guardrail, its confidence is below 0.80, or the model is unavailable, FuelGuard falls back to the LP (`lp-v2`) or greedy (`greedy-v1`) policy.

## Results

| Check | Command | Result |
|---|---|---|
| Backend tests (24 Dec 2026) | `cd backend && pytest -q` | 88 passed; `ruff check app tests` clean |
| Reads under simulator faults | k6 `degraded-read`, 25 % simulator errors, 50 users | 0 errors in 7,913 requests (256 injected 503s absorbed by retries) |
| Dashboard reads | k6 `dashboard-read`, 200 / 600 users | p95 37 ms / 177 ms, 0 errors |
| Approve → submitted | k6 `e2e-submit`, before → after fix | p95 1.55 s → 483 ms |
| Policy gauntlet | `gauntlet/runner.py` on the official simulator | LP passes normal, spike, route-disruption and outage scenarios; fails several combined crises (reported, not hidden) |

Load tests ran on one laptop with the full Docker Compose stack; raw results are in `loadtest/results/` and the write-up in [docs/load-test.md](docs/load-test.md). Gauntlet results: [gauntlet/results/latest.md](gauntlet/results/latest.md).

## Quick start

```bash
cp .env.example .env        # then set OPERATOR_KEY
docker compose up -d --build
```

| Service | URL |
|---|---|
| Operator UI | http://localhost:3000 |
| Backend API docs | http://localhost:8080/docs |
| Grafana | http://localhost:3001 |
| Prometheus | http://localhost:9090 |
| Simulator | http://localhost:8000/docs |

The simulator starts paused: step it with `POST /api/chaos/sim/step`, run it at demo pace with `POST /api/pacer {"enabled": true}`, or at full speed with `POST /api/chaos/sim/run`. Backend tests: `cd backend && pip install -r requirements-dev.txt -r requirements-intel.txt && pytest -q`.

## Deploy

| Part | Service | Notes |
|---|---|---|
| App | Render web service `fuelguard` (Docker, Singapore, free plan) | `render.yaml`, root `Dockerfile`; backend serves the built UI |
| Demo / judging | Docker Compose on the demo laptop | `docker compose up -d --build` |
| Public link (alternative) | VM with Caddy HTTPS, or Cloudflare Tunnel | [deploy/README.md](deploy/README.md); only ports 80 / 443 public, simulator private |
| CI | GitHub Actions | `ci.yml` and a scheduled policy gauntlet (`gauntlet.yml`) |

## Configuration

Settings come from `.env`; see `.env.example`.

| Var | Default | Meaning |
|---|---|---|
| `OPERATOR_KEY` | required | Sent as `X-Operator-Key` for allocations, approvals and scenario lab actions |
| `POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD` | local defaults | Database and Grafana admin passwords |
| `SIMULATION_SPEED`, `TICK_MINUTES`, `SIMULATOR_START_MODE` | `8`, `15`, `paused` | Simulator speed, minutes per tick, start mode |
| `POLL_INTERVAL_SECONDS` | `1` | REST refresh interval (SSE triggers refreshes in between) |
| `SIM_TIMEOUT_SECONDS`, `SIM_RETRIES`, `BREAKER_*` | `3`, `2`, 5 failures / 10 s / 15 s cool-down | Simulator client resilience |
| `FORECASTER_URL`, `FORECASTER_MODEL` | `http://localhost:8090`, `fc-v1` | Forecaster service |
| `RECOMMENDER` | `auto` | `auto`, `fixture` (UI work only) or `off` |
| `AUTOPILOT` | `true` | Allow Autonomous mode to execute cleared decisions (after a re-arm) |
| `OPENAI_API_KEY`, `COPILOT_MODEL` | none, `gpt-4o-mini` | Copilot LLM; empty means template explanations only |
| `LANGSMITH_*` | — | Optional tracing |
| `HUGGINGFACE_API_KEY`, `HF_MODEL`, `MULTIAGENT_ENABLED` | none, Llama 3.1 8B, `true` | Optional critic for the multi-agent decision view |

## Reliability

| Layer | What it does |
|---|---|
| Simulator client | Timeouts, retries and a circuit breaker; a failing simulator gives a stale-marked snapshot, not an error |
| State | Last-known-good snapshot with its age; reads never block on the simulator |
| Writes | Pre-checks prevent fuel loss; deterministic idempotency keys make retries safe |
| Database | Decision records buffer in memory and JSONL while PostgreSQL is down |
| Fallbacks | Forecaster down → profile predictor; RL unavailable → LP or greedy; LLM fails → template explanation |
| Copilot | An LLM answer with a number not in the facts is discarded and the template is shown |
| Tests | 88 pytest tests: API, operator key, breaker, client, decisions, engine, RAG, RL, state and writer |

## Limitations

- Works only against the hackathon simulator.
- The policy gauntlet shows crisis scenarios where the LP policy loses to a naive rule; these are reported, not hidden.
- Load numbers come from one laptop and a single backend process; read throughput is limited to one CPU core.
- The free Render instance sleeps when idle, so the first visit can take a few minutes.

## Security and privacy

- Every write (allocations, approvals, policy changes, scenario lab) requires the operator key.
- The simulator stays on a private network in the public deployment; only ports 80 and 443 are open.
- The copilot only sees structured facts from the backend, never secrets.
- Keys live in environment variables; set real passwords for PostgreSQL and Grafana anywhere public.

## Credits

- Built against the organizer-provided BUP Fuel Supply Simulator for the BUP CSE Fest 2026 Software & AI Hackathon.
- Open-source packages: FastAPI, Pydantic, httpx, asyncpg, NumPy, SciPy, LightGBM, PyTorch, Gymnasium, Stable-Baselines3, LangChain, LangGraph, React, Vite, Prometheus, Grafana, k6.
- Design notes: [docs/architecture.md](docs/architecture.md), [docs/assumptions.md](docs/assumptions.md), [docs/data.md](docs/data.md), [demo script](docs/demo-script.md). Original full write-up: [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md).
- License: none yet; see the upstream repository.

## Team

| Name | Role | GitHub |
|---|---|---|
| Fairuz Anadi | Simulator client, state store, API, decision service, observability | [@fairuz-anadi](https://github.com/fairuz-anadi) |
| Tanmoy Chowdhury Turjo | Forecaster, intelligence (risk, LP, greedy, Twin), RL agent, RAG | [@Turjo101365](https://github.com/Turjo101365) |
| Samprity Haque | Decision engine, confidence gate, copilot, operator UI | — |

---

<p align="center"><sub>Part of <a href="https://github.com/Turjo101365">Tanmoy Chowdhury Turjo</a>’s portfolio · <a href="https://turjo-portfolio.onrender.com">turjo-portfolio.onrender.com</a></sub></p>
