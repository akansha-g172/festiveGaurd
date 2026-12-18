import { useEffect, useState } from "react";
import { Activity, AlertTriangle, Clock, Gauge, Server, TrendingUp } from "lucide-react";

import Sidebar from "../components/Sidebar";
import MetricCard from "../components/MetricCard";
import ActivityChart from "../components/ActivityChart";
import RecentEvents from "../components/RecentEvents";
import IncidentList from "../components/IncidentList";
import IncidentDetail from "../components/IncidentDetail";
import { getDashboardSummary, getRecentEvents, getProjects, getEvents } from "../services/api";

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [events, setEvents] = useState([]);
  const [projects, setProjects] = useState([]);
  const [projectId, setProjectId] = useState("festive-store");
  const [activeView, setActiveView] = useState("overview");
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getProjects().then(setProjects).catch(() => setProjects([]));
  }, []);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const [summaryData, eventsData] = await Promise.all([
          getDashboardSummary(projectId), getRecentEvents(projectId),
        ]);
        if (!active) return;
        setSummary(summaryData); setEvents(eventsData); setError("");
      } catch {
        if (active) setError("Unable to connect to FestiveGuard backend.");
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    const interval = setInterval(load, 5000);
    return () => { active = false; clearInterval(interval); };
  }, [projectId]);

  const title = { overview: "Dashboard", events: "Events Explorer", incidents: "Incidents", settings: "Settings" }[activeView];

  return (
    <div className="app-layout">
      <Sidebar activeView={activeView} onNavigate={(view) => { setActiveView(view); setSelectedIncident(null); }} healthy={summary?.application_health !== "critical"} />
      <main className="main-content">
        <header className="topbar">
          <div><span className="breadcrumb">Monitoring / {title}</span><h1>{title}</h1><p>Monitor your application's reliability in real time.</p></div>
          <select className="project-tag" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
            {projects.length ? projects.map(p => <option key={p.project_id} value={p.project_id}>{p.project_name}</option>) : <option value="festive-store">Festive Store</option>}
          </select>
        </header>
        {error && <div className="error-banner">{error}</div>}
        {loading && !summary ? <div className="loading">Loading monitoring data...</div> : null}

        {activeView === "overview" && summary && (
          <>
            <section className="metrics-grid">
              <MetricCard title="Total Requests" value={summary.total_requests} description="All monitored requests" icon={Activity} />
              <MetricCard title="Failed Requests" value={summary.failed_requests} description={`${summary.error_rate}% error rate`} icon={AlertTriangle} status="danger" />
              <MetricCard title="Avg. Latency" value={summary.avg_latency_ms} suffix=" ms" description="Average response time" icon={Clock} />
              <MetricCard title="Active Incidents" value={summary.active_incidents} description="Endpoints with recent issues" icon={Server} status="danger" />
              <MetricCard title="Slowest Max" value={summary.slowest_endpoints?.[0]?.max_latency_ms || 0} suffix=" ms" description={summary.slowest_endpoints?.[0]?.endpoint || "No endpoint data"} icon={Gauge} status="warning" />
              <MetricCard title="Successful Requests" value={summary.successful_requests} description="Requests below HTTP 400" icon={TrendingUp} />
            </section>
            <ActivityChart events={events} />
            <RecentEvents events={events} onEventClick={() => setSelectedIncident(null)} />
            <IncidentList projectId={projectId} onSelect={setSelectedIncident} />
          </>
        )}

        {activeView === "events" && <EventsView projectId={projectId} />}
        {activeView === "incidents" && <IncidentsView projectId={projectId} onSelect={setSelectedIncident} />}
        {activeView === "settings" && <SettingsView />}
        {selectedIncident && <IncidentDetail incidentId={selectedIncident.incident_id} onClose={() => setSelectedIncident(null)} />}
      </main>
    </div>
  );
}

function EventsView({ projectId }) {
  const [events, setEvents] = useState([]); const [endpoint, setEndpoint] = useState("");
  useEffect(() => {
    const load = () => getEvents({ project_id: projectId, ...(endpoint ? { endpoint } : {}), limit: 200 }).then(setEvents).catch(() => setEvents([]));
    load(); const interval = setInterval(load, 5000); return () => clearInterval(interval);
  }, [projectId, endpoint]);
  return <div className="panel"><div className="panel-heading"><div><h3>Events Explorer</h3><p>Filter stored monitoring events</p></div><input className="filter-input" placeholder="Endpoint, e.g. /products" value={endpoint} onChange={e => setEndpoint(e.target.value)} /></div><RecentEvents events={events} /></div>;
}

function IncidentsView({ projectId, onSelect }) {
  return <IncidentList projectId={projectId} onSelect={onSelect} />;
}

function SettingsView() {
  return <div className="panel"><h3>Monitoring Settings</h3><p>Configure thresholds through backend environment variables:</p><div className="settings-list"><code>FESTIVEGUARD_TRAFFIC_WINDOW_SECONDS</code><code>FESTIVEGUARD_TRAFFIC_SPIKE_THRESHOLD</code><code>FESTIVEGUARD_ERROR_RATE_THRESHOLD</code><code>FESTIVEGUARD_ERROR_MIN_REQUESTS</code><code>FESTIVEGUARD_LATENCY_THRESHOLD_MS</code></div></div>;
}