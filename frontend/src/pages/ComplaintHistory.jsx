import { useEffect, useState } from 'react'
import { Search, RefreshCw } from 'lucide-react'
import { api } from '../api'
import { Panel, ResultView } from '../components/Common'

export default function ComplaintHistory() {
  const [items, setItems] = useState([])
  const [selected, setSelected] = useState(null)
  const [search, setSearch] = useState('')
  const [priority, setPriority] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const params = {}
      if (search.trim()) params.search = search.trim()
      if (priority) params.priority = priority
      const r = await api.get('/complaints', { params })
      setItems(r.data)
      if (r.data.length && !selected) setSelected(r.data[0])
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    const params = {}
    if (priority) params.priority = priority
    api.get('/complaints', { params })
      .then(r => {
        if (!active) return
        setItems(r.data)
        setSelected(prev => prev || (r.data.length ? r.data[0] : null))
        setLoading(false)
      })
      .catch(e => {
        if (!active) return
        setError(e.response?.data?.detail || e.message)
        setLoading(false)
      })
    return () => { active = false }
  }, [priority])

  return (
    <div className="content">
      <Panel
        title="Complaint History"
        right={
          <div className="inline-filters">
            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search text or customer..."
              onKeyDown={e => e.key === 'Enter' && load()}
            />
            <select value={priority} onChange={e => setPriority(e.target.value)}>
              <option value="">All Priorities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
            <button className="primary" onClick={load}>
              <Search size={15} /> Filter
            </button>
          </div>
        }
      >
        {error && <div className="error">{error}</div>}
        {loading ? (
          <div className="empty"><RefreshCw className="spin" size={20} /> Loading complaints...</div>
        ) : !items.length ? (
          <div className="empty">No complaints match your filter.</div>
        ) : (
          <div className="two-col">
            <div className="table">
              {items.map(c => (
                <div
                  className={`row clickable ${selected?.id === c.id ? 'selected-row' : ''}`}
                  key={c.id}
                  onClick={() => setSelected(c)}
                >
                  <b>#{c.id}</b>
                  <span>{c.text.slice(0, 95)}{c.text.length > 95 ? '...' : ''}</span>
                  <em>{c.triage?.priority || c.status}</em>
                </div>
              ))}
            </div>
            <div>
              {selected ? (
                <div className="detail-card">
                  <h3>Complaint #{selected.id}</h3>
                  <p className="muted">
                    {selected.customer_name || 'Anonymous'} {selected.customer_reference ? `(${selected.customer_reference})` : ''} • {new Date(selected.created_at).toLocaleString()}
                  </p>
                  <p className="quote">{selected.text}</p>
                  {selected.triage ? <ResultView v={selected.triage} /> : <div className="empty">No triage result recorded.</div>}
                </div>
              ) : (
                <div className="empty">Select a complaint to inspect triage details.</div>
              )}
            </div>
          </div>
        )}
      </Panel>
    </div>
  )
}
