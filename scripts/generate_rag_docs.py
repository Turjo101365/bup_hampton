"""FuelGuard RAG Knowledge Base Generator (scripts/generate_rag_docs.py)

Automatically derives, organizes, and generates project-specific documents for the
FuelGuard RAG system based on verified repository source code, simulator contracts,
operational business logic, database schema, and historical simulation data.

Usage:
    python scripts/generate_rag_docs.py [--force] [--data-dir rag_data]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
from pathlib import Path
from typing import Any

from rag_docs.history import historical_reports
from rag_docs.project import project_documents
from rag_docs.rules import rules_policies

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_json(rel_path: str) -> Any:
    target = REPO_ROOT / rel_path
    if target.exists():
        with open(target, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def get_demand_summary() -> dict[str, Any]:
    history = load_json("fixtures/demand_history.json") or []
    stations: dict[str, dict[str, list[float]]] = {}
    for row in history:
        s_id = row.get("station_id")
        f_type = row.get("fuel_type")
        demand = float(row.get("demand_liters", 0.0))
        if s_id not in stations:
            stations[s_id] = {}
        if f_type not in stations[s_id]:
            stations[s_id][f_type] = []
        stations[s_id][f_type].append(demand)

    summary: dict[str, Any] = {"total_observations": len(history), "stations": {}}
    for s_id, fuels in stations.items():
        summary["stations"][s_id] = {}
        for f_type, vals in fuels.items():
            if vals:
                summary["stations"][s_id][f_type] = {
                    "count": len(vals),
                    "mean_liters": round(sum(vals) / len(vals), 2),
                    "max_liters": round(max(vals), 2),
                    "min_liters": round(min(vals), 2),
                }
    return summary


def get_simulator_entities() -> dict[str, Any]:
    data = load_json("fixtures/simulator_tick0.json") or {}
    return {
        "instance": data.get("instance", {}),
        "regions": data.get("regions", []),
        "depots": data.get("depots", []),
        "stations": data.get("stations", []),
        "routes": data.get("routes", []),
        "supply_arrivals": data.get("supply_arrivals", []),
    }


def generate_documents(data_dir: Path, force: bool = False) -> list[str]:
    demand_stats = get_demand_summary()
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    docs: dict[str, str] = {}

    docs.update(project_documents(now_iso))
    docs.update(rules_policies(now_iso))
    docs.update(historical_reports(now_iso, demand_stats))
    # =========================================================================
    # 4. EXTERNAL DATA & CONTEXT (CLEARLY LABELED)
    # =========================================================================

    docs["external_data/data_sources.md"] = f"""---
document_id: DOC-EXT-001
filename: data_sources.md
category: external_data
document_type: data_catalog
year: 2026
section: telemetry_and_sources
version: 1.0.0
last_updated: {now_iso}
source_files:
  - backend/app/sim/client.py
  - backend/app/state/sync.py
  - fixtures/
---

# Data Sources Catalog & Telemetry Ingestion Specifications

## 1. Verified System Ingestion Feeds
FuelGuard consumes data across four primary channels:

1. **Simulator REST API (`http://simulator-api:8000`):**
   - Poll cadence: 1.0 second.
   - Endpoints: `/v1/instance`, `/v1/depots`, `/v1/stations`, `/v1/routes`, `/v1/supply-arrivals`, `/v1/events`, `/v1/allocations`, `/v1/metrics`.
   - Authoritative ground truth for all simulation states.
2. **Simulator Server-Sent Events (SSE):**
   - Stream endpoint: `/v1/events/stream`.
   - Delivers real-time notifications for simulation step advancement, new event injection, and allocation arrivals.
3. **Forecaster Service (`http://forecaster:8090`):**
   - Endpoint: `POST /forecast`.
   - Provides 24-tick horizon mean, p10, and p90 demand predictions.
4. **Historical Demand Archive (`fixtures/demand_history.json`):**
   - 1,176+ tick records used for baseline calibration, residual calculation, and offline RAG benchmarking.
"""

    docs["external_data/fuel_market_context.md"] = f"""---
document_id: DOC-EXT-002
filename: fuel_market_context.md
category: external_data
document_type: domain_context
year: 2026
section: market_overview
version: 1.0.0
last_updated: {now_iso}
notice: "DOMESTIC MARKET REFERENCE CONTEXT: Provided for domain realism and operational reference."
---

# Bangladesh Downstream Petroleum Market Context & Operational Structure

> [!NOTE]
> This document provides verified domain reference context on the downstream petroleum distribution structure in Bangladesh. It serves as background knowledge for the RAG and Copilot systems.

## 1. Institutional Framework
In Bangladesh, the downstream petroleum sector is overseen by the **Bangladesh Petroleum Corporation (BPC)** under the Energy and Mineral Resources Division:
- **Refinery:** Eastern Refinery Limited (ERL) located in Chattogram processes imported crude oil.
- **Oil Marketing Companies (OMCs):** Three major state-owned distribution companies operate regional marketing and terminal infrastructure:
  1. Padma Oil Company Limited (POCL)
  2. Meghna Petroleum Limited (MPL)
  3. Jamuna Oil Company Limited (JOCL)

## 2. Primary Petroleum Products
1. **High Speed Diesel (HSD):** Accounts for approximately 70% of total national commercial petroleum consumption. Critical for freight transport, inter-district buses, inland water vessels, and agricultural irrigation pumps.
2. **Motor Spirit (MS / Petrol):** Standard unleaded petrol (Research Octane Number 87–89), consumed primarily by motorcycles and light commercial vehicles.
3. **Premier Octane (HOBC):** High-octane blend (RON 95), utilized by modern passenger cars, microbuses, and high-compression engines.

