"""Documents about the rules: allocation, reserves, safety, transport and approval."""
from __future__ import annotations


def rules_policies(now_iso: str) -> dict[str, str]:
    docs: dict[str, str] = {}

    docs["rules_policies/fuel_allocation_rules.md"] = f"""---
document_id: DOC-RULE-001
filename: fuel_allocation_rules.md
category: rules_policies
document_type: operational_rules
year: 2026
section: allocation_rules
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/sim/allocations.py
  - backend/app/decisions/gate.py
  - docs/hour-one.md
---

# Fuel Allocation Rules & Physical Validation Logic

## 1. Verified Simulator Constraints vs FuelGuard Policies
It is critical to distinguish official simulator engine constraints from FuelGuard system guardrails:

| Rule Description | Enforced By | Error Code | Consequence if Ignored |
|---|---|---|---|
| In-Transit Headroom Limit | FuelGuard Writer & Gate | `PRECHECK_TANK_HEADROOM` | Simulator clips at capacity; excess fuel permanently lost |
| Route Disruption Prohibition | FuelGuard Writer & Gate | `PRECHECK_ROUTE_DISRUPTED` | Allocation fails; deducted depot fuel is NOT refunded |
| Depot Minimum Reserve | FuelGuard Gate & Writer | `PRECHECK_DEPOT_RESERVE` | Depletion of emergency strategic reserves |
| Station Outage Prohibition | FuelGuard Writer & Gate | `PRECHECK_STATION_OUTAGE` | Shipments arrive at closed station |
| Single-Tick Dispatch Limit | Simulator & FuelGuard | `PRECHECK_DISPATCH_CAPACITY` | Simulator rejects with HTTP 409 |
| Route Max Shipment Cap | FuelGuard Writer Split | Automated Split | Simulator rejects shipments exceeding route maximum |

## 2. In-Transit Ledger Accounting Rule
The allocation writer calculates true available capacity prior to dispatch:
$$\\text{{Available Headroom}} = \\text{{Station Capacity}} - (\\text{{Current Inventory}} + \\text{{In-Transit Inflow}})$$
Any allocation exceeding available headroom is rejected or truncated to prevent catastrophic fuel loss.

## 3. Shipment Splitting Rule
When an allocation leg exceeds `route.max_shipment`:
- Gazipur to Mirpur: Cap 7,000 L.
- Gazipur to Tongi: Cap 6,500 L.
- Patiya to Karnaphuli: Cap 7,000 L.
- Patiya to Cox's Bazar: Cap 6,000 L.
- Cross-division backup routes: Cap 5,000 L.
The allocation writer automatically splits larger requests into multiple independent shipments using deterministic sub-keys (`fg-{{decision_id}}-{{leg_index}}-part1`).

## 4. Idempotency Rule
Every dispatch must carry a deterministic `idempotency_key` formatted as `fg-{{decision_id}}-{{leg_index}}`. Replaying an accepted request returns HTTP 201 without creating duplicate shipments.
"""

    docs["rules_policies/depot_reserve_policies.md"] = f"""---
document_id: DOC-RULE-002
filename: depot_reserve_policies.md
category: rules_policies
document_type: reserve_policy
year: 2026
section: depot_reserves
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/decisions/gate.py
  - backend/app/contracts.py
---

# Depot Strategic Reserve Policies & Dispatch Limits

## 1. Mandatory 10% Minimum Reserve Policy
To protect against refinery delivery delays and supply chain shocks, depots must never be drawn below 10% of their nameplate fuel capacity (`rails.depot_reserve_fraction = 0.10`).

### Depot Reserve Thresholds:
1. **Gazipur Depot (`depot-gazipur`):**
   - Diesel Capacity: 90,000 L $\\rightarrow$ **Minimum Reserve: 9,000 L**
   - Petrol Capacity: 70,000 L $\\rightarrow$ **Minimum Reserve: 7,000 L**
   - Octane Capacity: 45,000 L $\\rightarrow$ **Minimum Reserve: 4,500 L**
2. **Patiya Depot (`depot-patiya`):**
   - Diesel Capacity: 85,000 L $\\rightarrow$ **Minimum Reserve: 8,500 L**
   - Petrol Capacity: 65,000 L $\\rightarrow$ **Minimum Reserve: 6,500 L**
   - Octane Capacity: 40,000 L $\\rightarrow$ **Minimum Reserve: 4,000 L**

## 2. Dispatch Capacity Limits
Each depot has a hard throughput ceiling per 15-minute simulation tick:
- Gazipur Depot: Maximum 12,000 L per tick.
- Patiya Depot: Maximum 11,000 L per tick.

*Verification Rule:* Only allocations created in the current simulation tick count against this threshold. Allocations departing or in transit from prior ticks do not restrict new dispatches.

## 3. Semantics of `CONSTRAINED` Status
When a depot status changes to `CONSTRAINED`, the simulator indicates an upstream logistics bottleneck. **Verified finding:** The simulator does not decrease physical throughput during `CONSTRAINED` status. FuelGuard treats this status as a warning signal to prioritize essential routes.
"""

    docs["rules_policies/safety_constraints.md"] = f"""---
document_id: DOC-RULE-003
filename: safety_constraints.md
category: rules_policies
document_type: safety_specification
year: 2026
section: safety_guardrails
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/decisions/gate.py
  - backend/app/sim/breaker.py
  - backend/app/sim/allocations.py
---

# Safety Constraints, Circuit Breakers & Rollback Protocols

## 1. Hard Guardrails (Zero-Tolerance)
Enforced in all operating modes (Manual, Supervised, Autonomous):
1. **Disrupted Corridor Lock:** No fuel allocation may be submitted over a route with status `DISRUPTED` or scheduled for disruption within 1 tick.
2. **Station Outage Lock:** No fuel allocation may be targeted to a retail station with status `OUTAGE`.
3. **Reserve Violation Lock:** No allocation that draws depot inventory below the 10% reserve threshold is permitted.
4. **Stale Data Execution Lock:** If operational snapshot data is older than threshold or circuit breaker is open, all automated dispatches are locked. Recommendations are restricted to "recommend-only" mode.

## 2. Simulator Circuit Breaker Specification
To prevent cascade failures and simulator connection pool exhaustion:
- **Failure Threshold:** 5 consecutive failures.
- **Monitoring Window:** 10.0 seconds.
- **Cooling Cooldown:** 15.0 seconds before attempting HALF_OPEN trial.
- **Timeout Protection:** Client read timeout fixed at 30 seconds to mirror simulator database pool timeout; client requests are never cancelled prematurely.

## 3. Policy Rollback Mechanism
FuelGuard supports immediate rollback of active allocation policies via `POST /api/policy/rollback`. If a newly deployed candidate policy (e.g. RL or LP-v2) generates suboptimal decisions or triggers guardrail blocks, the system reverts to the last accepted baseline (`greedy-v1`).
"""

    docs["rules_policies/transportation_rules.md"] = f"""---
document_id: DOC-RULE-004
filename: transportation_rules.md
category: rules_policies
document_type: transportation_policy
year: 2026
section: transport_logistics
version: 1.0.0
last_updated: {now_iso}
source_files:
  - fixtures/simulator_tick0.json
  - docs/hour-one.md
---

# Transportation Rules, Corridors & Transit Latency

## 1. Road Transit Matrix
Simulation time advances in 15-minute ticks. Travel durations depend on corridor distance:

| Route ID | Origin Depot | Destination Station | Transit Ticks | Physical Duration | Max Shipment |
|---|---|---|---|---|---|
| `route-gazipur-mirpur` | Gazipur | Mirpur | 2 ticks | 30 minutes | 7,000 L |
| `route-gazipur-tongi` | Gazipur | Tongi | 2 ticks | 30 minutes | 6,500 L |
| `route-patiya-karnaphuli` | Patiya | Karnaphuli | 2 ticks | 30 minutes | 7,000 L |
| `route-patiya-coxsbazar` | Patiya | Cox's Bazar | 3 ticks | 45 minutes | 6,000 L |
| `route-gazipur-karnaphuli` | Gazipur | Karnaphuli | 4 ticks | 60 minutes | 5,000 L |
| `route-patiya-mirpur` | Patiya | Mirpur | 4 ticks | 60 minutes | 5,000 L |

## 2. Cross-Division Emergency Rerouting Policy
Routes `route-gazipur-karnaphuli` and `route-patiya-mirpur` are high-latency emergency corridors (4 ticks).
- They should not be used under normal conditions due to higher transport transit costs.
- They become active when primary direct routes suffer disruption or when local depots face inventory depletion.

## 3. Allocation Cancellation Window
Once posted, an allocation has status `PENDING`. It remains pending until the next `/admin/step` call advances the simulation, transitioning it to `IN_TRANSIT`.
- Cancellation and depot refund is **only possible while status is PENDING**.
- Once in transit, an allocation cannot be recalled or refunded.
"""

    docs["rules_policies/decision_approval_policies.md"] = f"""---
document_id: DOC-RULE-005
filename: decision_approval_policies.md
category: rules_policies
document_type: approval_policy
year: 2026
section: decision_governance
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/decisions/gate.py
  - backend/app/decisions/engine.py
---

# Decision Approval Governance, Confidence Scoring & Autonomy Modes

## 1. Autonomy State Machine
FuelGuard implements three operational autonomy tiers:
1. **MANUAL:** Operator explicitly reviews and approves every single dispatch plan.
2. **SUPERVISED:** Routine plans auto-execute if confidence is high; consequential or anomalous plans require operator sign-off.
3. **AUTONOMOUS:** Fully automated execution via `autopilot` for all gate-cleared decisions inside guardrails.

### Mode Transition Rules:
- **Instant Downgrade:** If confidence drops below 0.80, mode immediately steps down to SUPERVISED. If confidence drops below 0.60 or data is stale, mode immediately drops to MANUAL.
- **Gradual Promotion:** Climbing from MANUAL to SUPERVISED, or SUPERVISED to AUTONOMOUS, requires **3 consecutive healthy ticks** (`HEALTHY_TICKS_TO_CLIMB = 3`).
- **Operator Re-arm Required:** After any downgrade from AUTONOMOUS, the system will never re-enter AUTONOMOUS automatically; an operator must explicitly call `POST /api/autonomy/rearm`.

## 2. Six-Factor Confidence Scoring Formulation
Confidence score (0.0 to 1.0) is a weighted sum of observable operational health indicators:
- **Forecast Fit (Weight 0.25):** Evaluates anomaly signals; penalizes demand spikes or model mismatch.
- **Twin Accuracy (Weight 0.20):** Evaluates Decision Twin projection accuracy over the last 20 verified decisions ($1 - \\text{{mean relative error}}$).
- **Data Freshness (Weight 0.20):** 1.0 for fresh data; 0.0 for stale data or open circuit breaker; 0.5 for HALF_OPEN.
- **Demand Normality (Weight 0.15):** Measures departure from baseline historical consumption bands.
- **Component Health (Weight 0.10):** Ratio of healthy backend, forecaster, and database probes.
- **No Active Crisis (Weight 0.10):** 1.0 during calm operations; reduced proportionally by active crisis events.

## 3. Mandatory Human Review Triggers
A recommendation is gated for mandatory human approval (`requires_human = True`) if:
- Current mode is `MANUAL`.
- Confidence score is below `0.80`.
- The recommendation is in `containment` mode (active crisis).
- Any single allocation leg exceeds **5,000 L** (`max_auto_leg_litres`).
- Total decision volume in SUPERVISED mode exceeds **6,000 L** (`routine_total_litres`).
- Number of legs in a single tick exceeds 8 (`max_legs_per_tick`).
- Any allocation leg was blocked by a guardrail.
"""

    return docs
