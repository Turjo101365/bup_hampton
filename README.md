<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/banner-dark.svg">
  <img alt="FuelGuard: Resilient decision support for fuel operations." src="docs/brand/banner-light.svg" width="100%">
</picture>

**A resilient decision-support system for fuel supply operations, built for the BUP CSE Fest 2026 hackathon finals (top 20 of 600).** FuelGuard watches the organizer’s fuel-supply simulator, forecasts demand, recommends shipments with LP / greedy / RL policies and keeps a human in the loop — and stays up through simulator faults, database outages and load spikes.

![BUP CSE Fest 2026: Top 20 / 600](https://img.shields.io/badge/BUP%20CSE%20Fest%202026-Top%2020%20%2F%20600-F59E0B) ![Python: FastAPI](https://img.shields.io/badge/Python-FastAPI-1F1214?logo=fastapi) ![React: TypeScript](https://img.shields.io/badge/React-TypeScript-1F1214?logo=react) ![Prometheus: Grafana](https://img.shields.io/badge/Prometheus-Grafana-1F1214?logo=prometheus)

|  |  |
| --- | --- |
| **Live app** | <https://fuelguard-mission-control.onrender.com> (free hosting: the first visit can take a few minutes) |
| **Upstream** | [fairuz-anadi/bup_hampton](https://github.com/fairuz-anadi/bup_hampton) |
| **Repository** | https://github.com/Turjo101365/bup_hampton |

> **Simulated environment.** FuelGuard runs only against the organizer-provided BUP Fuel Supply Simulator. It never touches real fuel infrastructure.

<p align="center">
  <img src="docs/screens/overview.webp" width="1200" alt="FuelGuard Mission Control: network status, what needs attention and the fuel network map">
</p>

**Contents:** [In 30 seconds](#in-30-seconds) · [How it works](#how-it-works) · [What's inside](#whats-inside) · [Screenshots](#screenshots) · [Tech stack](#tech-stack) · [Quick start](#quick-start) · [Project structure](#project-structure) · [Limitations](#limitations) · [Team](#team) · [Full documentation](docs/DOCUMENTATION.md)

## In 30 seconds

- **The problem.** Operators must move diesel, petrol and octane under shifting demand and disruptions — and the tooling must survive when its data source fails.
- **What we built.** Detect → forecast (LightGBM) → risk → LP / greedy → digital twin, with human approve / modify / reject.
- **How we use AI.** An RL agent only proposes candidates behind deterministic guardrails; a LangGraph copilot and RAG knowledge base explain decisions.
- **Where it stands.** Finalist, top 20 of 600. 0 operator-facing errors in 7,913 requests with 25 % simulator faults; approve → submitted p95 cut from 1.55 s to 483 ms.

## How it works

```mermaid
flowchart LR
  S["Official simulator"] -->|"REST + SSE"| C["Resilient client<br/>retries · circuit breaker"]
  C --> ST["State store<br/>last-good snapshot"]
  ST --> E["Decision engine<br/>forecast · LP · twin"]
  E --> H["Human review<br/>approve · modify · reject"]
  H --> W["Allocation writer<br/>idempotent · pre-checks"]
  W --> S
```

## What's inside

| For | What they get |
| --- | --- |
| Operators | Mission control, a decision queue with approve / modify / reject, plain-language explanations and a fuel network map |
| Planners | Intelligence (LightGBM demand forecasts and risk), a scenario lab and a digital twin that projects each shipment before it is sent |
| Engineers | System health, Prometheus metrics and Grafana dashboards, k6 load tests, a chaos lab and recorded crisis rehearsals |

## Screenshots

Every page, one picture each. Captured from the live site.

<table>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/mission.webp" alt="Mission control"><br><sub><b>Mission control</b></sub></td><td width="50%" valign="top"><img src="docs/screens/pages/decisions.webp" alt="Decisions"><br><sub><b>Decisions</b></sub></td></tr>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/intelligence.webp" alt="Intelligence"><br><sub><b>Intelligence</b></sub></td><td width="50%" valign="top"><img src="docs/screens/pages/lab.webp" alt="Scenario lab"><br><sub><b>Scenario lab</b></sub></td></tr>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/architecture.webp" alt="Architecture"><br><sub><b>Architecture</b></sub></td><td width="50%" valign="top"><img src="docs/screens/pages/health.webp" alt="System health"><br><sub><b>System health</b></sub></td></tr>
<tr><td width="50%" valign="top"><img src="docs/screens/pages/history.webp" alt="History"><br><sub><b>History</b></sub></td></tr>
</table>

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite (served by nginx in Docker) |
| Backend | Python, FastAPI, Pydantic, httpx, asyncpg; circuit breaker, retries and idempotent writes to the simulator |
| AI / optimisation | LightGBM forecaster, LP and greedy policies (SciPy), PPO agent (PyTorch, Gymnasium) behind guardrails, LangGraph copilot |
| Data & ops | PostgreSQL (buffered when down), Prometheus + Grafana, k6 load tests, Docker Compose |
| Hosting | Render (`render.yaml`); Caddy / Cloudflare Tunnel notes in `deploy/` |

## Quick start

```bash
cp .env.example .env        # then set OPERATOR_KEY
docker compose up -d --build
```

| Service | URL |
| --- | --- |
| Operator UI | http://localhost:3000 |
| Backend API docs | http://localhost:8080/docs |
| Grafana | http://localhost:3001 |
| Simulator | http://localhost:8000/docs |

The simulator starts paused; step it with `POST /api/chaos/sim/step` or run it with `POST /api/pacer {"enabled": true}`.

## Project structure

```text
backend/app/
├── sim/          simulator client, circuit breaker, allocation writer
├── state/        last-known-good snapshot, in-transit ledger, poller + SSE
├── decisions/    decision lifecycle, confidence gate, guardrails, twin check
├── explain/      copilot explanations (templates + LangGraph)
├── rl/           PPO agent and fuel environment
└── api/          /api routes and operator-key auth
forecaster/       LightGBM demand forecaster service
frontend/         React + TypeScript operator UI
monitoring/       Prometheus rules, Grafana dashboards
loadtest/         k6 workloads and results
gauntlet/         policy gauntlet scenarios and scoreboard
docs/             architecture, assumptions, demo script, load-test report
```

## Limitations

- Works only against the hackathon simulator.
- The Policy Gauntlet shows crisis scenarios where the LP policy loses to a naive rule; these are reported, not hidden.

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| Fairuz Anadi | Team member | [@fairuz-anadi](https://github.com/fairuz-anadi) |
| Tanmoy Chowdhury Turjo | Team member | [@Turjo101365](https://github.com/Turjo101365) |

## Licence

No licence file has been added yet; all rights reserved by the authors until one is.

## Acknowledgements

Built against the organizer-provided BUP Fuel Supply Simulator for the BUP CSE Fest 2026 Software & AI Hackathon. Upstream repository: [fairuz-anadi/bup_hampton](https://github.com/fairuz-anadi/bup_hampton).

---

<p align="center"><sub>Part of <a href="https://github.com/Turjo101365">Tanmoy Chowdhury Turjo</a>’s portfolio · <a href="https://turjo-portfolio.onrender.com">turjo-portfolio.onrender.com</a></sub></p>
