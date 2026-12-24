import type { RAGSearchResult } from "../../api/types";
import { Chip } from "../../components/ui";

interface PolicyListProps {
  ragPolicies: RAGSearchResult[];
}

/** The list of policies that apply to a recommendation. */
export function PolicyList({ ragPolicies }: PolicyListProps) {
  return (
    <section className="card">
      <div className="hd">
        <div className="stack" style={{ gap: 2 }}>
          <span className="q">3 · RAG Policy Grounding</span>
          <h3>Applicable Operational Policies</h3>
        </div>
        <Chip tone="idle">{ragPolicies.length} cited rules</Chip>
      </div>
      <p className="xsmall muted" style={{ marginTop: 6 }}>
        Retrieved by FuelGuard RAG hybrid retriever (dense vector similarity + BM25 keyword matching) to justify
        decision constraints.
      </p>

      <div className="stack" style={{ gap: 10, marginTop: 12 }}>
        {ragPolicies.map((p) => (
          <div
            key={p.chunk_id}
            style={{
              padding: "10px 12px",
              background: "var(--sunken)",
              borderRadius: 6,
              borderLeft: "3px solid var(--ok)",
            }}
          >
            <div className="row between" style={{ marginBottom: 4 }}>
              <b style={{ fontSize: 13 }}>
                {p.section ? `${p.section} · ` : ""}
                {p.source}
              </b>
              <Chip tone="idle">Match: {Math.round(p.score * 100)}%</Chip>
            </div>
            <p className="xsmall" style={{ margin: 0, color: "var(--ink-2)", lineHeight: 1.45 }}>
              {p.content.slice(0, 240)}…
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
