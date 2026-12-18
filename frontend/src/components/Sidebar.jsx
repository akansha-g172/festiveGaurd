import {
  LayoutDashboard,
  Activity,
  AlertTriangle,
  Settings,
  ShieldCheck,
  Snowflake,
} from "lucide-react";

export default function Sidebar({ activeView, onNavigate, healthy }) {
  const nav = [
    ["overview", LayoutDashboard, "Overview"],
    ["events", Activity, "Events"],
    ["incidents", AlertTriangle, "Incidents"],
  ];
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">
          <Snowflake size={23} />
        </div>
        <div>
          <h2>FestiveGuard</h2>
          <span>Application Reliability</span>
        </div>
      </div>

      <div className="nav-label">MONITORING</div>

      <nav>
        {nav.map(([id, Icon, label]) => (
          <button
            key={id}
            className={`nav-item ${activeView === id ? "active" : ""}`}
            onClick={() => onNavigate(id)}
          >
            <Icon size={19} /> {label}
          </button>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <button
          className={`nav-item ${activeView === "settings" ? "active" : ""}`}
          onClick={() => onNavigate("settings")}
        >
          <Settings size={19} /> Settings
        </button>

        <div className="system-status">
          <ShieldCheck size={19} />
          <div>
            <strong>
              {healthy ? "System Operational" : "Issues Detected"}
            </strong>
            <span>
              Monitoring {healthy ? "active" : "degraded"}
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}