const STACK = [
  { name: "TensorFlow / Keras", role: "MobileNetV2 transfer-learning classifier" },
  { name: "Grad-CAM", role: "Visual explanation of model attention" },
  { name: "Flask + SQLite", role: "Inference API and prediction history store" },
  { name: "ReportLab", role: "Auto-generated PDF analysis reports" },
  { name: "React + Vite", role: "Interactive dashboard and live demo UI" },
];

export default function TechSection() {
  return (
    <section className="section">
      <div className="container">
        <span className="eyebrow">Under the hood</span>
        <h2 className="section-heading" style={{ marginBottom: 28 }}>
          Technology stack
        </h2>
        <div className="impact-grid">
          {STACK.map((t) => (
            <div key={t.name} className="glass-card impact-card">
              <div className="impact-card__value" style={{ fontSize: 17 }}>{t.name}</div>
              <div className="impact-card__label">{t.role}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
