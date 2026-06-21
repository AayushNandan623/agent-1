import { create } from 'zustand'

export interface Agent {
  id: string
  name: string
  agent_type: string
  version: string | null
  status: string
  host: string | null
  pid: number | null
  metadata: Record<string, any>
  last_heartbeat: string | null
  registered_at: string
  updated_at: string
  tokens_used: number
  token_budget_percent: number
}

interface FleetStore {
  agents: Agent[]
  loading: boolean
  error: string | null
  fetchAgents: () => Promise<void>
  subscribeToUpdates: () => () => void
}

export const useFleetStore = create<FleetStore>((set) => ({
  agents: [],
  loading: true,
  error: null,

  fetchAgents: async () => {
    set({ loading: true, error: null })
    try {
      const response = await fetch('http://localhost:8000/api/v1/agents')
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      const data = await response.json()
      set({ agents: data.agents || [], loading: false })
    } catch (error) {
      set({
        error: `Failed to fetch agents: ${error instanceof Error ? error.message : 'Unknown error'}`,
        loading: false,
      })
    }
  },

  subscribeToUpdates: () => {
    const ws = new WebSocket('ws://localhost:8000/ws/fleet')

    ws.onopen = () => {
      console.log('WebSocket connected')
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'fleet_snapshot' && data.agents) {
          set({ agents: data.agents })
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error)
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
      set({ error: 'WebSocket connection failed' })
    }

    ws.onclose = () => {
      console.log('WebSocket disconnected')
    }

    return () => ws.close()
  },
}))
