import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle, RefreshCw } from "lucide-react";
import api from "../services/api";

export default function IncidentList() {
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadIncidents = async () => {
    try {
      const response = await api.get("/incidents/");
      setIncidents(response.data);
    } catch (error) {
      console.error("Unable to load incidents:", error);
    } finally {
      setLoading(false);
    }
  };

  const resolveIncident = async (id) => {
    try {
      await api.post(`/incidents/${id}/resolve`);
      await loadIncidents();
    } catch (error) {
      console.error("Unable to resolve incident:", error);
    }
  };

  useEffect(() => {
    loadIncidents();

    const interval = setInterval(loadIncidents, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <section className="panel incidents-panel" id="incidents">
      <div className="panel-heading">
        <div>
          <h3>Incident Management</h3>
          <p>Detected application reliability issues</p>
        </div>

        <button className="refresh-button" onClick={loadIncidents}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {loading ? (
        <p>Loading incidents...</p>
      ) : incidents.length === 0 ? (
        <div className="empty-incidents">
          <CheckCircle size={30} />
          <h4>All systems looking good!</h4>
          <p>No incidents have been detected.</p>
        </div>
      ) : (
        <div className="incident-list">
          {incidents.map((incident) => (
            <div className="incident-item" key={incident.incident_id}>
              <div className="incident-icon">
                <AlertTriangle
                  size={20}
                  color={
                    incident.severity === "critical"
                      ? "#fb7185"
                      : "#fbbf24"
                  }
                />
              </div>

              <div className="incident-info">
                <div className="incident-title">
                  <strong>
                    {incident.incident_type.replaceAll("_", " ")}
                  </strong>

                  <span className={`severity ${incident.severity}`}>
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
              </div>

              {incident.status === "active" && (
                <button
                  className="resolve-button"
                  onClick={() => resolveIncident(incident.incident_id)}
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