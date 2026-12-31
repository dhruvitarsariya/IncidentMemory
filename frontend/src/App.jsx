
import { useCallback, useEffect, useState } from 'react'
import DependencyGraph from './components/DependencyGraph'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'

function App() {
  const [graph, setGraph] = useState(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const [dependencies, setDependencies] = useState([])
  const [impact, setImpact] = useState([])
  const [impactLoading, setImpactLoading] = useState(false)
  const [impactError, setImpactError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Load infrastructure graph.
  useEffect(() => {
    async function fetchGraph() {
      try {
        setLoading(true)
        setError(null)

        const response = await fetch(`${API_URL}/dependencies/graph`)

        if (!response.ok) {
          throw new Error(`API request failed: ${response.status}`)
        }

        const data = await response.json()

        if (!data.graph) {
          throw new Error('Graph data is missing from the API response')
        }

        setGraph(data.graph)
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    fetchGraph()
  }, [])

  // Load dependency and impact information for the selected service.
  const fetchServiceInvestigation = useCallback(async (serviceName) => {
    if (!serviceName) return

    try {
      setImpactLoading(true)
      setImpactError(null)
      setDependencies([])
      setImpact([])

      const [dependencyResponse, impactResponse] = await Promise.all([
        fetch(`${API_URL}/dependencies/`),
        fetch(
          `${API_URL}/services/${encodeURIComponent(serviceName)}/impact`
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

      setDependencies(dependencyData.dependencies || [])
      setImpact(impactData.impacted_services || [])
    } catch (err) {
      setImpactError(err.message)
    } finally {
      setImpactLoading(false)
    }
  }, [])

  const handleNodeSelect = useCallback((node) => {
    setSelectedNode(node)
    fetchServiceInvestigation(node.id)
  }, [fetchServiceInvestigation])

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

        <div className="connection-status">
          <span className="status-dot"></span>
          Backend connection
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

                  <span className="live-label">● Connected</span>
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
          </>
        )}
      </section>
    </main>
  )
}

export default App
