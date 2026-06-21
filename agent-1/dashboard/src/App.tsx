import { useState, useEffect } from 'react'
import { useFleetStore } from './store/useFleetStore'
import './App.css'

export default function App() {
  const { agents, loading, error, fetchAgents, subscribeToUpdates } = useFleetStore()
  const [wsConnected, setWsConnected] = useState(false)

  useEffect(() => {
    fetchAgents()
    
    // Subscribe to real-time updates
    const unsubscribe = subscribeToUpdates()
    setWsConnected(true)

    return () => {
      unsubscribe()
      setWsConnected(false)
    }
  }, [])

  if (loading && agents.length === 0) {
    return (
      <div className="app">
        <header className="app-header">
          <h1>AgentWatch Dashboard</h1>
        </header>
        <div className="loading">Loading fleet...</div>
      </div>
    )
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>AgentWatch - Multi-Agent Fleet Observatory</h1>
        <div className="header-status">
          <span className={`ws-status ${wsConnected ? 'connected' : 'disconnected'}`}>
            {wsConnected ? '● Live' : '○ Disconnected'}
          </span>
        </div>
      </header>

      <main className="app-main">
        {error && <div className="error-message">{error}</div>}

        <section className="fleet-stats">
          <div className="stat-card">
            <div className="stat-value">{agents.length}</div>
            <div className="stat-label">Total Agents</div>
          </div>
          <div className="stat-card">
            <div className="stat-value" style={{ color: '#2e7d32' }}>
              {agents.filter(a => a.status === 'RUNNING').length}
            </div>
            <div className="stat-label">Running</div>
          </div>
          <div className="stat-card">
            <div className="stat-value" style={{ color: '#f57c00' }}>
              {agents.filter(a => a.status === 'IDLE').length}
            </div>
            <div className="stat-label">Idle</div>
          </div>
          <div className="stat-card">
            <div className="stat-value" style={{ color: '#d32f2f' }}>
              {agents.filter(a => a.status === 'DEAD').length}
            </div>
            <div className="stat-label">Dead</div>
          </div>
        </section>

        <section className="agents-grid">
          <h2>Fleet Overview</h2>
          {agents.length === 0 ? (
            <div className="empty-state">
              <p>No agents registered yet. Start an agent to see it here.</p>
            </div>
          ) : (
            <div className="grid">
              {agents.map(agent => (
                <AgentCard key={agent.id} agent={agent} />
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

function AgentCard({ agent }: { agent: any }) {
  const statusColors: Record<string, string> = {
    RUNNING: '#2e7d32',
    IDLE: '#f57c00',
    PAUSED: '#1976d2',
    LOOP_DETECTED: '#d32f2f',
    ERROR: '#d32f2f',
    DEAD: '#616161',
    REGISTERED: '#1976d2',
  }

  const handleIntervention = async (action: string) => {
    try {
      const response = await fetch(
        `http://localhost:8000/api/v1/interventions/${agent.id}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            intervention_type: action,
            reason: `Manual ${action.toLowerCase()} from dashboard`,
          }),
        }
      )
      if (response.ok) {
        alert(`✓ ${action} executed`)
      } else {
        alert(`✗ Failed to ${action}: ${response.status}`)
      }
    } catch (error) {
      alert(`✗ Error: ${error}`)
    }
  }

  return (
    <div className="card agent-card">
      <div className="agent-header">
        <h3>{agent.name}</h3>
        <span
          className="status-badge"
          style={{ backgroundColor: statusColors[agent.status] || '#999' }}
        >
          {agent.status}
        </span>
      </div>

      <div className="agent-info">
        <p><strong>Type:</strong> {agent.agent_type}</p>
        <p><strong>ID:</strong> {agent.id.slice(0, 8)}...</p>
        {agent.version && <p><strong>Version:</strong> {agent.version}</p>}
      </div>

      <div className="budget-section">
        <div className="budget-label">Token Budget</div>
        <div className="budget-bar">
          <div
            className="budget-fill"
            style={{ width: `${agent.token_budget_percent || 0}%` }}
          />
        </div>
        <div className="budget-text">
          {agent.tokens_used || 0} tokens ({agent.token_budget_percent || 0}%)
        </div>
      </div>

      {agent.last_heartbeat && (
        <p className="heartbeat">
          <strong>Last Heartbeat:</strong>{' '}
          {new Date(agent.last_heartbeat).toLocaleTimeString()}
        </p>
      )}

      <div className="controls">
        {agent.status !== 'PAUSED' && agent.status !== 'DEAD' && (
          <button
            className="warning-btn"
            onClick={() => handleIntervention('PAUSE')}
          >
            Pause
          </button>
        )}
        {agent.status === 'PAUSED' && (
          <button
            className="success-btn"
            onClick={() => handleIntervention('RESUME')}
          >
            Resume
          </button>
        )}
        {(agent.status === 'ERROR' || agent.status === 'LOOP_DETECTED') && (
          <button
            className="primary-btn"
            onClick={() => handleIntervention('RESTART')}
          >
            Restart
          </button>
        )}
        <button
          className="danger-btn"
          onClick={() => handleIntervention('KILL')}
        >
          Kill
        </button>
      </div>
    </div>
  )
}
