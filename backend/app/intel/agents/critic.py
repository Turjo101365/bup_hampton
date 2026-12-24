"""Looks for weak points in a proposed allocation, with a language model when a key is set."""

import os

import httpx

from app.contracts import AgentAssessment, AgentRole, AllocationLeg, NetworkSnapshot, TwinFuture
from app.obs.logging import log_event


class AdversarialCriticAgent:
    """Cross-validator and adversarial stress-tester powered by Hugging Face Inference API."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "meta-llama/Llama-3.1-8B-Instruct",
        timeout: float = 3.0,
    ):
        self.api_key = (
            api_key if api_key is not None else (os.getenv("HUGGINGFACE_API_KEY", "") or os.getenv("HF_TOKEN", ""))
        )
        self.model = model or os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct")
        self.timeout = timeout
        self.router_url = "https://router.huggingface.co/v1/chat/completions"

    def critique(
        self,
        snapshot: NetworkSnapshot,
        candidate_legs: list[AllocationLeg],
        twin_futures: list[TwinFuture],
        demand_assessment: AgentAssessment,
        logistics_assessment: AgentAssessment,
    ) -> tuple[AgentAssessment, str]:
        # Formulate concise facts for critic LLM
        noop_unmet = twin_futures[0].network_unmet_liters if twin_futures else 0.0
        lp_unmet = twin_futures[2].network_unmet_liters if len(twin_futures) > 2 else 0.0
        avoided = max(0.0, noop_unmet - lp_unmet)
        total_vol = sum(leg.quantity_liters for leg in candidate_legs)

        context_lines = [
            f"Sim Tick: {snapshot.tick}",
            f"Total Shipments: {len(candidate_legs)} legs ({total_vol:.0f} L total)",
            f"Twin Projection: {avoided:.0f} L unmet demand avoided vs no-op ({noop_unmet:.0f} L -> {lp_unmet:.0f} L)",
            f"Demand Agent Status: {demand_assessment.status} ({demand_assessment.summary})",
            f"Logistics Agent Status: {logistics_assessment.status}",
        ]
        if logistics_assessment.concerns:
            context_lines.append("Logistics Concerns: " + "; ".join(logistics_assessment.concerns[:2]))

        context_str = "\n".join(context_lines)

        # Attempt Hugging Face router inference
        if self.api_key and not self.api_key.startswith("<"):
            try:
                headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
                prompt = (
                    "You are the Adversarial Logistics Critic for a national fuel supply grid.\n"
                    "Your role: Stress-test this proposed allocation plan. Identify hidden vulnerabilities, "
                    "such as single-corridor dependence, depot buffer exhaustion, or edge-case delays.\n"
                    "RULES:\n"
                    "1. Respond in 2-3 concise sentences (under 60 words).\n"
                    "2. Cite only real operational considerations.\n"
                    "3. Rate risk as LOW, MEDIUM, or HIGH.\n\n"
                    f"Operational Facts:\n{context_str}\n\nCritique:"
                )
                payload = {
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 120,
                    "temperature": 0.2,
                }
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(self.router_url, headers=headers, json=payload)
                    if resp.status_code == 200:
                        content = resp.json()["choices"][0]["message"]["content"].strip()
                        return AgentAssessment(
                            role=AgentRole.ADVERSARIAL_CRITIC,
                            status="WARN" if "HIGH" in content.upper() or "MEDIUM" in content.upper() else "OK",
                            confidence=0.88,
                            summary=f"HF Critic ({self.model}): Plan stress-tested successfully.",
                            key_findings=[content],
                            concerns=[content] if "HIGH" in content.upper() else [],
                            provider=f"huggingface/{self.model}",
                        ), content
            except Exception as exc:
                log_event("multiagent.hf_critic_fallback", error=repr(exc)[:150])

        # Heuristic Deterministic Critic Fallback
        heuristic_concerns = []
        risk_level = "LOW"

        # Check if single route stations are being supplied
        single_route_stations = []
        for s_id in snapshot.station_map:
            routes_to = [r for r in snapshot.route_map.values() if r.destination_station_id == s_id]
            if len(routes_to) == 1:
                single_route_stations.append(s_id)

        critique_lines = [
            f"Adversarial review over {len(candidate_legs)} legs: Counterfactual avoids {avoided:.0f}L unmet demand.",
        ]
        if single_route_stations:
            critique_lines.append(
                f"Vulnerability watch: {len(single_route_stations)} stations have no redundant supply corridor."
            )
            heuristic_concerns.append("Single-corridor reliance on critical stations.")
            risk_level = "MEDIUM"

        critique_text = " ".join(critique_lines)
        return AgentAssessment(
            role=AgentRole.ADVERSARIAL_CRITIC,
            status="WARN" if risk_level != "LOW" else "OK",
            confidence=0.85,
            summary=f"Critic (Heuristic Fallback): Stress-test evaluated risk as {risk_level}.",
            key_findings=[critique_text],
            concerns=heuristic_concerns,
            provider="heuristic_adversarial_critic",
        ), critique_text
