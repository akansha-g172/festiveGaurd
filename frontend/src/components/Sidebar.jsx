import {
  LayoutDashboard,
  Activity,
  AlertTriangle,
  Settings,
  ShieldCheck,
  Snowflake,
} from "lucide-react";

export default function Sidebar() {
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
        <a className="nav-item active" href="#">
          <LayoutDashboard size={19} />
          Overview
        </a>

        <a className="nav-item" href="#">
          <Activity size={19} />
          Events
        </a>

        <a className="nav-item" href="#">
          <AlertTriangle size={19} />
          Incidents
        </a>
      </nav>

      <div className="sidebar-bottom">
        <a className="nav-item" href="#">
          <Settings size={19} />
          Settings
        </a>

        <div className="system-status">
          <ShieldCheck size={19} />
          <div>
            <strong>System Operational</strong>
            <span>Monitoring active</span>
          </div>
        </div>
      </div>
    </aside>
  );
}