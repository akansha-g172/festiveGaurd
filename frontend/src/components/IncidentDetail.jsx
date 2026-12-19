import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle,
  Clock3,
  RefreshCw,
  RotateCcw,
  Server,
  ShieldCheck,
  X,
} from "lucide-react";
import {
  getIncident,
  getDiagnostics,
  resolveIncident,
  reopenIncident,
  getReplayPreview,
  executeReplay,
} from "../services/api";

const formatTime = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
};

export default function IncidentDetail({ incidentId, onClose }) {
  const [incident, setIncident] = useState(null);
  const [diagnostics, setDiagnostics] = useState(null);
  const [target, setTarget] = useState("http://127.0.0.1:8001");
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [replaying, setReplaying] = useState(false);

  useEffect(() => {
    getIncident(incidentId).then(setIncident).catch(() => setError("Unable to load incident."));
    getDiagnostics(incidentId).then(setDiagnostics).catch(() => setDiagnostics(null));
  }, [incidentId]);

  const changeStatus = async (action) => {
    try {
      await (action === "resolve" ? resolveIncident : reopenIncident)(incidentId);
      setIncident({
        ...incident,
        status: action === "resolve" ? "resolved" : "active",
      });
      setError("");
    } catch {
      setError("Unable to change incident status.");
    }
  };

  const inspectEvent = async (eventId) => {
    try {
      setPreview(await getReplayPreview(eventId));
      setResult(null);
      setError("");
    } catch {
      setError("Unable to load request details.");
    }
  };

  const replay = async () => {
    if (!preview) return;
    setReplaying(true);
    try {
      setResult(await executeReplay(preview.event_id, target));
      setError("");
    } catch (exception) {
      setError(exception.response?.data?.detail || "Replay failed.");
    } finally {
      setReplaying(false);
    }
  };

  if (!incident) {
    return (
      <div className="investigation-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
        <aside className="investigation-drawer">
          <div className="drawer-loading"><RefreshCw size={22} /><span>Loading incident investigation...</span></div>
        </aside>
      </div>
    );
  }

  const failedEvents = (incident.related_events || []).filter((event) => event.status_code >= 400).slice(0, 20);
  const severity = String(incident.severity || "low").toLowerCase();
  const title = incident.incident_type.replaceAll("_", " ");

  return (
    <div className="investigation-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <aside className="investigation-drawer" role="dialog" aria-modal="true" aria-label="Incident investigation">
        <header className="drawer-header">
          <div className={`drawer-alert-icon drawer-alert-${severity}`}><AlertTriangle size={21} /></div>
          <div className="drawer-heading">
            <span className="drawer-eyebrow">INCIDENT INVESTIGATION</span>
            <h2>{title}</h2>
            <div className="drawer-badges">
              <span className={`drawer-severity drawer-severity-${severity}`}>{incident.severity}</span>
              <span className={`drawer-status drawer-status-${incident.status}`}><i />{incident.status}</span>
              <code>{incident.incident_id}</code>
            </div>
          </div>
          <button className="drawer-close" onClick={onClose} aria-label="Close investigation"><X size={18} /></button>
        </header>

        <div className="drawer-scroll-area">
          {error && <div className="drawer-error">{error}</div>}

          <section className="drawer-summary-grid">
            <article className="drawer-summary-card">
              <Activity size={18} />
              <span>Affected endpoint</span>
              <strong>{incident.endpoint}</strong>
            </article>
            <article className="drawer-summary-card">
              <Server size={18} />
              <span>Affected requests</span>
              <strong>{incident.affected_request_count || incident.occurrence_count}</strong>
            </article>
            <article className="drawer-summary-card">
              <Clock3 size={18} />
              <span>Average latency</span>
              <strong>{Number(incident.average_latency || 0).toFixed(2)} ms</strong>
            </article>
          </section>

          <section className="drawer-insights-grid">
            <article className="drawer-card">
              <div className="drawer-section-title"><ShieldCheck size={16} /><h3>Incident overview</h3></div>
              <div className="drawer-timeline">
                <div><span>First occurrence</span><strong>{formatTime(incident.first_seen)}</strong></div>
                <div><span>Last occurrence</span><strong>{formatTime(incident.last_seen)}</strong></div>
              </div>
              <p className="drawer-description">{incident.description}</p>
            </article>

            <article className="drawer-card drawer-diagnostics">
              <div className="drawer-section-title"><CheckCircle size={16} /><h3>Diagnostic guidance</h3></div>
              {diagnostics ? (
                <>
                  <div className="diagnostic-block">
                    <span>POTENTIAL CAUSE</span>
                    <p>{diagnostics.potential_cause}</p>
                  </div>
                  <div className="diagnostic-block">
                    <span>RECOMMENDED INVESTIGATION</span>
                    <ol>{diagnostics.suggested_investigation.map((step, index) => <li key={index}>{step}</li>)}</ol>
                  </div>
                </>
              ) : <p className="drawer-muted">No diagnostic guidance is available yet.</p>}
            </article>
          </section>

          <section className="drawer-card failed-requests-card">
            <div className="drawer-section-row">
              <div className="drawer-section-title"><AlertTriangle size={16} /><h3>Related failed requests</h3></div>
              <span className="drawer-count">{failedEvents.length} shown</span>
            </div>

            {failedEvents.length ? (
              <div className="drawer-request-table">
                <table>
                  <thead><tr><th>Time</th><th>Method</th><th>Status</th><th>Latency</th><th>Error</th><th /></tr></thead>
                  <tbody>
                    {failedEvents.map((event) => (
                      <tr key={event.event_id}>
                        <td>{formatTime(event.timestamp)}</td>
                        <td><span className="drawer-method">{event.method}</span></td>
                        <td><span className="drawer-http-status">{event.status_code}</span></td>
                        <td>{Number(event.latency_ms).toFixed(2)} ms</td>
                        <td><span className="drawer-error" title={event.error_message || event.error_type || ""}>{event.error_message || event.error_type || "—"}</span></td>
                        <td><button className="drawer-inspect" onClick={() => inspectEvent(event.event_id)}>Inspect</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="drawer-empty"><CheckCircle size={20} /><span>No failed requests are associated with this incident.</span></div>
            )}
          </section>

          {preview && (
            <section className="drawer-card replay-card">
              <div className="drawer-section-row">
                <div className="drawer-section-title"><RotateCcw size={16} /><h3>Request replay</h3></div>
                <span className="drawer-local">LOCAL ONLY</span>
              </div>

              <div className="drawer-request-summary">
                <span className="drawer-method">{preview.method}</span>
                <code>{preview.path}</code>
                <span>Status <strong>{preview.original_status}</strong></span>
                <span>Latency <strong>{Number(preview.original_latency_ms).toFixed(2)} ms</strong></span>
              </div>

              <label className="drawer-target-label" htmlFor="drawer-replay-target">Local development target</label>
              <div className="drawer-replay-controls">
                <input id="drawer-replay-target" value={target} onChange={(event) => setTarget(event.target.value)} />
                <button onClick={replay} disabled={replaying}>{replaying ? "Running..." : "Replay request"}</button>
              </div>

              {result && (
                <div className="drawer-comparison">
                  <div><span>Original</span><strong className={result.original_status >= 400 ? "drawer-status-failed" : "drawer-status-ok"}>{result.original_status}</strong></div>
                  <div><span>Replayed</span><strong className={result.replayed_status >= 400 ? "drawer-status-failed" : "drawer-status-ok"}>{result.replayed_status || "Connection error"}</strong></div>
                  <div><span>Original latency</span><strong>{Number(result.original_latency_ms).toFixed(2)} ms</strong></div>
                  <div><span>Replay latency</span><strong>{Number(result.replayed_latency_ms).toFixed(2)} ms</strong></div>
                </div>
              )}
            </section>
          )}
        </div>

        <footer className="drawer-footer">
          <span>Occurrences <strong>{incident.occurrence_count}</strong></span>
          {incident.status === "active" ? (
            <button className="drawer-resolve" onClick={() => changeStatus("resolve")}><CheckCircle size={16} />Resolve incident</button>
          ) : (
            <button className="drawer-reopen" onClick={() => changeStatus("reopen")}><RotateCcw size={16} />Reopen incident</button>
          )}
        </footer>
      </aside>
    </div>
  );
}
