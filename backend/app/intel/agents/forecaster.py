"""Watches demand: trends, spikes and the time until a station runs dry."""

from app.contracts import AgentAssessment, AgentRole, ForecastResponse, NetworkSnapshot, RiskItem, Signal


class DemandForecasterAgent:
    """Agent specialized in demand anomaly detection, consumption trends, and stockout vulnerability."""

    def evaluate(
        self,
        snapshot: NetworkSnapshot,
        forecasts: dict[tuple[str, str], ForecastResponse],
        risks: list[RiskItem],
        signals: list[Signal],
    ) -> AgentAssessment:
        key_findings = []
        concerns = []

        urgent_risks = [r for r in risks if (r.hours_to_stockout is not None and r.hours_to_stockout <= 8.0)]
        spike_signals = [s for s in signals if "spike" in s.kind or "anomaly" in s.kind]

        for s in spike_signals:
            key_findings.append(f"Demand anomaly detected: {s.message or s.kind} on {s.station_id or 'network'}")

        for r in urgent_risks:
            concerns.append(
                f"Imminent stockout at {r.station_id} ({r.fuel.value}): {r.hours_to_stockout:.1f}h remaining, "
                f"shortage ~{r.projected_shortage_liters:.0f}L"
            )

        has_fallback_forecast = any(fc.fallback for fc in forecasts.values())
        if has_fallback_forecast:
            key_findings.append("Forecaster service running in fallback mode; baseline heuristic applied.")

        status = "CRIT" if any((r.hours_to_stockout or 99) < 4.0 for r in risks) else ("WARN" if urgent_risks else "OK")
        confidence = 0.92 if not has_fallback_forecast else 0.78

        summary = (
            f"Demand evaluation: {len(risks)} active risk items ({len(urgent_risks)} urgent <8h). "
            f"{'Severe pressure.' if status != 'OK' else 'Demand patterns within operating limits.'}"
        )

        return AgentAssessment(
            role=AgentRole.DEMAND_FORECASTER,
            status=status,
            confidence=confidence,
            summary=summary,
            key_findings=key_findings[:5],
            concerns=concerns[:5],
            provider="demand_forecaster_engine",
        )
