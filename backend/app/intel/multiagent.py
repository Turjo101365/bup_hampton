"""
FuelGuard Multi-Agent Decision System (backend/app/intel/multiagent.py)

Orchestrates specialized autonomous agents for fuel network grid management:
1. DemandForecasterAgent: Analyzes consumption trends, spikes, and stockout horizons.
2. SupplyLogisticsAgent: Evaluates depot stocks, transit latencies, route disruptions, and dispatch limits.
3. SafetyAuditorAgent: Enforces strict physical guardrails (zero tank overflow, headroom, closed stations).
4. AdversarialCriticAgent: Powered by Hugging Face (meta-llama/Llama-3.1-8B-Instruct), stress-testing allocations.
5. ExecutiveCoordinatorAgent: Powered by OpenAI (gpt-4o-mini) as the primary decision brain, arbitrating trade-offs
   and finalizing consensus policy and confidence.

Includes 100% resilient deterministic fallbacks for high-frequency simulated execution without network blocking.
"""

from __future__ import annotations

from app.contracts import (
    AgentRole,
    AllocationLeg,
    ForecastResponse,
    MultiAgentDecision,
    NetworkSnapshot,
    RiskItem,
    Signal,
    TwinFuture,
)
from app.intel.agents.coordinator import ExecutiveCoordinatorAgent
from app.intel.agents.critic import AdversarialCriticAgent
from app.intel.agents.forecaster import DemandForecasterAgent
from app.intel.agents.logistics import SupplyLogisticsAgent
from app.intel.agents.safety import SafetyAuditorAgent


class MultiAgentDecisionSystem:
    """Orchestrates the multi-agent decision cycle: Demand + Logistics + Safety + Critic + Executive."""

    def __init__(
        self,
        hf_api_key: str | None = None,
        openai_api_key: str | None = None,
        hf_model: str = "meta-llama/Llama-3.1-8B-Instruct",
        openai_model: str = "gpt-4o-mini",
    ):
        self.demand_agent = DemandForecasterAgent()
        self.logistics_agent = SupplyLogisticsAgent()
        self.safety_agent = SafetyAuditorAgent()
        self.critic_agent = AdversarialCriticAgent(api_key=hf_api_key, model=hf_model)
        self.executive_agent = ExecutiveCoordinatorAgent(api_key=openai_api_key, model=openai_model)

    def evaluate_and_deliberate(
        self,
        snapshot: NetworkSnapshot,
        forecasts: dict[tuple[str, str], ForecastResponse],
        risks: list[RiskItem],
        signals: list[Signal],
        candidate_id: str,
        candidate_legs: list[AllocationLeg],
        twin_futures: list[TwinFuture],
    ) -> MultiAgentDecision:
        """Executes full multi-agent cycle with consensus arbitration."""
        # 1. Specialized Domain Assessments
        demand_assessment = self.demand_agent.evaluate(snapshot, forecasts, risks, signals)
        logistics_assessment = self.logistics_agent.evaluate(snapshot, candidate_legs)
        safety_assessment, safety_requires_human = self.safety_agent.evaluate(snapshot, candidate_legs)

        # 2. Hugging Face Adversarial Stress-Testing
        critic_assessment, critic_review = self.critic_agent.critique(
            snapshot, candidate_legs, twin_futures, demand_assessment, logistics_assessment
        )

        # 3. OpenAI Primary Executive Arbitration
        chosen_policy, consensus_score, executive_verdict, exec_requires_human = self.executive_agent.synthesize(
            snapshot=snapshot,
            candidate_id=candidate_id,
            twin_futures=twin_futures,
            demand=demand_assessment,
            logistics=logistics_assessment,
            safety=safety_assessment,
            critic=critic_assessment,
            critic_text=critic_review,
        )

        # Calculate projected unmet avoided
        f_noop = twin_futures[0] if twin_futures else None
        f_chosen = next((f for f in twin_futures if f.candidate_id == chosen_policy), None)
        unmet_diff = (f_noop.network_unmet_liters - f_chosen.network_unmet_liters) if (f_noop and f_chosen) else 0.0
        unmet_avoided = max(0.0, unmet_diff)

        assessments = {
            AgentRole.DEMAND_FORECASTER.value: demand_assessment,
            AgentRole.SUPPLY_LOGISTICS.value: logistics_assessment,
            AgentRole.SAFETY_AUDITOR.value: safety_assessment,
            AgentRole.ADVERSARIAL_CRITIC.value: critic_assessment,
        }

        return MultiAgentDecision(
            primary_provider="openai",
            critic_provider="huggingface",
            consensus_score=consensus_score,
            selected_policy=chosen_policy,
            agent_assessments=assessments,
            critic_review=critic_review,
            executive_verdict=executive_verdict,
            requires_human_override=safety_requires_human or exec_requires_human,
            unmet_avoided_liters=round(unmet_avoided, 1),
        )
