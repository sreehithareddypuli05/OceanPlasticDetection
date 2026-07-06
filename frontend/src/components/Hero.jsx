export default function Hero() {
  return (
    <section className="hero">
      <svg
        className="hero__waves"
        viewBox="0 0 1440 140"
        preserveAspectRatio="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <path
          d="M0,80 C240,140 480,20 720,60 C960,100 1200,40 1440,80 L1440,140 L0,140 Z"
          fill="var(--primary)"
        />
      </svg>
      <div className="container">
        <div className="hero__content">
          <span className="eyebrow">AI-Powered Marine Monitoring</span>
          <h1 className="hero__title">
            Spot ocean plastic before it spreads.
          </h1>
          <p className="hero__sub">
            Upload a water-surface photo and a MobileNetV2 classifier
            returns an instant plastic-detection verdict — complete with
            confidence, a Grad-CAM explanation, and a cleanup
            recommendation.
          </p>
          <a href="#detect" className="hero__cta">
            Try a live detection ↓
          </a>
        </div>
      </div>
    </section>
  );
}
