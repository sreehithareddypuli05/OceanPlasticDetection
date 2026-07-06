export default function CircularProgress({ value = 0, label = "Plastic Detected", size = 110 }) {
  const radius = 45;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.min(Math.max(value, 0), 100) / 100) * circumference;
  const color = label === "Plastic Detected" ? "var(--danger)" : "var(--success)";

  return (
    <div className="circular-progress" style={{ width: size, height: size }}>
      <svg viewBox="0 0 110 110" width={size} height={size}>
        <circle className="circular-progress__bg" cx="55" cy="55" r={radius} />
        <circle
          className="circular-progress__fg"
          cx="55"
          cy="55"
          r={radius}
          stroke={color}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="circular-progress__label">{Math.round(value)}%</div>
    </div>
  );
}
