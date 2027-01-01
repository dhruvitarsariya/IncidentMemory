
import { useCallback, useEffect, useRef, useState } from 'react'
import DependencyGraph from './components/DependencyGraph'
import IncidentExplorer from './components/IncidentExplorer'
import CorrelationTimeline from './components/CorrelationTimeline'
import './App.css'
import { apiFetch, getSession, logout } from './api'
import Login from './components/Login'


function App() {
  const [authLoading, setAuthLoading] = useState(true)
  const [authenticated, setAuthenticated] = useState(false)
  const [authError, setAuthError] = useState('')

  const [graph, setGraph] = useState(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const [dependencies, setDependencies] = useState([])
  const [impact, setImpact] = useState([])
  const [impactLoading, setImpactLoading] = useState(false)
  const [impactError, setImpactError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [backendConnected, setBackendConnected] = useState(false)
  const [investigation, setInvestigation] = useState(null)
const [investigationLoading, setInvestigationLoading] = useState(true)
const [investigationError, setInvestigationError] = useState(null)
const serviceRequestId = useRef(0)
  // Restore the existing login session when the app loads.
  useEffect(() => {
    let active = true

    async function checkSession() {
      try {
        await getSession()

        if (active) {
          setAuthenticated(true)
          setAuthError('')
        }
      } catch {
        if (active) {
          setAuthenticated(false)
        }
      } finally {
        if (active) {
          setAuthLoading(false)
        }
      }
    }

    checkSession()

    return () => {
      active = false
    }
  }, [])

  // Load infrastructure graph.
  useEffect(() => {
    async function fetchGraph() {
      try {
        setLoading(true)
        setError(null)

        const response = await apiFetch(`/dependencies/graph`)

        if (!response.ok) {
          throw new Error(`API request failed: ${response.status}`)
        }

        const data = await response.json()

if (!data.graph) {
  throw new Error('Graph data is missing from the API response')
}

setGraph(data.graph)
setBackendConnected(true)
     } catch (err) {
  setBackendConnected(false)
  setError(err.message)
} finally {
        setLoading(false)
      }
    }

      if (authenticated) {
      fetchGraph()
    }
  }, [authenticated])
  // Load incident correlation and root-cause investigation.
const fetchRootCauseInvestigation = useCallback(async () => {
  try {
    setInvestigationLoading(true)
    setInvestigationError(null)

    const response = await apiFetch(`/investigation/analyze`
    )

    if (!response.ok) {
      throw new Error(
        `Investigation API failed: ${response.status}`
      )
    }

    const data = await response.json()

    setInvestigation(data)
  } catch (err) {
    setInvestigationError(err.message)
  } finally {
    setInvestigationLoading(false)
  }
}, [])

useEffect(() => {
  if (authenticated) {
    fetchRootCauseInvestigation()
  }
}, [authenticated, fetchRootCauseInvestigation])

  // Load dependency and impact information for the selected service.
  const fetchServiceInvestigation = useCallback(async (serviceName) => {
    if (!authenticated) return
    if (!serviceName) return

    // Give this request a unique ID.
    const requestId = ++serviceRequestId.current

    try {
      setImpactLoading(true)
      setImpactError(null)
      setDependencies([])
      setImpact([])

      const [dependencyResponse, impactResponse] = await Promise.all([
        apiFetch(`/dependencies/`),
        apiFetch(`/services/${encodeURIComponent(serviceName)}/impact`
        ),
      ])

      if (!dependencyResponse.ok) {
        throw new Error(
          `Dependency API failed: ${dependencyResponse.status}`
        )
      }

      if (!impactResponse.ok) {
        throw new Error(
          `Impact API failed: ${impactResponse.status}`
        )
      }

      const dependencyData = await dependencyResponse.json()
      const impactData = await impactResponse.json()

      // Ignore results from an older request.
      if (requestId !== serviceRequestId.current) return

      setDependencies(dependencyData.dependencies || [])
      setImpact(impactData.impacted_services || [])

    } catch (err) {
      // Only the latest request can update the error.
      if (requestId === serviceRequestId.current) {
        setImpactError(err.message)
      }
    } finally {
      // Only the latest request can stop the loading indicator.
      if (requestId === serviceRequestId.current) {
        setImpactLoading(false)
      }
    }
  }, [authenticated])


  const handleNodeSelect = useCallback((node) => {
    setSelectedNode(node)
    fetchServiceInvestigation(node.id)
  }, [fetchServiceInvestigation])
    async function handleLogout() {
    try {
      await logout()
      setAuthenticated(false)
      setAuthError('')
    } catch (err) {
      setAuthError(err.message || 'Logout failed.')
    }
  }

  function handleLoginSuccess() {
    setAuthenticated(true)
    setAuthError('')
  }
  const directDependencies = selectedNode
    ? dependencies.filter(
        (item) => item.service === selectedNode.id
      )
    : []

  const directImpacts = impact.filter(
    (item) => item.impact_type === 'DIRECT'
  )

  const indirectImpacts = impact.filter(
    (item) => item.impact_type === 'INDIRECT'
  )
    if (authLoading) {
    return (
      <main className="app">
        <div className="message-panel">
          Checking authentication...
        </div>
      </main>
    )
  }

  if (!authenticated) {
    return <Login onLogin={handleLoginSuccess} />
  }
  return (
    <main className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">IM</div>
          <div>
            <h1>IncidentMemory</h1>
            <p>Incident Intelligence Platform</p>
          </div>
        </div>

        <div className="header-actions">
  <div className={`connection-status ${backendConnected ? 'connected' : 'disconnected'}`}>
    <span className="status-dot"></span>
    {backendConnected ? 'Backend Connected' : 'Backend Disconnected'}
  </div>

  <button
    className="logout-button"
    onClick={handleLogout}
  >
    Logout
  </button>
</div>
      </header>

      <section className="dashboard">
        <div className="page-heading">
          <div>
            <p className="eyebrow">INFRASTRUCTURE INTELLIGENCE</p>
            <h2>Service Dependency Graph</h2>
            <p className="subtitle">
              Explore service relationships and infrastructure dependencies.
            </p>
          </div>

          <div className="api-label">LIVE API DATA</div>
        </div>

        {loading && (
          <div className="message-panel">
            Loading dependency graph...
          </div>
        )}

        {error && (
          <div className="error-panel">
            <h3>Unable to load dependency graph</h3>
            <p>{error}</p>
            <p>
              Check that the FastAPI backend is running on port 8000.
            </p>
          </div>
        )}

        {graph && !loading && (
          <>
            <section className="stats-grid">
              <div className="stat-card">
                <span>Total Services</span>
                <strong>{graph.total_nodes}</strong>
              </div>

              <div className="stat-card">
                <span>Total Dependencies</span>
                <strong>{graph.total_edges}</strong>
              </div>

              <div className="stat-card">
                <span>Selected Service</span>
                <strong className="selected-stat">
                  {selectedNode ? '1' : '0'}
                </strong>
              </div>
            </section>

            <section className="workspace">
              <div className="graph-panel">
                <div className="panel-heading">
                  <div>
                    <h3>Infrastructure Map</h3>
                    <p>Click a node to investigate its dependencies and impact.</p>
                  </div>

                  <span className={`live-label ${backendConnected ? 'connected' : 'disconnected'}`}>
  {backendConnected ? 'Connected' : 'Disconnected'}
</span>
                </div>

                <DependencyGraph
                  graph={graph}
                  onNodeSelect={handleNodeSelect}
                />

                <div className="graph-legend">
                  <span>
                    <i className="legend-node"></i>
                    Service
                  </span>
                  <span>
                    <i className="legend-arrow">→</i>
                    Depends on
                  </span>
                </div>
              </div>

              <aside className="details-panel">
                <h3>Service Investigation</h3>

                {!selectedNode && (
                  <div className="empty-selection">
                    <div className="empty-icon">◎</div>
                    <p>No service selected</p>
                    <span>
                      Select a node in the graph to investigate its
                      dependency relationships and potential impact.
                    </span>
                  </div>
                )}

                {selectedNode && (
                  <>
                    <p className="detail-label">SELECTED SERVICE</p>
                    <h4>{selectedNode.label}</h4>

                    <p className="detail-description">
                      Dependency-based investigation for this service.
                    </p>

                    <div className="detail-divider"></div>

                    <p className="detail-label">SERVICE IDENTIFIER</p>
                    <code>{selectedNode.id}</code>

                    <div className="detail-divider"></div>

                    <div className="investigation-heading">
                      <h4>Direct Dependencies</h4>
                      <span className="count-label">
                        {directDependencies.length}
                      </span>
                    </div>

                    {directDependencies.length > 0 ? (
                      <ul className="investigation-list">
                        {directDependencies.map((item, index) => (
                          <li key={`${item.service}-${item.depends_on}-${index}`}>
                            <span className="list-dot"></span>
                            <span>{item.depends_on}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="no-data">
                        No direct dependencies recorded.
                      </p>
                    )}

                    <div className="detail-divider"></div>

                    <div className="investigation-heading">
                      <h4>Potential Impact</h4>
                      <span className="count-label">{impact.length}</span>
                    </div>

                    {impactLoading && (
                      <p className="no-data">
                        Analyzing dependency impact...
                      </p>
                    )}

                    {impactError && (
                      <div className="inline-error">
                        <p>{impactError}</p>
                        <button
                          type="button"
                          onClick={() =>
                            fetchServiceInvestigation(selectedNode.id)
                          }
                        >
                          Retry analysis
                        </button>
                      </div>
                    )}

                    {!impactLoading && !impactError && (
                      <>
                        <div className="impact-summary">
                          <div>
                            <span className="impact-number direct-number">
                              {directImpacts.length}
                            </span>
                            <span>Direct</span>
                          </div>

                          <div>
                            <span className="impact-number indirect-number">
                              {indirectImpacts.length}
                            </span>
                            <span>Indirect</span>
                          </div>
                        </div>

                        {impact.length === 0 ? (
                          <p className="no-data">
                            No potentially impacted services found.
                          </p>
                        ) : (
                          <ul className="impact-list">
                            {impact.map((item, index) => (
                              <li
                                key={`${item.service}-${index}`}
                                className="impact-item"
                              >
                                <div className="impact-item-heading">
                                  <strong>{item.service}</strong>
                                  <span
                                    className={
                                      item.impact_type === 'DIRECT'
                                        ? 'impact-badge direct-badge'
                                        : 'impact-badge indirect-badge'
                                    }
                                  >
                                    {item.impact_type}
                                  </span>
                                </div>

                                <p className="path-label">
                                  Dependency path
                                </p>

                                <div className="dependency-path">
                                  {(item.dependency_path || []).map(
                                    (service, pathIndex) => (
                                      <span key={`${service}-${pathIndex}`}>
                                        {pathIndex > 0 && (
                                          <span className="path-arrow"> → </span>
                                        )}
                                        {service}
                                      </span>
                                    )
                                  )}
                                </div>
                              </li>
                            ))}
                          </ul>
                        )}
                      </>
                    )}

                    <p className="impact-disclaimer">
                      Impact results are based on configured dependencies.
                      They indicate potential impact, not confirmed outages
                      or proven causation.
                    </p>

                    <button
                      className="refresh-button"
                      type="button"
                      disabled={impactLoading}
                      onClick={() =>
                        fetchServiceInvestigation(selectedNode.id)
                      }
                    >
                      {impactLoading ? 'Analyzing...' : 'Refresh Investigation'}
                    </button>
                  </>
                )}
              </aside>
            </section>
            <section className="root-cause-section">
  <div className="root-cause-header">
    <div>
      <p className="eyebrow">INCIDENT INTELLIGENCE</p>
      <h2>Root Cause Investigation</h2>
      <p className="subtitle">
        Correlate incidents, examine evidence and investigate possible causes.
      </p>
    </div>

    <button
      className="refresh-button"
      type="button"
      disabled={investigationLoading}
      onClick={fetchRootCauseInvestigation}
    >
      {investigationLoading ? 'Analyzing...' : 'Refresh Investigation'}
    </button>
  </div>

  {investigationLoading && (
    <div className="message-panel">
      Analyzing incidents and evaluating root-cause hypotheses...
    </div>
  )}

  {investigationError && (
    <div className="error-panel">
      <h3>Investigation unavailable</h3>
      <p>{investigationError}</p>
      <button
        className="refresh-button"
        type="button"
        onClick={fetchRootCauseInvestigation}
      >
        Retry investigation
      </button>
    </div>
  )}

  {!investigationLoading && !investigationError && investigation && (
    <>
      <div className="root-cause-stats">
        <div className="stat-card">
          <span>Incidents Analyzed</span>
          <strong>{investigation.total_incidents_analyzed}</strong>
        </div>

        <div className="stat-card">
          <span>Correlation Groups</span>
          <strong>{investigation.correlation_groups_found}</strong>
        </div>

        <div className="stat-card">
          <span>Groups With Dependency Evidence</span>
          <strong>{investigation.groups_with_dependency_evidence}</strong>
        </div>

        <div className="stat-card">
          <span>Root Cause Hypotheses</span>
          <strong>{investigation.total_root_cause_hypotheses}</strong>
        </div>
      </div>

      <div className="investigation-status">
        <span
          className={
            investigation.root_cause_confirmed
              ? 'status-indicator confirmed'
              : 'status-indicator unconfirmed'
          }
        ></span>

        <div>
          <strong>
            {investigation.root_cause_confirmed
              ? 'Root cause confirmed'
              : 'Root cause not confirmed'}
          </strong>
          <p>
            {investigation.status}
          </p>
        </div>
      </div>

      <div className="hypotheses-container">
        <div className="section-subheading">
          <h3>Ranked Root Cause Hypotheses</h3>
          <span>
            {investigation.root_cause_hypotheses?.length || 0} candidates
          </span>
        </div>

        {!investigation.root_cause_hypotheses?.length ? (
          <p className="no-data">
            No root-cause hypotheses were generated.
          </p>
        ) : (
          investigation.root_cause_hypotheses.map((hypothesis) => (
            <article
              className="hypothesis-card"
              key={`${hypothesis.candidate_incident_id}-${hypothesis.affected_incident_id}`}
            >
              <div className="hypothesis-top">
                <div>
                  <span className="rank-label">
                    RANK #{hypothesis.rank}
                  </span>
                  <h3>{hypothesis.candidate_service}</h3>
                  <p className="candidate-type">
                    Candidate incident: {hypothesis.candidate_incident_type}
                  </p>
                </div>

                <div className="score-container">
                  <strong>{hypothesis.candidate_score}</strong>
                  <span>Heuristic score</span>
                </div>
              </div>

              <div className="hypothesis-relationship">
                <div>
                  <span className="detail-label">POTENTIAL CAUSE</span>
                  <strong>{hypothesis.candidate_service}</strong>
                  <span>Incident #{hypothesis.candidate_incident_id}</span>
                </div>

                <div className="relationship-arrow">→</div>

                <div>
                  <span className="detail-label">AFFECTED SERVICE</span>
                  <strong>{hypothesis.affected_service}</strong>
                  <span>Incident #{hypothesis.affected_incident_id}</span>
                </div>
              </div>

              <div className="hypothesis-metadata">
                <div>
                  <span>Dependency</span>
                  <strong>{hypothesis.dependency_type}</strong>
                </div>

                <div>
                  <span>Temporal assessment</span>
                  <strong>{hypothesis.temporal_assessment}</strong>
                </div>

                <div>
                  <span>Time difference</span>
                  <strong>{hypothesis.time_difference_minutes} minutes</strong>
                </div>
              </div>

              <div className="score-breakdown">
                <h4>Scoring Breakdown</h4>

                {Object.entries(hypothesis.scoring_breakdown || {}).map(
                  ([name, score]) => (
                    <div className="score-row" key={name}>
                      <div className="score-row-label">
                        <span>
                          {name.replace('_score', '').replace('_', ' ')}
                        </span>
                        <strong>{score}</strong>
                      </div>

                      <div className="score-track">
                        <div
                          className="score-fill"
                          style={{
                            width: `${Math.min(
                              Math.max(Number(score) || 0, 0),
                              100
                            )}%`,
                          }}
                        ></div>
                      </div>
                    </div>
                  )
                )}
              </div>

              <div className="hypothesis-path">
                <h4>Dependency Path</h4>
                <div>
                  {(hypothesis.dependency_path || []).map(
                    (service, index) => (
                      <span key={`${service}-${index}`}>
                        {index > 0 && (
                          <span className="path-arrow"> → </span>
                        )}
                        {service}
                      </span>
                    )
                  )}
                </div>
              </div>

              <div className="evidence-section">
                <h4>Supporting Evidence</h4>
                <ul>
                  {(hypothesis.supporting_evidence || []).map(
                    (evidence, index) => (
                      <li key={index}>{evidence}</li>
                    )
                  )}
                </ul>
              </div>

              <div className="limitations-section">
                <h4>Investigation Limitations</h4>
                <ul>
                  {(hypothesis.limitations || []).map(
                    (limitation, index) => (
                      <li key={index}>{limitation}</li>
                    )
                  )}
                </ul>
              </div>
            </article>
          ))
        )}
      </div>

      <div className="correlation-groups">
        <h3>Incident Correlation Groups</h3>

        {(investigation.investigation_groups || []).map(
          (group, index) => (
            <article className="correlation-card" key={index}>
              <h4>Correlation Group {index + 1}</h4>

              <p className="group-metadata">
                Incident IDs: {(group.incident_ids || []).join(', ')}
              </p>

              <div className="group-services">
                {(group.services || []).map((service) => (
                  <span key={service}>{service}</span>
                ))}
              </div>

              <div className="group-score">
                Temporal Correlation Score:
                <strong>{group.temporal_correlation_score}</strong>
              </div>

              <h4>Dependency Evidence</h4>

              {!group.dependency_evidence?.length ? (
                <p className="no-data">
                  No dependency evidence recorded.
                </p>
              ) : (
                group.dependency_evidence.map((evidence, evidenceIndex) => (
                  <p className="group-evidence" key={evidenceIndex}>
                    {evidence.service}
                    <span> depends on </span>
                    {evidence.depends_on}
                  </p>
                ))
              )}
            </article>
          )
        )}
      </div>

      <p className="root-cause-disclaimer">
        Root-cause rankings are generated using dependency and temporal
        heuristics. A high score does not establish causation or represent
        a probability. Human investigation is required to confirm the cause.
      </p>
    </>
  )}
</section>
          </>
        )}
            </section>

            <IncidentExplorer />

      <CorrelationTimeline />
    </main>
  )
}

export default App
