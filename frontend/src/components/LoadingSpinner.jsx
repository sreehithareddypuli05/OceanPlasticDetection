export default function LoadingSpinner({ text = "Analyzing image..." }) {
  return (
    <div style={{ textAlign: "center" }}>
      <div className="ocean-loader">
        <span />
        <span />
        <span />
        <span />
      </div>
      <p style={{ marginTop: 10, fontSize: 13.5, color: "var(--text-soft)" }}>{text}</p>
    </div>
  );
}
