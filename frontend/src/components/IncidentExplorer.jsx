
import { useCallback, useEffect, useMemo, useState } from 'react'

const API_BASE = 'http://127.0.0.1:8000'

function formatDate(value) {
  if (!value) return 'Unknown time'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return date.toLocaleString()
}

function IncidentExplorer() {
  const [incidents, setIncidents] = useState([])
  const [selectedIncident, setSelectedIncident] = useState(null)

  const [search, setSearch] = useState('')
  const [severityFilter, setSeverityFilter] = useState('ALL')
  const [statusFilter, setStatusFilter] = useState('ALL')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [updating, setUpdating] = useState(false)

  const fetchIncidents = useCallback(async () => {
    try {
      setLoading(true)
      setError('')

      const response = await fetch(`${API_BASE}/incidents`)

      if (!response.ok) {
        throw new Error('Unable to retrieve incidents.')
      }

      const data = await response.json()

if (!Array.isArray(data.incidents)) {
  throw new Error('Invalid incident API response format.')
}

const sorted = [...data.incidents].sort(
  (a, b) =>
    new Date(b.detected_at).getTime() -
    new Date(a.detected_at).getTime()
)
      setIncidents(sorted)

      setSelectedIncident((current) => {
        if (!current) return sorted[0] || null

        return sorted.find((item) => item.id === current.id) || sorted[0] || null
      })
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchIncidents()
  }, [fetchIncidents])

  const filteredIncidents = useMemo(() => {
    const query = search.trim().toLowerCase()

    return incidents.filter((incident) => {
      const matchesSearch =
        !query ||
        incident.service?.toLowerCase().includes(query) ||
        incident.title?.toLowerCase().includes(query) ||
        incident.description?.toLowerCase().includes(query) ||
        String(incident.id).includes(query)

      const matchesSeverity =
        severityFilter === 'ALL' ||
        incident.severity === severityFilter

      const matchesStatus =
        statusFilter === 'ALL' ||
        incident.status === statusFilter

      return matchesSearch && matchesSeverity && matchesStatus
    })
  }, [incidents, search, severityFilter, statusFilter])

  async function updateStatus() {
    if (!selectedIncident || updating) return

    const nextStatus = {
      OPEN: 'INVESTIGATING',
      INVESTIGATING: 'RESOLVED',
      RESOLVED: 'OPEN',
    }[selectedIncident.status]

    if (!nextStatus) return

    try {
      setUpdating(true)
      setError('')

      const response = await fetch(
        `${API_BASE}/incidents/${selectedIncident.id}/status`,
        {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ status: nextStatus }),
        }
      )

      if (!response.ok) {
        const message = await response.text()
        throw new Error(message || 'Status update failed.')
      }

      await fetchIncidents()
    } catch (err) {
      setError(err.message || 'Unable to update incident.')
    } finally {
      setUpdating(false)
    }
  }

  const nextAction = {
    OPEN: 'Start Investigation',
    INVESTIGATING: 'Mark as Resolved',
    RESOLVED: 'Reopen Incident',
  }

  return (
    <section className="incident-explorer">
      <div className="explorer-header">
        <div>
          <span className="section-eyebrow">EVENT INTELLIGENCE</span>
          <h2>Incident Timeline & Explorer</h2>
          <p>
            Explore detected incidents, inspect event evidence,
            and manage incident lifecycle.
          </p>
        </div>

        <button
          className="refresh-incidents"
          onClick={fetchIncidents}
          disabled={loading}
        >
          {loading ? 'Loading...' : 'Refresh'}
        </button>
      </div>

      <div className="incident-stats">
        <div className="incident-stat">
          <span>Total Incidents</span>
          <strong>{incidents.length}</strong>
        </div>

        <div className="incident-stat">
          <span>Open</span>
          <strong>
            {incidents.filter((i) => i.status === 'OPEN').length}
          </strong>
        </div>

        <div className="incident-stat">
          <span>Investigating</span>
          <strong>
            {incidents.filter((i) => i.status === 'INVESTIGATING').length}
          </strong>
        </div>

        <div className="incident-stat">
          <span>Resolved</span>
          <strong>
            {incidents.filter((i) => i.status === 'RESOLVED').length}
          </strong>
        </div>
      </div>

      {error && <div className="incident-error">{error}</div>}

      <div className="incident-filters">
        <input
          type="text"
          placeholder="Search service, incident, or ID..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />

        <select
          value={severityFilter}
          onChange={(event) => setSeverityFilter(event.target.value)}
        >
          <option value="ALL">All Severities</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
        </select>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          <option value="ALL">All Statuses</option>
          <option value="OPEN">Open</option>
          <option value="INVESTIGATING">Investigating</option>
          <option value="RESOLVED">Resolved</option>
        </select>
      </div>

      {loading ? (
        <p className="incident-message">Loading incident data...</p>
      ) : (
        <div className="incident-explorer-layout">
          <div className="incident-timeline-panel">
            <div className="timeline-heading">
              <h3>Event Timeline</h3>
              <span>{filteredIncidents.length} events</span>
            </div>

            {filteredIncidents.length === 0 ? (
              <p className="incident-message">
                No incidents match your filters.
              </p>
            ) : (
              <div className="incident-timeline">
                {filteredIncidents.map((incident) => (
                  <button
                    key={incident.id}
                    className={`timeline-item ${
                      selectedIncident?.id === incident.id
                        ? 'selected'
                        : ''
                    }`}
                    onClick={() => setSelectedIncident(incident)}
                  >
                    <span className="timeline-marker" />

                    <div className="timeline-content">
                      <div className="timeline-item-top">
                        <span className="incident-id">
                          INC-{String(incident.id).padStart(4, '0')}
                        </span>

                        <span
                          className={`severity-badge ${incident.severity?.toLowerCase()}`}
                        >
                          {incident.severity}
                        </span>
                      </div>

                      <strong>{incident.title}</strong>

                      <span className="timeline-service">
                        {incident.service}
                      </span>

                      <div className="timeline-item-bottom">
                        <span>{formatDate(incident.detected_at)}</span>
                        <span className={`status-text ${incident.status?.toLowerCase()}`}>
                          {incident.status}
                        </span>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="incident-details-panel">
            {!selectedIncident ? (
              <div className="incident-empty-details">
                <h3>No Incident Selected</h3>
                <p>Select an event from the timeline to inspect it.</p>
              </div>
            ) : (
              <>
                <div className="detail-panel-heading">
                  <div>
                    <span className="section-eyebrow">
                      INCIDENT #{selectedIncident.id}
                    </span>
                    <h3>{selectedIncident.title}</h3>
                  </div>

                  <span
                    className={`severity-badge ${selectedIncident.severity?.toLowerCase()}`}
                  >
                    {selectedIncident.severity}
                  </span>
                </div>

                <div className="incident-detail-group">
                  <span>Service</span>
                  <strong>{selectedIncident.service}</strong>
                </div>

                <div className="incident-detail-group">
                  <span>Anomaly Type</span>
                  <strong>{selectedIncident.anomaly_type}</strong>
                </div>

                <div className="incident-detail-group">
                  <span>Detected At</span>
                  <strong>{formatDate(selectedIncident.detected_at)}</strong>
                </div>

                <div className="incident-detail-group">
                  <span>Description</span>
                  <p>
                    {selectedIncident.description || 'No description available.'}
                  </p>
                </div>

                <div className="measurement-grid">
                  <div>
                    <span>Observed Value</span>
                    <strong>{selectedIncident.observed_value ?? 'N/A'}</strong>
                  </div>

                  <div>
                    <span>Baseline Value</span>
                    <strong>{selectedIncident.baseline_value ?? 'N/A'}</strong>
                  </div>

                  <div>
                    <span>Z-Score</span>
                    <strong>{selectedIncident.z_score ?? 'N/A'}</strong>
                  </div>
                </div>

                <div className="incident-lifecycle">
                  <span>Current Status</span>
                  <strong className={`status-text ${selectedIncident.status?.toLowerCase()}`}>
                    {selectedIncident.status}
                  </strong>

                  <button
                    onClick={updateStatus}
                    disabled={updating}
                  >
                    {updating
                      ? 'Updating...'
                      : nextAction[selectedIncident.status] || 'Unavailable'}
                  </button>

                  <p>
                    Status transitions follow the backend lifecycle rules.
                  </p>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

export default IncidentExplorer
