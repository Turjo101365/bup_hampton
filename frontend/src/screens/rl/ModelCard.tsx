/** The card with the details of the RL model. */
export function ModelCard() {
  return (
    <details className="card more">
      <summary>
        <span className="q">Model Architecture & Reward Weights</span>
      </summary>
      <div className="stack" style={{ gap: 10, marginTop: 12 }}>
        <dl className="stat">
          <dt>Network Architecture</dt>
          <dd>Shared LayerNorm MLP (256 → 256) + Actor & Critic heads</dd>
          <dt>Observation Dimension</dt>
          <dd>58 continuous normalized features</dd>
          <dt>Action Space</dt>
          <dd>25 discrete combinations (Source Depot × Destination Station × Quantity)</dd>
          <dt>Optimization Algorithm</dt>
          <dd>Proximal Policy Optimization (PPO) · GAE λ=0.95 · Clip ε=0.2</dd>
          <dt>Demand Satisfaction Reward</dt>
          <dd className="mono">+2.0 / litre served</dd>
          <dt>Stockout Penalty</dt>
          <dd className="mono">-5.0 / litre unmet</dd>
          <dt>Transport Cost</dt>
          <dd className="mono">-0.05 / litre dispatched</dd>
          <dt>Reserve Violation Penalty</dt>
          <dd className="mono">-10.0 (if depot drops below 10% floor)</dd>
          <dt>Fallback Strategy</dt>
          <dd>Automated fallback to LP Optimizer or Priority Greedy</dd>
        </dl>
      </div>
    </details>
  );
}
