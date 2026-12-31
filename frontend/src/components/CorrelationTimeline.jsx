
import { useCallback, useEffect, useState } from 'react'

const API_BASE = 'http://127.0.0.1:8000'

function formatTime(value) {
  if (!value) return 'Unknown time'

  const date = new Date(value)

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString()
}

function CorrelationTimeline() {
  const [investigation, setInvestigation] = useState(null)
  const [incidents, setIncidents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchCorrelationData = useCallback(async () => {
    try {
      setLoading(true)
      setError('')

      const [investigationResponse, incidentsResponse] =
        await Promise.all([
          fetch(`${API_BASE}/investigation/analyze`),
          fetch(`${API_BASE}/incidents`),
        ])

      if (!investigationResponse.ok || !incidentsResponse.ok) {
        throw new Error('Unable to retrieve correlation data.')
      }

      const investigationData = await investigationResponse.json()
      const incidentData = await incidentsResponse.json()

      if (
        !Array.isArray(investigationData.investigation_groups) ||
        !Array.isArray(incidentData.incidents)
      ) {
        throw new Error('Invalid correlation API response.')
      }

      setInvestigation(investigationData)
      setIncidents(incidentData.incidents)
    } catch (err) {
      setError(err.message || 'Failed to load correlation data.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchCorrelationData()
  }, [fetchCorrelationData])

  if (loading) {
    return (
      <section className="correlation-timeline-section">
        <p>Loading correlation timeline...</p>
      </section>
    )
  }

  if (error) {
    return (
      <section className="correlation-timeline-section">
        <p className="incident-error">{error}</p>
        <button onClick={fetchCorrelationData}>Retry</button>
      </section>
    )
  }

  const groups = investigation?.investigation_groups || []

  const incidentMap = new Map(
    incidents.map((incident) => [incident.id, incident])
  )

  return (
    <section className="correlation-timeline-section">
      <div className="correlation-timeline-header">
        <div>
          <span className="section-eyebrow">
            CROSS-SERVICE INTELLIGENCE
          </span>
          <h2>Incident Event Correlation</h2>
          <p>
            Explore related incidents, service dependencies,
            and investigation evidence.
          </p>
        </div>

        <button
          className="refresh-incidents"
          onClick={fetchCorrelationData}
        >
          Refresh Analysis
        </button>
      </div>

      <div className="correlation-summary">
        <div>
          <span>Incidents Analyzed</span>
          <strong>{investigation.total_incidents_analyzed}</strong>
        </div>

        <div>
          <span>Correlation Groups</span>
          <strong>{investigation.correlation_groups_found}</strong>
        </div>

        <div>
          <span>Dependency Evidence</span>
          <strong>{investigation.groups_with_dependency_evidence}</strong>
        </div>

        <div>
          <span>Root Cause Hypotheses</span>
          <strong>{investigation.total_root_cause_hypotheses}</strong>
        </div>
      </div>

      {groups.length === 0 ? (
        <div className="correlation-empty">
          No correlated incident groups were found.
        </div>
      ) : (
        groups.map((group, groupIndex) => {
          const groupIncidents = group.incident_ids
            .map((id) => incidentMap.get(id))
            .filter(Boolean)
            .sort(
              (a, b) =>
                new Date(a.detected_at) -
                new Date(b.detected_at)
            )

          return (
            <article
              className="correlation-timeline-card"
              key={groupIndex}
            >
              <div className="correlation-group-heading">
                <div>
                  <span className="section-eyebrow">
                    CORRELATION GROUP {groupIndex + 1}
                  </span>
                  <h3>Related Service Events</h3>
                </div>

                <span className="correlation-event-count">
                  {groupIncidents.length} events
                </span>
              </div>

              <div className="correlation-group-metadata">
                <div>
                  <span>Incident IDs</span>
                  <strong>{group.incident_ids.join(', ')}</strong>
                </div>

                <div>
                  <span>Temporal Correlation Score</span>
                  <strong>
                    {group.temporal_correlation_score}
                  </strong>
                </div>
              </div>

              <div className="event-sequence">
                <h4>Chronological Event Sequence</h4>

                {groupIncidents.length === 0 ? (
                  <p>No matching incident records found.</p>
                ) : (
                  <div className="event-sequence-list">
                    {groupIncidents.map((incident, index) => (
                      <div
                        className="sequence-event"
                        key={incident.id}
                      >
                        <div className="sequence-track">
                          <span className="sequence-dot" />
                          {index !== groupIncidents.length - 1 && (
                            <span className="sequence-line" />
                          )}
                        </div>

                        <div className="sequence-event-content">
                          <div className="sequence-event-top">
                            <span>
                              INCIDENT #{incident.id}
                            </span>

                            <span
                              className={`severity-badge ${incident.severity.toLowerCase()}`}
                            >
                              {incident.severity}
                            </span>
                          </div>

                          <h4>{incident.title}</h4>

                          <p>{incident.service}</p>

                          <div className="sequence-event-bottom">
                            <span>
                              {formatTime(incident.detected_at)}
                            </span>
                            <span>{incident.anomaly_type}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="correlation-dependency-evidence">
                <h4>Service Dependency Evidence</h4>

                {!group.dependency_evidence?.length ? (
                  <p>No dependency evidence found.</p>
                ) : (
                  group.dependency_evidence.map((evidence, index) => (
                    <div
                      className="dependency-evidence-item"
                      key={index}
                    >
                      <strong>{evidence.service}</strong>
                      <span>depends on</span>
                      <strong>{evidence.depends_on}</strong>
                      <span className="dependency-type">
                        {evidence.relationship}
                      </span>
                    </div>
                  ))
                )}
              </div>

              <div className="correlation-hypotheses">
                <h4>Root Cause Hypotheses</h4>

                {!group.root_cause_hypotheses?.length ? (
                  <p>No root-cause hypotheses found.</p>
                ) : (
                  group.root_cause_hypotheses.map(
                    (hypothesis, index) => (
                      <div
                        className="correlation-hypothesis"
                        key={index}
                      >
                        <div className="hypothesis-service-flow">
                          <div>
                            <span>Potential Cause</span>
                            <strong>
                              {hypothesis.candidate_service}
                            </strong>
                            <small>
                              Incident #{hypothesis.candidate_incident_id}
                            </small>
                          </div>

                          <span className="relationship-arrow">
                            →
                          </span>

                          <div>
                            <span>Potentially Affected</span>
                            <strong>
                              {hypothesis.affected_service}
                            </strong>
                            <small>
                              Incident #{hypothesis.affected_incident_id}
                            </small>
                          </div>
                        </div>

                        <div className="hypothesis-evidence-metadata">
                          <div>
                            <span>Heuristic Score</span>
                            <strong>
                              {hypothesis.candidate_score}
                            </strong>
                          </div>

                          <div>
                            <span>Time Difference</span>
                            <strong>
                              {hypothesis.time_difference_minutes} minutes
                            </strong>
                          </div>

                          <div>
                            <span>Dependency</span>
                            <strong>
                              {hypothesis.dependency_type}
                            </strong>
                          </div>
                        </div>

                        <h5>Supporting Evidence</h5>
                        <ul>
                          {hypothesis.supporting_evidence?.map(
                            (item, evidenceIndex) => (
                              <li key={evidenceIndex}>{item}</li>
                            )
                          )}
                        </ul>
                      </div>
                    )
                  )
                )}
              </div>
            </article>
          )
        })
      )}

      <p className="correlation-disclaimer">
        Correlation and dependency evidence identify potential
        relationships, not proven causation. Root-cause hypotheses
        require human verification.
      </p>
    </section>
  )
}

export default CorrelationTimeline
