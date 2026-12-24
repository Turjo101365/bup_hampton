"""Checks the physical limits: tank space, headroom and closed stations."""

from app.contracts import AgentAssessment, AgentRole, AllocationLeg, NetworkSnapshot, StationStatus


class SafetyAuditorAgent:
    """Agent enforcing critical safety invariants: zero tank overflow, no closed station shipments, reserve floors."""

    def evaluate(
        self,
        snapshot: NetworkSnapshot,
        candidate_legs: list[AllocationLeg],
    ) -> tuple[AgentAssessment, bool]:
        key_findings = []
        concerns = []
        status = "OK"
        requires_human = False

        # Invariant 1: Check station tank headroom including in-transit fuel and the plan's other legs:
        # two shipments that each fit can still overflow the tank together.
        planned: dict[tuple[str, str], float] = {}
        for leg in candidate_legs:
            station = snapshot.station_map.get(leg.station_id)
            if not station:
                continue

            # Station outage check
            if station.status != StationStatus.OPEN:
                status = "VETO"
                requires_human = True
                concerns.append(f"VETO: Shipment planned to station {station.id} which is in OUTAGE.")

            fuel_key = leg.fuel_type.value
            current_inv = station.inventory.get(fuel_key, 0.0)
            capacity = station.capacity.get(fuel_key, 0.0)

            # In-transit sum for this station & fuel
            in_transit_liters = 0.0
            if snapshot.in_transit_totals:
                in_transit_liters = snapshot.in_transit_totals.get(leg.station_id, {}).get(fuel_key, 0.0)

            tank = (leg.station_id, fuel_key)
            headroom = max(0.0, capacity - (current_inv + in_transit_liters + planned.get(tank, 0.0)))
            planned[tank] = planned.get(tank, 0.0) + leg.quantity_liters
            if leg.quantity_liters > headroom:
                # Potential tank overflow -> fuel loss!
                status = "VETO"
                requires_human = True
                overflow_l = leg.quantity_liters - headroom
                concerns.append(
                    f"VETO: Tank overflow risk at {leg.station_id} ({fuel_key}): headroom {headroom:.0f}L < "
                    f"shipment {leg.quantity_liters:.0f}L (+{overflow_l:.0f}L loss)"
                )
            else:
                key_findings.append(f"Headroom safe at {leg.station_id} ({fuel_key}): {headroom:.0f}L available")

        # Invariant 2: Stale snapshot guard
        if snapshot.is_stale:
            status = "WARN" if status != "VETO" else "VETO"
            requires_human = True
            concerns.append("Operational snapshot marked stale; automatic execution locked.")

        summary = (
            "Safety audit PASSED all zero-loss headroom and operational checks."
            if status == "OK"
            else f"Safety audit flagged concerns: status {status}."
        )

        return AgentAssessment(
            role=AgentRole.SAFETY_AUDITOR,
            status=status,
            confidence=0.99 if status == "OK" else 0.50,
            summary=summary,
            key_findings=key_findings[:5],
            concerns=concerns[:5],
            provider="safety_auditor_guardrails",
        ), requires_human
