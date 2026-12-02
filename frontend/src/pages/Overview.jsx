import { useEffect, useState } from 'react'
import { BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { api } from '../api'
import { Panel, EmptyChart, StateBox } from '../components/Common'

const colors = ['#2563eb', '#0ea5e9', '#14b8a6', '#f59e0b', '#ef4444']

export default function Overview() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api.get('/analytics/dashboard')
      .then(r => { if (active) setData(r.data) })
      .catch(e => { if (active) setError(e.message) })
    return () => { active = false }
  }, [])

  if (error) return <StateBox title="Unable to load dashboard" detail={error} />
  if (!data) return <StateBox title="Loading operations data" />

  const cards = [
    ['Total Complaints', data.total_complaints],
    ['Processed', data.processed_complaints],
    ['Critical', data.critical_complaints],
    ['High Priority', data.high_complaints],
    ['Potential Fraud', data.potential_fraud_alerts],
  ]

  return (
    <div className="content">
      <div className="stats">
        {cards.map(([label, value]) => (
          <div className="stat" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <div className="chart-grid">
        <Panel title="Risk distribution">
          {data.risk_distribution.length ? (
            <ResponsiveContainer width="100%" height={230}>
              <PieChart>
                <Pie data={data.risk_distribution} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85}>
                  {data.risk_distribution.map((_, i) => (
                    <Cell key={i} fill={colors[i % colors.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart />
          )}
        </Panel>
        <Panel title="Complaint categories">
          {data.complaint_categories.length ? (
            <ResponsiveContainer width="100%" height={230}>
              <BarChart data={data.complaint_categories}>
                <XAxis dataKey="name" hide />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart />
          )}
        </Panel>
      </div>
      <Panel title="Recent activity">
        {data.recent_activity.length ? (
          <div className="table">
            {data.recent_activity.map(r => (
              <div className="row" key={r.id}>
                <b>#{r.id}</b>
                <span>{r.text}</span>
                <em>{r.status}</em>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty">No complaints processed yet.</div>
        )}
      </Panel>
    </div>
  )
}
