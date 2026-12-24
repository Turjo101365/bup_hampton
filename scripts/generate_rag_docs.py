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

from rag_docs.external import external_data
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
    docs.update(external_data(now_iso))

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
