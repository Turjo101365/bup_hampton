import type { NetworkSnapshot, RLRecommendResponse, RLRecommendation } from "../../api/types";
import { Skeleton } from "../../components/ui";
import { fuelName, litres, placeName } from "../../lib/format";

interface RecommendationCardProps {
  fetchRlRecommendation: () => void;
  isRejected: boolean;
  rec: RLRecommendation | null | undefined;
  rlError: string | null;
  rlLoading: boolean;
  rlRec: RLRecommendResponse | null;
  snap: NetworkSnapshot | null;
}

/** The card with the recommendation of the RL agent and its safety checks. */
export function RecommendationCard({ fetchRlRecommendation, isRejected, rec, rlError, rlLoading, rlRec, snap }: RecommendationCardProps) {
  return (
    <section className="card">
      <div className="hd">
        <div className="stack" style={{ gap: 2 }}>
          <span className="q">1 · Live RL Recommendation</span>
          <h3>Proposed Dispatch Decision</h3>
        </div>
        <button
          className="btn ghost xsmall"
          onClick={fetchRlRecommendation}
          disabled={rlLoading}
          style={{ padding: "4px 8px" }}
        >
          {rlLoading ? "Evaluating…" : "Re-evaluate RL"}
        </button>
      </div>

      {/* AI Warning Banner */}
      <div
        className="note"
        style={{
          marginTop: 8,
          background: "var(--sunken)",
          borderLeft: "3px solid var(--accent)",
          padding: "8px 12px",
        }}
      >
        <span className="kicker" style={{ color: "var(--accent)" }}>
          AI Recommendation · Human-in-the-Loop Required
        </span>
        <p className="xsmall muted" style={{ marginTop: 2 }}>
          The RL agent does <strong>not</strong> directly execute dispatches to the simulator. An authorized
          operator must review and approve the recommended allocation.
        </p>
      </div>

      {rlLoading && !rlRec ? (
        <div style={{ marginTop: 14 }}>
          <Skeleton lines={4} />
        </div>
      ) : rlError ? (
        <p className="note crit" style={{ marginTop: 12 }}>
          {rlError}
        </p>
      ) : isRejected ? (
        <div className="note warn" style={{ marginTop: 12 }}>
          <b>Recommendation Held by Guardrails:</b> {rlRec?.reason}
          <p className="xsmall muted" style={{ marginTop: 4 }}>
            System safely falls back to standard LP Optimizer (<code>lp-v2</code>) or Greedy baseline.
          </p>
        </div>
      ) : rec ? (
        <div className="stack" style={{ gap: 12, marginTop: 14 }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "12px 14px",
              background: "var(--sunken)",
              borderRadius: 6,
            }}
          >
            <div className="stack" style={{ gap: 2 }}>
              <span className="xsmall muted">Route & Dispatch</span>
              <span style={{ fontSize: 16, fontWeight: 600 }}>
                {placeName(snap, rec.source_depot)} Depot <span style={{ color: "var(--lime)" }}>→</span>{" "}
                {placeName(snap, rec.destination_station)}
              </span>
              <span className="xsmall mono faint">{rec.route}</span>
            </div>
            <div style={{ textAlign: "right" }}>
              <span className="xsmall muted">{fuelName(rec.fuel_type)}</span>
              <div style={{ fontSize: 20, fontWeight: 700, color: "var(--ink)" }}>
                {litres(rec.quantity)}
              </div>
            </div>
          </div>

          {/* Deterministic Guardrail Checks */}
          <div>
            <span className="kicker">Safety & Policy Guardrails</span>
            <div className="checks" style={{ marginTop: 6 }}>
              <div>
                <i className="y">✓</i>
                <span>Depot 10% Reserve Floor Protected</span>
              </div>
              <div>
                <i className="y">✓</i>
                <span>Route Status Verified (AVAILABLE)</span>
              </div>
              <div>
                <i className="y">✓</i>
                <span>Depot Per-Tick Dispatch Limit Respected</span>
              </div>
              <div>
                <i className="y">✓</i>
                <span>Station Tank Ullage & Headroom Verified</span>
              </div>
              <div>
                <i className="y">✓</i>
                <span>Positive Shipment Quantity Verified</span>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <p className="empty" style={{ marginTop: 12 }}>
          Network state is balanced. RL policy recommends 0 L dispatch at this step.
        </p>
      )}
    </section>
  );
}
