import type { RAGStatsResponse, RLRecommendResponse, RLStatsResponse } from "../../api/types";

interface OverviewCardsProps {
  confidencePct: number;
  ragStats: RAGStatsResponse | null;
  rlRec: RLRecommendResponse | null;
  rlStats: RLStatsResponse | null;
}

/** The cards with the key numbers of the RL agent. */
export function OverviewCards({ confidencePct, ragStats, rlRec, rlStats }: OverviewCardsProps) {
  return (
    <div className="kpis" style={{ gridTemplateColumns: "repeat(4, 1fr)" }}>
      <div className="kpi">
        <span className="kicker">RL Policy Model</span>
        <span className="v" style={{ fontSize: 22, textTransform: "capitalize" }}>
          {rlStats?.model_name.replace("_", " ") ?? "fuel_ppo"}
        </span>
        <span className="s">PPO Actor-Critic · {rlStats?.model_version ?? "v1"}</span>
      </div>
      <div className="kpi">
        <span className="kicker">Inference Latency</span>
        <span className="v" style={{ fontSize: 22 }}>
          {rlRec?.latency_ms != null ? rlRec.latency_ms.toFixed(1) : "—"} <small>ms</small>
        </span>
        <span className="s">PyTorch CPU/MPS inference</span>
      </div>
      <div className="kpi">
        <span className="kicker">Confidence Score</span>
        <span className="v" style={{ fontSize: 22, color: confidencePct >= 80 ? "var(--ok)" : "var(--warn)" }}>
          {confidencePct}%
        </span>
        <span className="s">Action certainty & gate threshold</span>
      </div>
      <div className="kpi">
        <span className="kicker">RAG Knowledge Base</span>
        <span className="v" style={{ fontSize: 22 }}>
          {ragStats?.counts?.total_documents ?? 8} <small>docs</small>
        </span>
        <span className="s">{ragStats?.counts?.total_chunks ?? 42} indexed semantic chunks</span>
      </div>
    </div>
  );
}
