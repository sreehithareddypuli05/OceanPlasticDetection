const STEPS = [
  { title: "Upload", detail: "User drops or selects a water-surface image in the browser." },
  { title: "Preprocess", detail: "Image resized to 224×224, converted to RGB, normalized to 0–1." },
  { title: "Inference", detail: "MobileNetV2 classifier returns a sigmoid probability score." },
  { title: "Explain", detail: "Grad-CAM highlights the pixels that drove the decision." },
  { title: "Analyze", detail: "Confidence is mapped to a severity level and cleanup recommendation." },
  { title: "Store & Report", detail: "Result is saved to history and can be exported as a PDF report." },
];

export default function WorkflowSection() {
  return (
    <section id="workflow" className="section">
      <div className="container">
        <span className="eyebrow">Pipeline</span>
        <h2 className="section-heading" style={{ marginBottom: 28 }}>
          How a prediction happens
        </h2>
        <div className="impact-grid">
          {STEPS.map((s, i) => (
            <div key={s.title} className="glass-card impact-card">
              <div className="eyebrow" style={{ marginBottom: 6 }}>Step {i + 1}</div>
              <div className="impact-card__value" style={{ fontSize: 17 }}>{s.title}</div>
              <div className="impact-card__label">{s.detail}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
