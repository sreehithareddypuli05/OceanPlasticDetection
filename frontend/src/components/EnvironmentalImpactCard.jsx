const IMPACT_COPY = {
  Severe: "Concentrated plastic debris like this can take 100–500 years to break down and commonly entangles marine life or fragments into microplastics.",
  High: "Visible plastic waste at this density is a strong candidate for entanglement risk and shoreline accumulation.",
  Moderate: "Scattered plastic fragments can still be ingested by marine species and should be tracked over time.",
  Low: "Minimal signal detected — worth a manual look, but unlikely to represent significant pollution on its own.",
  Clean: "No plastic waste detected in this frame — a good sign for this stretch of water.",
};

export default function EnvironmentalImpactCard({ result }) {
  if (!result) return null;

  const copy = IMPACT_COPY[result.severity] || "";

  return (
    <div className="glass-card impact-card" id="impact">
      <h3 style={{ marginTop: 0 }}>🌍 Environmental Impact</h3>
      <div className="impact-grid">
        <div>
          <div className="impact-card__value">
            <span className={`severity-dot severity--${result.severity}`} />
            {result.severity}
          </div>
          <div className="impact-card__label">Severity</div>
        </div>
        <div>
          <div className="impact-card__value">{result.risk_level}</div>
          <div className="impact-card__label">Pollution Risk</div>
        </div>
        <div>
          <div className="impact-card__value">{result.confidence}%</div>
          <div className="impact-card__label">Model Confidence</div>
        </div>
      </div>
      <p style={{ marginTop: 18, fontSize: 13.5, color: "var(--text-soft)", lineHeight: 1.6 }}>
        {copy}
      </p>
    </div>
  );
}
