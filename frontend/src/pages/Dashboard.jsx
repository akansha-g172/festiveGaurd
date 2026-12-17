import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Clock,
  Gauge,
  Server,
  TrendingUp,
} from "lucide-react";

import Sidebar from "../components/Sidebar";
import MetricCard from "../components/MetricCard";
import ActivityChart from "../components/ActivityChart";
import RecentEvents from "../components/RecentEvents";
import IncidentList from "../components/IncidentList";

import {
  getDashboardSummary,
  getRecentEvents,
} from "../services/api";

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const [summaryData, eventsData] = await Promise.all([
          getDashboardSummary(),
          getRecentEvents(),
        ]);

        setSummary(summaryData);
        setEvents(eventsData);
        setError("");
      } catch {
        setError("Unable to connect to FestiveGuard backend.");
      }
    };

    loadDashboard();

    const interval = setInterval(loadDashboard, 5000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Monitoring / Overview</span>
            <h1>Dashboard</h1>
            <p>Monitor your application's reliability in real time.</p>
          </div>

          <div className="project-tag">
            <span className="online-dot"></span>
            festive-store
          </div>
        </header>

        {error && <div className="error-banner">{error}</div>}

        {!summary ? (
          <div className="loading">Loading monitoring data...</div>
        ) : (
          <>
            <section className="metrics-grid">
              <MetricCard
                title="Total Requests"
                value={summary.total_requests}
                description="All monitored requests"
                icon={Activity}
              />

              <MetricCard
                title="Error Rate"
                value={summary.error_rate}
                suffix="%"
                description={`${summary.failed_requests} failed requests`}
                icon={AlertTriangle}
                status="danger"
              />

              <MetricCard
                title="Avg. Latency"
                value={summary.avg_latency_ms}
                suffix=" ms"
                description="Average response time"
                icon={Clock}
              />

              <MetricCard
                title="Active Incidents"
                value={summary.active_incidents}
                description="Endpoints with recent issues"
                icon={Server}
                status="danger"
              />

              <MetricCard
                title="Slow Requests"
                value={summary.slow_requests}
                description="Requests above 1 second"
                icon={Gauge}
                status="warning"
              />

              <MetricCard
                title="Successful Requests"
                value={summary.total_requests - summary.failed_requests}
                description="Requests below HTTP 400"
                icon={TrendingUp}
              />
            </section>

            <ActivityChart events={events} />

            <RecentEvents events={events} />
            <IncidentList />
          </>
        )}
      </main>
    </div>
  );
}