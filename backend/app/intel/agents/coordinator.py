"""Weighs the other agents and settles the policy and its confidence."""

import json
import os

from app.contracts import AgentAssessment, NetworkSnapshot, TwinFuture
from app.obs.logging import log_event


class ExecutiveCoordinatorAgent:
    """Primary Executive Brain powered by OpenAI (gpt-4o-mini). Synthesizes all agents, arbitrates disputes,
    and decides final policy and consensus score."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        timeout: float = 3.0,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")
        self.model = model or os.getenv("COPILOT_MODEL", "gpt-4o-mini")
        self.timeout = timeout

    def synthesize(
        self,
        snapshot: NetworkSnapshot,
        candidate_id: str,
        twin_futures: list[TwinFuture],
        demand: AgentAssessment,
        logistics: AgentAssessment,
        safety: AgentAssessment,
        critic: AgentAssessment,
        critic_text: str,
    ) -> tuple[str, float, str, bool]:
        """Returns: (selected_policy, consensus_score, executive_verdict, requires_human)."""
        f_noop = twin_futures[0] if twin_futures else None
        f_chosen = next((f for f in twin_futures if f.candidate_id == candidate_id), None)
        avoided_l = (f_noop.network_unmet_liters - f_chosen.network_unmet_liters) if (f_noop and f_chosen) else 0.0

        # Safety VETO override is absolute
        if safety.status == "VETO":
            reason_str = "; ".join(safety.concerns)
            return (
                "noop",
                0.40,
                f"EXECUTIVE VETO: Safety Auditor blocked dispatch due to critical constraint: {reason_str}",
                True,
            )

        # Primary OpenAI call for Executive Synthesis
        if self.api_key and not self.api_key.startswith("<"):
            try:
                system_prompt = (
                    "You are FuelGuard Executive AI, the chief coordinator for fuel supply logistics.\n"
                    "Synthesize reports from specialized agents (Demand, Logistics, Safety, and the HF Critic).\n"
                    "RULES:\n"
                    "1. Respond with valid JSON only matching this schema:\n"
                    '   {"selected_policy": "lp-v2", "consensus_score": 0.92, "requires_human": false, '
                    '"verdict": "2 short sentences explaining decision tradeoff"}\n'
                    "2. Follow standard FuelGuard wording: write 'X L projected unmet demand avoided vs the no-action "
                    "counterfactual' and never 'saved X L'.\n"
                    "3. Adhere strictly to the facts."
                )

                user_prompt = (
                    f"Operational Facts:\n"
                    f"- Sim Tick: {snapshot.tick}\n"
                    f"- Proposed Policy: {candidate_id}\n"
                    f"- Projected Unmet Avoided: {avoided_l:.0f} L\n"
                    f"- Demand Agent: {demand.status} - {demand.summary}\n"
                    f"- Logistics Agent: {logistics.status} - {logistics.summary}\n"
                    f"- Safety Auditor: {safety.status} - {safety.summary}\n"
                    f"- HF Adversarial Critic: {critic.status} - {critic_text}\n"
                )

                from openai import OpenAI

                client = OpenAI(api_key=self.api_key, timeout=self.timeout)
                res = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                    max_tokens=180,
                    temperature=0.1,
                )
                data = json.loads(res.choices[0].message.content or "{}")
                sel_policy = data.get("selected_policy") or candidate_id
                c_score = float(data.get("consensus_score", 0.90))
                req_human = bool(data.get("requires_human", False))
                verdict = data.get("verdict", "")

                if verdict:
                    return sel_policy, max(0.40, min(0.99, c_score)), verdict, req_human
            except Exception as exc:
                log_event("multiagent.openai_executive_fallback", error=repr(exc)[:150])

        # Deterministic Executive Fallback
        c_score = 0.95
        if demand.status != "OK":
            c_score -= 0.05
        if logistics.status != "OK":
            c_score -= 0.10
        if critic.status != "OK":
            c_score -= 0.05
        if snapshot.is_stale:
            c_score -= 0.30

        req_human = safety.status != "OK" or snapshot.is_stale or c_score < 0.80
        verdict = (
            f"Executive consensus affirms {candidate_id}: avoids {avoided_l:.0f} L projected unmet demand "
            f"vs the no-action counterfactual while maintaining depot stability and corridor throughput."
        )

        return candidate_id, round(max(0.40, min(0.99, c_score)), 2), verdict, req_human
