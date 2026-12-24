import type { Dispatch, SetStateAction } from "react";
import type { RAGAskResponse } from "../../api/types";
import { QUICK_QUESTIONS } from "./quickQuestions";

interface KnowledgeSearchProps {
  handleAskRAG: (q: string) => void;
  ragAskResult: RAGAskResponse | null;
  ragLoading: boolean;
  ragQuery: string;
  setRagQuery: Dispatch<SetStateAction<string>>;
}

/** The search in the knowledge base with its answers. */
export function KnowledgeSearch({ handleAskRAG, ragAskResult, ragLoading, ragQuery, setRagQuery }: KnowledgeSearchProps) {
  return (
    <section className="card">
      <div className="hd">
        <div className="stack" style={{ gap: 2 }}>
          <span className="q">4 · Knowledge Assistant</span>
          <h3>Ask Project Knowledge & Rules</h3>
        </div>
      </div>

      <p className="xsmall muted" style={{ marginTop: 6 }}>
        Query project documents, standard operating procedures, and historical reports with grounded citations.
      </p>

      {/* Quick Question Chips */}
      <div className="row" style={{ gap: 6, flexWrap: "wrap", marginTop: 10 }}>
        {QUICK_QUESTIONS.map((q) => (
          <button
            key={q}
            className="btn ghost xsmall"
            style={{ textAlign: "left", fontSize: 11 }}
            onClick={() => handleAskRAG(q)}
          >
            {q}
          </button>
        ))}
      </div>

      {/* Query Form */}
      <form
        className="row"
        style={{ marginTop: 12 }}
        onSubmit={(e) => {
          e.preventDefault();
          handleAskRAG(ragQuery);
        }}
      >
        <input
          className="field grow"
          value={ragQuery}
          onChange={(e) => setRagQuery(e.target.value)}
          placeholder="Ask about rules, allocations, historical crises…"
        />
        <button className="btn primary" disabled={ragLoading || !ragQuery.trim()}>
          {ragLoading ? "Searching…" : "Ask RAG"}
        </button>
      </form>

      {/* Answer Display */}
      {ragAskResult && (
        <div
          className="stack"
          style={{
            gap: 10,
            marginTop: 14,
            padding: "12px 14px",
            background: "var(--sunken)",
            borderRadius: 6,
          }}
        >
          <div className="row between">
            <span className="kicker" style={{ color: "var(--lime)" }}>
              Grounded Answer ({ragAskResult.mode ?? "extractive"})
            </span>
            <span className="xsmall muted">Citations: {ragAskResult.sources?.length ?? 0}</span>
          </div>
          <p className="small" style={{ margin: 0, lineHeight: 1.5, color: "var(--ink)" }}>
            {ragAskResult.answer}
          </p>

          {/* Sources & Citations */}
          {ragAskResult.sources && ragAskResult.sources.length > 0 && (
            <div className="stack" style={{ gap: 4, marginTop: 8 }}>
              <span className="xsmall muted">Cited Sources:</span>
              {ragAskResult.sources.map((s, idx) => (
                <div key={idx} className="xsmall mono faint">
                  [{idx + 1}] <strong>{s.source}</strong> {s.section ? `(${s.section})` : ""} · Score: {Math.round(s.score * 100)}%
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
