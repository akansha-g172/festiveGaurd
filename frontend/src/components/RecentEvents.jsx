export default function RecentEvents({ events }) {
  return (
    <div className="panel events-panel">
      <div className="panel-heading">
        <div>
          <h3>Recent Events</h3>
          <p>Latest monitored API requests</p>
        </div>
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>ENDPOINT</th>
              <th>METHOD</th>
              <th>STATUS</th>
              <th>LATENCY</th>
              <th>ERROR</th>
            </tr>
          </thead>

          <tbody>
            {events.map((event) => (
              <tr key={event.event_id}>
                <td className="endpoint">{event.endpoint}</td>
                <td>{event.method}</td>
                <td>
                  <span
                    className={`status ${
                      event.status_code >= 400 ? "failed" : "success"
                    }`}
                  >
                    {event.status_code}
                  </span>
                </td>
                <td>{event.latency_ms.toFixed(2)} ms</td>
                <td>{event.error_type || "—"}</td>
              </tr>
            ))}

            {events.length === 0 && (
              <tr>
                <td colSpan="5">No monitoring events yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}