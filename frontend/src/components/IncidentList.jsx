import { useEffect, useState, useCallback } from "react";
import { AlertTriangle, CheckCircle, RefreshCw } from "lucide-react";
import { getIncidents, resolveIncident } from "../services/api";

export default function IncidentList({ projectId, onSelect }) {
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState("all");
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  const loadIncidents = useCallback(
    async (isManualRefresh = false) => {
      if (isManualRefresh) setRefreshing(true);
      try {
        setIncidents(await getIncidents(status, projectId, isManualRefresh));
        setError("");
      } catch {
        setError("Unable to load incidents.");
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [projectId, status]
  );

  useEffect(() => {
    Promise.resolve().then(loadIncidents);

    const interval = setInterval(loadIncidents, 5000);
    return () => clearInterval(interval);
  }, [loadIncidents]);

  const resolve = async (id) => {
    try {
      await resolveIncident(id);
      await loadIncidents();
    } catch {
      setError("Unable to resolve incident.");
    }
  };

  return (
    <section className="panel incidents-panel">
      <div className="panel-heading">
        <div>
          <h3>Incident Management</h3>
          <p>Detected application reliability issues</p>
        </div>

        <div>
          <select
            className="filter-input"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="all">All</option>
            <option value="active">Active</option>
            <option value="resolved">Resolved</option>
          </select>

          <button
            type="button"
            className="refresh-button"
            onClick={() => loadIncidents(true)}
            disabled={refreshing}
            aria-label="Refresh incidents"
          >
            <RefreshCw
              size={15}
              className={refreshing ? "refresh-spinning" : ""}
            />
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {loading ? (
        <p>Loading incidents...</p>
      ) : incidents.length === 0 ? (
        <div className="empty-incidents">
          <CheckCircle size={30} />
          <h4>All systems looking good!</h4>
          <p>No incidents match this view.</p>
        </div>
      ) : (
        <div className="incident-list">
          {incidents.map((incident) => (
            <div className="incident-item" key={incident.incident_id}>
              <div className="incident-icon">
                <AlertTriangle size={20} />
              </div>

              <button
                className="incident-info incident-open"
                onClick={() => onSelect?.(incident)}
              >
                <div className="incident-title">
                  <strong>
                    {incident.incident_type.replaceAll("_", " ")}
                  </strong>

                  <span className={`severity ${incident.severity.toLowerCase()}`}>
                    {incident.severity}
                  </span>

                  <span className={`incident-status ${incident.status}`}>
                    {incident.status}
                  </span>
                </div>

                <p>{incident.description}</p>

                <small>
                  {incident.endpoint} · {incident.occurrence_count} occurrence(s)
                </small>
              </button>

              {incident.status === "active" && (
                <button
                  className="resolve-button"
                  onClick={() => resolve(incident.incident_id)}
                >
                  Resolve
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}