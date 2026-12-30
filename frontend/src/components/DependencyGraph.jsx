
import { useEffect, useRef } from 'react'
import cytoscape from 'cytoscape'

function DependencyGraph({ graph, onNodeSelect }) {
  const containerRef = useRef(null)
  const cyRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current || !graph) return

    const elements = [
      ...graph.nodes.map((node) => ({
        data: {
          id: node.id,
          label: node.label,
        },
      })),

      ...graph.edges.map((edge, index) => ({
        data: {
          id: `edge-${index}`,
          source: edge.source,
          target: edge.target,
        },
      })),
    ]

    const cy = cytoscape({
      container: containerRef.current,
      elements,

      layout: {
        name: 'breadthfirst',
        directed: true,
        spacingFactor: 1.5,
        padding: 40,
      },

      style: [
        {
          selector: 'node',
          style: {
            'background-color': '#2563eb',
            'label': 'data(label)',
            'color': '#ffffff',
            'font-size': '11px',
            'text-wrap': 'wrap',
            'text-max-width': '130px',
            'text-valign': 'center',
            'text-halign': 'center',
            'width': '150px',
            'height': '65px',
            'border-width': 2,
            'border-color': '#60a5fa',
            'shape': 'round-rectangle',
          },
        },

        {
          selector: 'edge',
          style: {
            'width': 2,
            'line-color': '#64748b',
            'target-arrow-color': '#64748b',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'arrow-scale': 1.3,
          },
        },

        {
          selector: 'node:selected',
          style: {
            'background-color': '#0891b2',
            'border-color': '#67e8f9',
            'border-width': 4,
          },
        },
      ],

      minZoom: 0.3,
      maxZoom: 2.5,
      wheelSensitivity: 0.2,
    })

    cyRef.current = cy

    cy.on('tap', 'node', (event) => {
      const selectedNode = event.target.data()

      onNodeSelect?.(selectedNode)
    })

    return () => {
      cy.destroy()
      cyRef.current = null
    }
  }, [graph, onNodeSelect])

  return (
    <div
      ref={containerRef}
      style={{
        width: '100%',
        height: '550px',
        background: '#0f172a',
        borderRadius: '12px',
      }}
    />
  )
}

export default DependencyGraph