## 3. Operational Supply Chain Topology
Refinery output and imported refined products are received at Chattogram main terminal installations (Guptakhal/Patenga). Bulk product moves via coastal tankers and rail tankers to regional distribution depots (including Dhaka-Gazipur and Chattogram-Patiya corridors), from which tank lorries dispatch fuel to retail filling stations.
"""

    docs["external_data/transportation_context.md"] = f"""---
document_id: DOC-EXT-003
filename: transportation_context.md
category: external_data
document_type: logistics_context
year: 2026
section: transport_geography
version: 1.0.0
last_updated: {now_iso}
notice: "CORRIDOR REFERENCE CONTEXT: Operational geography reference for route logistics."
---

# Regional Logistics Corridors & Road Transportation Context

> [!NOTE]
> This document describes the physical transport corridors modeled in the FuelGuard simulation environment.

## 1. Dhaka North Distribution Corridor
- **Depot Hub:** Gazipur Depot (`depot-gazipur`).
- **Corridors:**
  - **Gazipur to Tongi (`route-gazipur-tongi`):** Heavy industrial traffic along the Dhaka-Mymensingh Highway. Dense freight movement; travel time 30 mins (2 ticks).
  - **Gazipur to Mirpur (`route-gazipur-mirpur`):** Arterial entry into the Dhaka metropolitan area via Ashulia and Gabtoli corridors; travel time 30 mins (2 ticks).

## 2. Chattogram & Southeastern Coastal Corridor
- **Depot Hub:** Patiya Depot (`depot-patiya`).
- **Corridors:**
  - **Patiya to Karnaphuli (`route-patiya-karnaphuli`):** Crosses Karnaphuli industrial and port arterial zone via Shah Amanat Bridge corridor; travel time 30 mins (2 ticks).
  - **Patiya to Cox's Bazar (`route-patiya-coxsbazar`):** Connects south along the N1 National Highway (Chattogram-Cox's Bazar Highway). Single-lane sections and terrain contribute to longer transit latency of 45 mins (3 ticks).

## 3. Inter-Division Arterial (Emergency Backup Corridor)
- **N1 Trunk Route:** The Dhaka-Chattogram Highway connects the two major economic divisions.
- **Cross-Division Links:** `route-gazipur-karnaphuli` and `route-patiya-mirpur`.
- Travel duration is 60 mins (4 ticks), with shipments capped at 5,000 L. These routes provide critical failover redundancy during localized depot stockouts or regional bridge closures.
"""

    docs["external_data/external_constraints.md"] = f"""---
document_id: DOC-EXT-004
filename: external_constraints.md
category: external_data
document_type: regulatory_context
year: 2026
section: regulatory_and_safety
version: 1.0.0
last_updated: {now_iso}
notice: "SAFETY & REGULATORY REFERENCE CONTEXT: Standard petroleum handling benchmarks."
---

# Petroleum Handling Regulations, Ullage Margins & Safety Standards

> [!NOTE]
> Operational safety reference for retail station ullage margins and transport regulations.

## 1. Tank Ullage & Vapour Safety Margins
Under standard Department of Explosives (DoE) regulations:
- **Maximum Safe Fill Level:** Petroleum storage tanks must not be filled beyond 95% of gross volumetric capacity to accommodate thermal expansion and vapor headspace.
- **Deadstock / Heel Allowance:** Underground retail tanks maintain a minimum heel (typically 500–1,000 L) below the suction pump line that cannot be served to vehicles.

## 2. Road Tank Lorry Transport Constraints
- **Axle Load & Capacity Limits:** Standard rigid tank lorries operating on regional highways are licensed for capacities between 5,000 L and 9,000 L (divided into separate 1,500–2,500 L compartments).
- **Safety Integrity:** No loading permitted during severe storm/lightning events or road bridge structural alerts.

## 3. Emergency Priority Rationing Tiers
In the event of network-wide supply shortfalls (such as the simulation supply cliff following tick 212):
1. **Tier 1 (Priority Critical):** Emergency services, government administrative centers, and hospital standby generators.
2. **Tier 2 (Core Economic):** Public transport buses and commercial freight corridors.
3. **Tier 3 (Private Passenger):** Retail passenger vehicles and non-essential consumers.
"""

    created_files = []
    for rel_path, content in docs.items():
        file_path = data_dir / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        if file_path.exists() and not force:
            # Check if file has a manual safeguard header
            existing_text = file_path.read_text(encoding="utf-8")
            if "manual_edit: true" in existing_text:
                print(f"[SKIP] {rel_path} contains 'manual_edit: true', preserving manual edits.")
                continue

        file_path.write_text(content.strip() + "\n", encoding="utf-8")
        created_files.append(str(file_path))
        print(f"[GENERATED] {file_path}")

    return created_files


def main():
    parser = argparse.ArgumentParser(description="Generate FuelGuard RAG Knowledge Base Documents")
    parser.add_argument("--force", action="store_true", help="Force overwrite of existing documents")
    parser.add_argument("--data-dir", default="rag_data", help="Output directory for rag documents")
    args = parser.parse_args()

    data_dir = REPO_ROOT / args.data_dir
    print(f"Generating FuelGuard RAG documents in: {data_dir}")
    files = generate_documents(data_dir, force=args.force)
    print(f"\nSuccessfully generated {len(files)} knowledge base documents.")


if __name__ == "__main__":
    main()
