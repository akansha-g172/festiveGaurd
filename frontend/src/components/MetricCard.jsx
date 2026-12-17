export default function MetricCard({
  title,
  value,
  suffix = "",
  description,
  icon: Icon,
  status = "normal",
}) {
  return (
    <div className="metric-card">
      <div className="metric-top">
        <span>{title}</span>
        <div className={`metric-icon ${status}`}>
          <Icon size={19} />
        </div>
      </div>

      <h2>
        {value}
        {suffix}
      </h2>

      <p>{description}</p>
    </div>
  );
}