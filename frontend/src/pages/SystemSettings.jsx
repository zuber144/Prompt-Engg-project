import { useEffect, useState } from 'react'
import { RefreshCw } from 'lucide-react'
import { api } from '../api'
import { Panel, StateBox } from '../components/Common'

export default function SystemSettings() {
  const [health, setHealth] = useState(null)
  const [error, setError] = useState('')

  const refresh = () => {
    setError('')
    api.get('/health').then(r => setHealth(r.data)).catch(e => setError(e.message))
  }

  useEffect(() => {
    let active = true
    api.get('/health')
      .then(r => { if (active) setHealth(r.data) })
      .catch(e => { if (active) setError(e.message) })
    return () => { active = false }
  }, [])

  if (error) return <StateBox title="Backend unreachable" detail={error} />
  if (!health) return <StateBox title="Checking system configuration" />

  return (
    <div className="content">
      <Panel
        title="System Configuration & Provider Status"
        right={<button className="secondary-btn" onClick={refresh}><RefreshCw size={14} /> Refresh</button>}
      >
        <dl className="result-list">
          <div><dt>Backend Status</dt><dd>{health.status} (Prototype mode: {String(health.prototype)})</dd></div>
          <div><dt>Active LLM Provider</dt><dd>{health.llm_provider}</dd></div>
          <div><dt>Active Model</dt><dd>{health.active_model}</dd></div>
          <div><dt>Groq API Key</dt><dd>{health.groq_configured ? 'Configured (hidden)' : 'Not configured — set GROQ_API_KEY in .env'}</dd></div>
          <div><dt>Groq Model</dt><dd>{health.groq_model}</dd></div>
          <div><dt>Ollama Host / Model</dt><dd>{health.ollama_host} / {health.ollama_model}</dd></div>
          <div><dt>Database Backend</dt><dd>{health.database_backend} {health.database_fallback_active ? '(SQLite fallback active — configure DATABASE_URL in .env for PostgreSQL)' : ''}</dd></div>
          <div><dt>Available Providers</dt><dd>{health.available_providers?.join(', ')}</dd></div>
        </dl>
      </Panel>
    </div>
  )
}
