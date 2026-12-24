"""Watches supply: depot stock, travel times, closed routes and dispatch limits."""

from app.contracts import AgentAssessment, AgentRole, AllocationLeg, NetworkSnapshot, RouteStatus


class SupplyLogisticsAgent:
    """Agent specialized in depot inventory balances, route transit constraints, and dispatch limits."""

    def evaluate(
        self,
        snapshot: NetworkSnapshot,
        candidate_legs: list[AllocationLeg],
    ) -> AgentAssessment:
        key_findings = []
        concerns = []
        status = "OK"

        disrupted_routes = {r_id: r for r_id, r in snapshot.route_map.items() if r.status != RouteStatus.AVAILABLE}
        if disrupted_routes:
            key_findings.append(f"{len(disrupted_routes)} route disruptions active in corridor network.")

        # Check depot dispatch capacity
        depot_allocs: dict[str, float] = {}
        for leg in candidate_legs:
            depot_allocs[leg.depot_id] = depot_allocs.get(leg.depot_id, 0.0) + leg.quantity_liters

            # Check if leg uses disrupted route
            route = snapshot.route_map.get(leg.route_id)
            if route and route.status != RouteStatus.AVAILABLE:
                status = "CRIT"
                concerns.append(f"Leg targets disrupted route {leg.route_id} ({leg.depot_id} -> {leg.station_id})")

            # Check route max_shipment
            if route and leg.quantity_liters > route.max_shipment:
                concerns.append(
                    f"Leg {leg.route_id} qty ({leg.quantity_liters:.0f}L) exceeds cap ({route.max_shipment:.0f}L)"
                )

        for d_id, qty in depot_allocs.items():
            depot = snapshot.depot_map.get(d_id)
            if depot:
                already_dispatched = snapshot.dispatched_this_tick.get(d_id, 0.0)
                remaining_cap = max(0.0, depot.dispatch_capacity_per_tick - already_dispatched)
                if qty > remaining_cap:
                    status = "CRIT"
                    concerns.append(f"Depot {d_id} dispatch {qty:.0f}L exceeds available capacity {remaining_cap:.0f}L")
                else:
                    key_findings.append(f"Depot {d_id} dispatch planned: {qty:.0f}L (cap: {remaining_cap:.0f}L)")

        total_liters = sum(leg.quantity_liters for leg in candidate_legs)
        summary = f"Logistics feasibility: {len(candidate_legs)} legs totaling {total_liters:.0f}L. Status is {status}."

        return AgentAssessment(
            role=AgentRole.SUPPLY_LOGISTICS,
            status=status,
            confidence=0.94 if status == "OK" else 0.60,
            summary=summary,
            key_findings=key_findings[:5],
            concerns=concerns[:5],
            provider="supply_logistics_engine",
        )
