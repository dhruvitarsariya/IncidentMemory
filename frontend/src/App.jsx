
import { useCallback, useEffect, useState } from 'react'
import DependencyGraph from './components/DependencyGraph'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'

function App() {
  const [graph, setGraph] = useState(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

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

  const handleNodeSelect = useCallback((node) => {
    setSelectedNode(node)
  }, [])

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
                    <p>Click a node to inspect its service.</p>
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
                <h3>Service Details</h3>

                {selectedNode ? (
                  <>
                    <p className="detail-label">SELECTED SERVICE</p>
                    <h4>{selectedNode.label}</h4>
                    <p className="detail-description">
                      This service is part of the dependency graph.
                    </p>

                    <div className="detail-divider"></div>

                    <p className="detail-label">SERVICE IDENTIFIER</p>
                    <code>{selectedNode.id}</code>
                  </>
                ) : (
                  <div className="empty-selection">
                    <div className="empty-icon">◎</div>
                    <p>No service selected</p>
                    <span>
                      Select a node in the graph to view its details.
                    </span>
                  </div>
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
