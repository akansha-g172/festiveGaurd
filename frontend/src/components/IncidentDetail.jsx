import { useEffect, useState } from "react";
import { getIncident, getDiagnostics, resolveIncident, reopenIncident, getReplayPreview, executeReplay } from "../services/api";

export default function IncidentDetail({ incidentId, onClose }) {
  const [incident, setIncident] = useState(null);
  const [diagnostics, setDiagnostics] = useState(null);
  const [target, setTarget] = useState("http://127.0.0.1:8001");
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getIncident(incidentId).then(setIncident).catch(() => setError("Unable to load incident."));
    getDiagnostics(incidentId).then(setDiagnostics).catch(() => setDiagnostics(null));
  }, [incidentId]);

  const changeStatus = async (action) => {
    try { await (action === "resolve" ? resolveIncident : reopenIncident)(incidentId); setIncident({ ...incident, status: action === "resolve" ? "resolved" : "active" }); }
    catch { setError("Unable to change incident status."); }
  };

  const inspectEvent = async (eventId) => {
    try { setPreview(await getReplayPreview(eventId)); setResult(null); setError(""); } catch { setError("Unable to load request details."); }
  };

  const replay = async () => {
    if (!preview) return;
    try { setResult(await executeReplay(preview.event_id, target)); setError(""); } catch (e) { setError(e.response?.data?.detail || "Replay failed."); }
  };

  if (!incident) return <div className="modal-backdrop"><div className="modal-panel"><p>Loading incident...</p></div></div>;
  return (
    <div className="modal-backdrop">
      <div className="modal-panel">
        <div className="panel-heading"><div><h3>Incident Investigation</h3><p>{incident.incident_id}</p></div><button className="refresh-button" onClick={onClose}>Close</button></div>
        {error && <div className="error-banner">{error}</div>}
        <section className="investigation-grid">
          <div><h4>Overview</h4><p><strong>{incident.incident_type.replaceAll("_", " ")}</strong></p><p>Endpoint: {incident.endpoint}</p><p>Severity: {incident.severity}</p><p>Status: {incident.status}</p><p>Occurrences: {incident.occurrence_count}</p><p>Affected requests: {incident.affected_request_count || incident.occurrence_count}</p><p>Average latency: {Number(incident.average_latency || 0).toFixed(2)} ms</p><p>First: {incident.first_seen}</p><p>Last: {incident.last_seen}</p></div>
          <div><h4>Observed Facts</h4><p>{incident.description}</p>{diagnostics && <><h4>Potential Cause</h4><p>{diagnostics.potential_cause}</p><h4>Recommended Investigation</h4><ol>{diagnostics.suggested_investigation.map((step, i) => <li key={i}>{step}</li>)}</ol></>}</div>
        </section>
        <h4>Related Failed Requests</h4>
        <div className="table-wrapper"><table><thead><tr><th>Time</th><th>Method</th><th>Status</th><th>Latency</th><th>Error</th><th>Action</th></tr></thead><tbody>{incident.related_events.filter(e => e.status_code >= 400).slice(0, 20).map(e => <tr key={e.event_id}><td>{e.timestamp}</td><td>{e.method}</td><td>{e.status_code}</td><td>{e.latency_ms} ms</td><td>{e.error_message || e.error_type || "—"}</td><td><button className="refresh-button" onClick={() => inspectEvent(e.event_id)}>Inspect / Replay</button></td></tr>)}</tbody></table></div>
        {preview && <section className="replay-panel"><h4>Request Replay</h4><pre>{JSON.stringify(preview, null, 2)}</pre><label>Local development target</label><input value={target} onChange={e => setTarget(e.target.value)} /><button className="resolve-button" onClick={replay}>Replay safely</button>{result && <pre>{JSON.stringify(result, null, 2)}</pre>}</section>}
        <div className="detail-actions">{incident.status === "active" ? <button className="resolve-button" onClick={() => changeStatus("resolve")}>Resolve Incident</button> : <button className="refresh-button" onClick={() => changeStatus("reopen")}>Reopen Incident</button>}</div>
      </div>
    </div>
  );
}
