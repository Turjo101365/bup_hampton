import type { DecisionRecord, RLRecommendation } from "../../api/types";
import type { Dispatch, SetStateAction } from "react";
import { Chip } from "../../components/ui";
import { DEFAULT_OPERATOR_KEY } from "../../api/client";

interface ReviewFormProps {
  handleReview: (kind: "approve" | "reject") => Promise<void>;
  key: string;
  reason: string;
  rec: RLRecommendation | null | undefined;
  reviewBusy: "approve" | "reject" | null;
  reviewMessage: { tone: "ok" | "warn" | "crit"; text: string } | null;
  reviewResult: DecisionRecord | null;
  setKey: Dispatch<SetStateAction<string>>;
  setReason: Dispatch<SetStateAction<string>>;
}

/** The form in which a person approves, changes or rejects the recommendation. */
export function ReviewForm({
  handleReview,
  key,
  reason,
  rec,
  reviewBusy,
  reviewMessage,
  reviewResult,
  setKey,
  setReason,
}: ReviewFormProps) {
  return (
    <section className="card">
      <div className="hd">
        <div className="stack" style={{ gap: 2 }}>
          <span className="q">2 · Human Review Controls</span>
          <h3>Operator Authorization</h3>
        </div>
      </div>

      <div className="stack" style={{ gap: 12, marginTop: 10 }}>
        <p className="small muted">
          Operational decisions require operator confirmation. Approving commits this action to the official
          BUP Fuel Supply Simulator.
        </p>

        <div className="row" style={{ alignItems: "flex-end" }}>
          <label className="stack grow" style={{ gap: 4 }}>
            <span className="kicker">Audit Note / Operational Context</span>
            <input
              className="field"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. Approved routine replenishment per RL recommendation"
              maxLength={300}
            />
          </label>
          <label className="stack" style={{ gap: 4, width: 180 }}>
            <span className="kicker">Operator Key</span>
            <input
              className="field"
              type="password"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder={`Key (dev: ${DEFAULT_OPERATOR_KEY})`}
            />
          </label>
        </div>

        <div className="row" style={{ gap: 10 }}>
          <button
            className="btn primary lg"
            disabled={reviewBusy !== null || !rec}
            onClick={() => handleReview("approve")}
          >
            {reviewBusy === "approve" ? "Submitting to Simulator…" : "Approve Recommendation"}
          </button>
          <button
            className="btn danger lg"
            disabled={reviewBusy !== null || !rec}
            onClick={() => handleReview("reject")}
          >
            {reviewBusy === "reject" ? "Rejecting…" : "Reject with Reason"}
          </button>
        </div>

        {reviewMessage && <p className={`note ${reviewMessage.tone}`}>{reviewMessage.text}</p>}

        {reviewResult && (
          <div
            className="stack"
            style={{
              gap: 6,
              padding: "10px 12px",
              background: "var(--sunken)",
              borderRadius: 6,
              marginTop: 4,
            }}
          >
            <span className="kicker">Simulator Submission Audit</span>
            <div className="row between xsmall">
              <span>Decision ID: <code className="mono">{reviewResult.decision_id}</code></span>
              <span>Stage: <Chip tone={reviewResult.stage === "executed" ? "ok" : "warn"}>{reviewResult.stage}</Chip></span>
            </div>
            {reviewResult.submissions?.map((s, idx) => (
              <div key={idx} className="xsmall mono muted">
                Key: {s.idempotency_key} · Result: <strong>{s.result}</strong> · Alloc #{s.sim_allocation_id ?? "—"}
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
