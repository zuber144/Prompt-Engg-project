import { useEffect, useState } from 'react'
import { RefreshCw, Search } from 'lucide-react'
import { api } from '../api'
import { Panel, RiskBadge } from '../components/Common'

export default function TransactionAnalysis() {
  const [items, setItems] = useState([])
  const [customerFilter, setCustomerFilter] = useState('')
  const [riskFilter, setRiskFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const params = {}
      if (customerFilter.trim()) params.customer_id = customerFilter.trim()
      if (riskFilter) params.risk_level = riskFilter
      const r = await api.get('/transactions', { params })
      setItems(r.data)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    const params = {}
    if (riskFilter) params.risk_level = riskFilter
    api.get('/transactions', { params })
      .then(r => {
        if (!active) return
        setItems(r.data)
        setLoading(false)
      })
      .catch(e => {
        if (!active) return
        setError(e.response?.data?.detail || e.message)
        setLoading(false)
      })
    return () => { active = false }
  }, [riskFilter])

  return (
    <div className="content">
      <Panel
        title="Transaction Analysis & Risk Ledger"
        right={
          <div className="inline-filters">
            <input
              value={customerFilter}
              onChange={e => setCustomerFilter(e.target.value)}
              placeholder="Customer ID..."
              onKeyDown={e => e.key === 'Enter' && load()}
            />
            <select value={riskFilter} onChange={e => setRiskFilter(e.target.value)}>
              <option value="">All Risk Levels</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
            <button className="primary" onClick={load}><Search size={15} /> Filter</button>
          </div>
        }
      >
        {error && <div className="error">{error}</div>}
        {loading ? (
          <div className="empty"><RefreshCw className="spin" size={20} /> Loading transactions...</div>
        ) : !items.length ? (
          <div className="empty">No synthetic transactions recorded yet.</div>
        ) : (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Tx Ref</th>
                  <th>Customer</th>
                  <th>Amount</th>
                  <th>Merchant</th>
                  <th>Location</th>
                  <th>Score</th>
                  <th>Risk</th>
                  <th>Indicators</th>
                  <th>Review Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map(tx => (
                  <tr key={tx.id}>
                    <td><b>{tx.transaction_ref}</b></td>
                    <td>{tx.customer_ref}</td>
                    <td>{Number(tx.amount).toLocaleString()}</td>
                    <td>{tx.merchant}</td>
                    <td>{tx.location}</td>
                    <td>{tx.risk_score}/100</td>
                    <td><RiskBadge level={tx.risk_level} /></td>
                    <td>{tx.indicators?.length ? tx.indicators.join('; ') : 'None'}</td>
                    <td>{tx.investigation_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  )
}
