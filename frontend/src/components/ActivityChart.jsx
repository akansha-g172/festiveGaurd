import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

export default function ActivityChart({ events }) {
  const grouped = {};

  events.forEach((event) => {
    const date = new Date(event.timestamp);
    const label = date.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });

    if (!grouped[label]) {
      grouped[label] = {
        time: label,
        requests: 0,
        errors: 0,
      };
    }

    grouped[label].requests += 1;

    if (event.status_code >= 400) {
      grouped[label].errors += 1;
    }
  });

  const data = Object.values(grouped).reverse();

  return (
    <div className="panel chart-panel">
      <div className="panel-heading">
        <div>
          <h3>Request Activity</h3>
          <p>Recent API traffic and failures</p>
        </div>
        <span className="live-badge">● LIVE DATA</span>
      </div>

      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={data}>
          <defs>
            <linearGradient id="requestFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#818cf8" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#818cf8" stopOpacity={0} />
            </linearGradient>
          </defs>

          <CartesianGrid strokeDasharray="3 3" stroke="#252b3b" />

          <XAxis dataKey="time" stroke="#858da1" />
          <YAxis stroke="#858da1" allowDecimals={false} />

          <Tooltip
            contentStyle={{
              background: "#171d2b",
              border: "1px solid #30394d",
              borderRadius: "10px",
              color: "#fff",
            }}
          />

          <Area
            type="monotone"
            dataKey="requests"
            stroke="#818cf8"
            fill="url(#requestFill)"
            strokeWidth={2}
          />

          <Area
            type="monotone"
            dataKey="errors"
            stroke="#fb7185"
            fill="none"
            strokeWidth={2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}