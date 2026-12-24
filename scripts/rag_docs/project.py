"""Documents about the project itself: overview, architecture, simulator, database, API and RL."""
from __future__ import annotations


def project_documents(now_iso: str) -> dict[str, str]:
    docs: dict[str, str] = {}

    docs["project_documents/project_overview.md"] = f"""---
document_id: DOC-PROJ-001
filename: project_overview.md
category: project_documents
document_type: system_overview
year: 2026
section: executive_summary
version: 1.0.0
last_updated: {now_iso}
source_files:
  - README.md
  - docs/architecture.md
  - docs/assumptions.md
  - backend/app/main.py
---

# FuelGuard: Resilient Decision-Support System for Fuel Supply Operations

## 1. Project Mission & Objectives
FuelGuard is an automated, resilient decision-support and control system engineered specifically around the official BUP Fuel Supply Simulator (`asifmahmoud414/bup-fuel-supply-simulator:1.0.0`) for the BUP CSE Fest 2026 hackathon.

The overarching mission of FuelGuard is to maintain continuous petroleum fuel distribution across Bangladesh regional networks under both normal operational cadence and severe crisis disruptions (demand spikes, route bridge severances, depot constraints, refinery shipment shortfalls, and station outages).

### Core Goals:
1. **Prevent Retail Fuel Stockouts:** Maximize the network-wide service level across all fuel types (Diesel, Petrol, Octane).
2. **Deterministic Constraint Enforcement:** Ensure every recommended dispatch respects physical depot dispatch capacities, route maximum shipment sizes, tank headroom limits, and depot minimum reserves.
3. **Decision Twin Projections:** Quantify the projected unmet demand avoided (liters) of proposed allocation plans against the "No-Action" counterfactual before execution.
4. **Autonomous Operation with Safety Gating:** Operate in Autonomous or Supervised modes with a multi-factor confidence scoring mechanism that immediately steps down to Manual review when risk is elevated or data becomes stale.
5. **Human-in-the-Loop Operator Experience:** Provide transparent, auditable approval workflows and conversational AI Copilot explanations backed by verifiable facts and retrieved policies.

## 2. Simulated Environment Scope
> [!IMPORTANT]
> FuelGuard operates strictly in a **simulated environment**. It connects directly to the BUP Fuel Supply Simulator REST and SSE interfaces. No physical petroleum infrastructure, pipeline scada, or financial banking rails are contacted.

## 3. High-Level System Workflow
1. **Observe:** The state store continuously polls the simulator clock (`GET /v1/instance`), network topology, inventory levels, in-transit shipments, and event streams.
2. **Detect & Forecast:** The intelligence layer detects demand anomalies and route outages while the forecaster predicts future consumption across a 24-tick horizon.
3. **Optimize & Learn:** Solvers (Linear Programming LP-v2 and Greedy-v1) and Reinforcement Learning agents formulate candidate allocation plans.
4. **Simulate (Decision Twin):** A three-future simulation assesses No-Op, Baseline, and Candidate policies to estimate unmet demand prevention.
5. **Confidence Gate:** Live telemetry, forecast fit, Twin accuracy, data freshness, and component health produce a confidence score (0.0 to 1.0) governing the autonomy mode.
6. **Execute or Review:** Safe routine plans in Autonomous mode auto-execute via `autopilot`; large, anomalous, or containment decisions await operator review (`POST /api/decisions/{{id}}/approve`).
7. **Submit & Audit:** The Allocation Writer decomposes legs, performs idempotent pre-checks, and writes dispatches to `POST /v1/allocations`.
"""

    docs["project_documents/system_architecture.md"] = f"""---
document_id: DOC-PROJ-002
filename: system_architecture.md
category: project_documents
document_type: architecture_specification
year: 2026
section: system_architecture
version: 1.0.0
last_updated: {now_iso}
source_files:
  - docs/architecture.md
  - docs/backend-integration.md
  - backend/app/main.py
  - backend/app/config.py
---

# FuelGuard System Architecture & Lane Decomposition

## 1. Architectural Topology
FuelGuard is organized into three collaborative engineering lanes operating against a centralized state and persistence backbone:

1. **Backend & Platform Lane (`backend/app/`):** FastAPI application running on port 8080, handling simulator integration, state synchronization, circuit breakers, allocation writes, PostgreSQL persistence, and Prometheus observability.
2. **Intelligence & Forecaster Lane (`backend/app/intel/`, `forecaster/`, `backend/app/rl/`):** Demand forecasting (`fc-v1`), anomaly detection, risk assessment, LP optimization, Greedy dispatch, Decision Twin simulation, and RL policy inference.
3. **Frontend, Copilot & Operator Lane (`frontend/`, `backend/app/explain/`, `backend/app/chat/`):** React/TypeScript Mission Control dashboard (nginx port 3000), LangGraph/template explanation copilot, and conversational AI assistant.

## 2. Component Directory Breakdown
- `backend/app/sim/`: Simulator HTTP client (`client.py`), circuit breaker (`breaker.py`), and idempotent allocation writer (`allocations.py`).
- `backend/app/state/`: Live state cache (`store.py`) producing `NetworkSnapshot` and event-driven synchronization (`sync.py`).
- `backend/app/intel/`: Detection engine (`detection.py`), time-to-stockout risk engine (`risk.py`), LP optimizer (`lp.py`), greedy solver (`greedy.py`), Decision Twin (`twin.py`), and multi-agent coordinator (`multiagent.py`).
- `backend/app/decisions/`: Per-tick decision cycle engine (`engine.py`), confidence & autonomy gate (`gate.py`), and decision audit lifecycle service (`service.py`).
- `backend/app/rag/`: Retrieval-Augmented Generation ingestion, vector embedding, and hybrid retrieval pipeline.
- `backend/app/rl/`: Reinforcement learning gymnasium environment, state/action representations, reward function, and policy inference.
- `backend/app/explain/`: Explainer service and LangGraph copilot with strict faithfulness verification.
- `backend/app/db/`: Asynchronous PostgreSQL repository (`repo.py`) with memory buffering and JSONL journal failover.
- `backend/app/obs/`: Structured logging (`logging.py`) and Prometheus metrics registry (`metrics.py`).

## 3. Resilience and Failover Architecture
- **Simulator Client Breaker:** Tripped after 5 consecutive failures within 10 seconds. Enters HALF_OPEN cooldown after 15 seconds.
- **Database Disconnection Buffer:** If PostgreSQL is unreachable, writes are retained in an in-memory queue (up to 2,000 records) and appended to a persistent JSONL journal file (`/tmp/fuelguard-buffer.jsonl`). Background task flushes upon reconnection.
- **Forecaster Fallback:** If the external HTTP forecaster (:8090) times out or fails, `IntelligenceService` seamlessly switches to an internal baseline profile predictor.
- **Decision Engine Fallback:** If optimization or RL solvers fail, the engine falls back to greedy heuristic rationing or no-op, preserving system stability.
"""

    docs["project_documents/simulator_documentation.md"] = f"""---
document_id: DOC-PROJ-003
filename: simulator_documentation.md
category: project_documents
document_type: simulator_specification
year: 2026
section: simulation_environment
version: 1.0.0
last_updated: {now_iso}
source_files:
  - docs/hour-one.md
  - fixtures/simulator_tick0.json
  - backend/app/sim/client.py
---

# BUP Fuel Supply Simulator Specification & Verified Quirks

## 1. Environment & Entity Topology
The official simulator runs as `asifmahmoud414/bup-fuel-supply-simulator:1.0.0` exposing REST endpoints on port 8000 and Server-Sent Events (SSE) on `/v1/events/stream`.

### Entities:
- **Regions:**
  - `region-dhaka`: Demand factor 1.00.
  - `region-chattogram`: Demand factor 1.08.
- **Depots:**
  - `depot-gazipur` (Dhaka): Dispatch capacity 12,000 L/tick. Capacity: Diesel 90k L, Petrol 70k L, Octane 45k L. Starting inventory: Diesel 60k L, Petrol 45k L, Octane 26k L.
  - `depot-patiya` (Chattogram): Dispatch capacity 11,000 L/tick. Capacity: Diesel 85k L, Petrol 65k L, Octane 40k L. Starting inventory: Diesel 55k L, Petrol 42k L, Octane 24k L.
- **Retail Stations:**
  - `station-mirpur`: Urban High profile (high Petrol/Octane); capacity 15k/14k/9k L.
  - `station-tongi`: Industrial profile (heavy Diesel demand); capacity 18k/9k/6k L.
  - `station-karnaphuli`: Highway profile (freight Diesel/Petrol); capacity 14k/15k/9k L.
  - `station-coxsbazar`: Regional profile; capacity 12k/12k/7k L.
- **Routes:**
  - Direct routes (2 ticks transit): `route-gazipur-mirpur` (max 7,000 L), `route-gazipur-tongi` (max 6,500 L), `route-patiya-karnaphuli` (max 7,000 L).
  - Regional route (3 ticks transit): `route-patiya-coxsbazar` (max 6,000 L).
  - Cross-division backup routes (4 ticks transit): `route-gazipur-karnaphuli` (max 5,000 L), `route-patiya-mirpur` (max 5,000 L).

## 2. Verified Simulator Mechanics (from `docs/hour-one.md`)
1. **In-Transit Overflow Loss:** The simulator's `POST /v1/allocations` check validates against current tank stock only and **ignores fuel in transit**. If arriving fuel exceeds physical tank capacity, the tank clips at max capacity and all excess fuel is permanently destroyed. *FuelGuard Mitigation: The allocation writer strictly checks available headroom minus in-transit totals.*
2. **Non-Refundable Disruption Losses:** When an allocation departs on a disrupted route, status turns `FAILED` (`ROUTE_UNAVAILABLE`). The deducted depot stock is **never refunded**. *FuelGuard Mitigation: Never plan or dispatch over a route that is disrupted or scheduled to be disrupted within 1 tick.*
3. **CONSTRAINED Depot Status is Informational:** A status of `CONSTRAINED` on a depot does not alter physical dispatch capacity in the simulator code. It acts as an operational signal.
4. **Idempotency Response:** Resubmitting an allocation with the same `idempotency_key` returns HTTP 201 with the original allocation record.
5. **Connection Pool Leak Hazard:** If client connections drop prematurely, the simulator leaks connections from its 5+10 connection pool, causing all endpoints including `/v1/health` to freeze permanently. *FuelGuard Mitigation: 30s read timeouts, 2s connect timeouts, and concurrency strictly capped at 4 requests.*
"""

    docs["project_documents/database_schema.md"] = f"""---
document_id: DOC-PROJ-004
filename: database_schema.md
category: project_documents
document_type: schema_specification
year: 2026
section: database_models
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/db/repo.py
  - backend/app/chat/repo.py
---

# PostgreSQL Relational Schema & Persistence Architecture

## 1. Storage Overview
FuelGuard utilizes PostgreSQL 16 (`fuelguard` database) managed via `asyncpg`. Reads are served from high-performance in-memory ring buffers so the frontend never experiences database read latency.

Writes persist asynchronously. If the database connection drops, writes are held in memory and written to a write-ahead JSONL log buffer (`/tmp/fuelguard-buffer.jsonl`), replaying automatically when the database reconnects.

## 2. Core Tables and DDL

### Table: `decisions`
Stores end-to-end decision records across all evaluation stages.
```sql
CREATE TABLE IF NOT EXISTS decisions (
    decision_id TEXT PRIMARY KEY,
    sim_tick    INTEGER NOT NULL,
    stage       TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    record      JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS decisions_tick_idx ON decisions (sim_tick DESC);
CREATE INDEX IF NOT EXISTS decisions_stage_idx ON decisions (stage);
```

### Table: `policy_runs`
Records policy gauntlet execution runs and benchmarking results.
```sql
CREATE TABLE IF NOT EXISTS policy_runs (
    id          BIGSERIAL PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    policy      TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    run         JSONB NOT NULL
);
```

### Table: `chat_messages`
Stores operator conversations with the AI Chatbot Assistant.
```sql
CREATE TABLE IF NOT EXISTS chat_messages (
    id              BIGSERIAL PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    message_id      TEXT NOT NULL UNIQUE,
    role            TEXT NOT NULL,
    content         TEXT NOT NULL,
    source          TEXT,
    suggested_prompts JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS chat_messages_conv_idx ON chat_messages (conversation_id, created_at ASC);
```

### Table: `rag_documents` and `rag_chunks`
Stores knowledge base documents, semantic chunks, and vector embeddings.
```sql
CREATE TABLE IF NOT EXISTS rag_documents (
    document_id   TEXT PRIMARY KEY,
    filename      TEXT NOT NULL,
    category      TEXT NOT NULL,
    document_type TEXT NOT NULL,
    version       TEXT NOT NULL,
    year          INTEGER,
    section       TEXT,
    checksum      TEXT NOT NULL,
    metadata      JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rag_chunks (
    chunk_id      TEXT PRIMARY KEY,
    document_id   TEXT NOT NULL REFERENCES rag_documents(document_id) ON DELETE CASCADE,
    chunk_index   INTEGER NOT NULL,
    content       TEXT NOT NULL,
    page          INTEGER,
    section       TEXT,
    embedding     FLOAT8[],
    metadata      JSONB NOT NULL DEFAULT '{{}}'::jsonb
);
CREATE INDEX IF NOT EXISTS rag_chunks_doc_idx ON rag_chunks (document_id);
```
"""

    docs["project_documents/api_documentation.md"] = f"""---
document_id: DOC-PROJ-005
filename: api_documentation.md
category: project_documents
document_type: api_reference
year: 2026
section: api_specifications
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/main.py
  - backend/app/api/routes.py
  - backend/app/api/control_routes.py
  - backend/app/decisions/routes.py
  - backend/app/chat/routes.py
---

# FuelGuard REST API Reference

All backend API routes are prefixed with `/api` unless otherwise noted.

## 1. Operational State & Telemetry
- `GET /api/state`: Returns the full cached `NetworkSnapshot` (depots, stations, routes, arrivals, active events, in-transit ledger, freshness status). Never blocks on simulator.
- `GET /api/demand-history`: Fetches past demand observation records (supports `limit` and `station_id` query parameters).
- `GET /api/health`: Comprehensive health report covering database, simulator connection, event stream, and decision engine status.
- `GET /metrics`: Prometheus metric scrape endpoint.

## 2. Decisions & Autonomy Lifecycle
- `GET /api/recommendations/current`: Computes and retrieves current tick recommendation, confidence factors, and gate result.
- `POST /api/decisions`: Create a new decision record (requires `X-Operator-Key`).
- `GET /api/decisions`: Retrieve past decision audit records (filter by `limit` or `stage`).
- `GET /api/decisions/{{id}}`: Fetch single decision record with full stage history.
- `POST /api/decisions/{{id}}/approve`: Approve candidate allocation plan (optional override `legs`).
- `POST /api/decisions/{{id}}/reject`: Reject candidate allocation with mandatory `reason`.
- `GET /api/autonomy`: View current autonomy mode (MANUAL, SUPERVISED, AUTONOMOUS) and confidence factors.
- `POST /api/autonomy/rearm`: Re-arm autonomous execution mode after confidence recovery.
- `POST /api/autonomy/mode`: Manually step down autonomy mode (e.g. to MANUAL).
- `GET /api/scoreboard`: Counterfactual scoreboard of unmet demand avoided.

## 3. RAG & Knowledge Retrieval
- `POST /api/rag/ingest`: Re-scan `rag_data/` and update document vector embeddings.
- `POST /api/rag/search`: Semantic similarity search across knowledge base (`query`, `category`, `top_k`).
- `POST /api/rag/ask`: Question answering grounded strictly on retrieved source citations.

## 4. Reinforcement Learning
- `POST /api/rl/recommend`: Formulates current state observation vector and generates a validated allocation recommendation using the trained RL policy.

## 5. Conversational Copilot & Chat
- `POST /api/explain`: Generate structured explanation of a decision using LangGraph or deterministic template.
- `POST /api/copilot/investigate`: Deep-dive station risk analysis.
- `POST /api/copilot/summary`: 2-4 sentence executive network summary.
- `POST /api/chat`: Multi-turn conversational chatbot message endpoint.
- `GET /api/chat/history/{{conversation_id}}`: Retrieve conversation history.
"""

    docs["project_documents/rl_system_documentation.md"] = f"""---
document_id: DOC-PROJ-006
filename: rl_system_documentation.md
category: project_documents
document_type: rl_architecture
year: 2026
section: machine_learning
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/rl/
  - backend/app/contracts.py
---

# Reinforcement Learning System Architecture & Design

## 1. System Role & Safety Boundary
The RL system is an operational decision agent trained to learn dispatch strategies directly from simulator dynamics. It operates as an advisory policy generator:
- **No Direct Bypass:** Candidate actions generated by RL must pass deterministic guardrails (`backend/app/decisions/gate.py`).
- **Confidence Gating:** If model certainty is degraded or action fails validation, the system falls back to LP-v2 or Greedy-v1.
- **Human Approval:** RL recommendations enter the same review lifecycle (`PENDING_REVIEW` stage).

## 2. Fuel Supply Gymnasium Environment (`FuelEnv`)
Wraps the BUP Fuel Supply Simulator in a standard gymnasium interface:
- **Reset:** Resets simulator to tick 0 under designated scenario seed.
- **Step:** Translates action into simulator allocation, executes `/admin/step`, reads updated state, and computes reward.

## 3. State Space Representation
Normalized numerical observation vector including:
- Depot inventories (normalized by depot tank capacities across 3 fuels).
- Depot dispatch headroom remaining this tick (`dispatched_this_tick`).
- Station inventories (normalized by station tank capacities across 3 fuels).
- Station forecasted demand for upcoming ticks (from forecaster series).
- Route availability status mask (1.0 for AVAILABLE, 0.0 for DISRUPTED).
- In-transit fuel volumes heading to each station.
- Active crisis flags and simulation tick progress.

## 4. Action Space Representation
Parameterized action space specifying dispatch decisions:
- Source Depot index (0: Gazipur, 1: Patiya).
- Destination Station index (0: Mirpur, 1: Tongi, 2: Karnaphuli, 3: Cox's Bazar).
- Fuel Type index (0: Diesel, 1: Petrol, 2: Octane).
- Dispatch Quantity (normalized [0, 1] scaled to route max shipment).
- Route selection (primary direct vs secondary backup route).

## 5. Multi-Objective Reward Function
Balances short-term demand satisfaction with long-term network resilience:
- **Positive Rewards:** Served demand volume (+1.0 per 1,000 L served), maintaining station inventory within healthy band (+0.5).
- **Penalties:**
  - Unmet demand / stockout: -3.0 per 1,000 L unmet.
  - Depot reserve breach: -10.0 penalty if depot inventory falls below 10% reserve.
  - Invalid action (disrupted route, closed station): -5.0 penalty.
  - Transportation cost & delay: -0.1 per transit tick and unit volume.
"""

    return docs
