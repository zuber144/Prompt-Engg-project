import { useEffect, useState } from 'react'
import { api } from '../api'
import { Panel } from '../components/Common'

export default function HumanReview() {
  const [reviews, setReviews] = useState([])
  const [complaints, setComplaints] = useState([])
  const [alerts, setAlerts] = useState([])
  const [targetType, setTargetType] = useState('complaint')
  const [complaintId, setComplaintId] = useState('')
  const [alertId, setAlertId] = useState('')
  const [decision, setDecision] = useState('approved')
  const [corrected, setCorrected] = useState('')
  const [reviewer, setReviewer] = useState('Analyst')
  const [comments, setComments] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const load = async () => {
    try {
      const [rRes, cRes, aRes] = await Promise.all([
        api.get('/reviews'),
        api.get('/complaints'),
        api.get('/fraud/alerts'),
      ])
      setReviews(rRes.data)
      setComplaints(cRes.data)
      setAlerts(aRes.data)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    }
  }

  useEffect(() => {
    let active = true
    Promise.all([api.get('/reviews'), api.get('/complaints'), api.get('/fraud/alerts')])
      .then(([rRes, cRes, aRes]) => {
        if (!active) return
        setReviews(rRes.data)
        setComplaints(cRes.data)
        setAlerts(aRes.data)
      })
      .catch(e => { if (active) setError(e.response?.data?.detail || e.message) })
    return () => { active = false }
  }, [])

  const submit = async () => {
    setError('')
    setSuccess('')
    try {
      await api.post('/reviews', {
        complaint_id: targetType === 'complaint' && complaintId ? Number(complaintId) : null,
        fraud_alert_id: targetType === 'fraud' && alertId ? Number(alertId) : null,
        decision,
        corrected_classification: corrected.trim() || null,
        reviewer: reviewer.trim() || 'Analyst',
        comments: comments.trim() || null,
      })
      setComments('')
      setCorrected('')
      setSuccess('Human analyst decision recorded.')
      load()
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    }
  }

  return (
    <div className="content two-col">
      <Panel title="Record analyst decision">
        <div className="form-grid">
          <label>
            Case type
            <select value={targetType} onChange={e => setTargetType(e.target.value)}>
              <option value="complaint">Customer Complaint</option>
              <option value="fraud">Fraud Alert</option>
            </select>
          </label>
          {targetType === 'complaint' ? (
            <label>
              Select complaint
              <select value={complaintId} onChange={e => setComplaintId(e.target.value)}>
                <option value="">-- Optional / General --</option>
                {complaints.map(c => (
                  <option key={c.id} value={c.id}>#{c.id} ({c.triage?.category || c.status})</option>
                ))}
              </select>
            </label>
          ) : (
            <label>
              Select fraud alert
              <select value={alertId} onChange={e => setAlertId(e.target.value)}>
                <option value="">-- Optional / General --</option>
                {alerts.map(a => (
                  <option key={a.id} value={a.id}>Alert #{a.id} ({a.risk_level} - {a.transaction_ref || 'TX'})</option>
                ))}
              </select>
            </label>
          )}
          <label>
            Decision
            <select value={decision} onChange={e => setDecision(e.target.value)}>
              <option value="approved">approved</option>
              <option value="rejected">rejected</option>
              <option value="escalated">escalated</option>
              <option value="corrected">corrected</option>
            </select>
          </label>
          <label>
            Reviewer
            <input value={reviewer} onChange={e => setReviewer(e.target.value)} />
          </label>
        </div>
        <label className="full-label">
          Corrected classification (optional)
          <input value={corrected} onChange={e => setCorrected(e.target.value)} placeholder="e.g. Card Issues or High Risk" />
        </label>
        <textarea value={comments} onChange={e => setComments(e.target.value)} placeholder="Review comments & justification..." />
        <div className="form-foot">
          <span>Final authority rests with the human analyst.</span>
          <button className="primary" onClick={submit}>Save decision</button>
        </div>
        {error && <div className="error">{error}</div>}
        {success && <div className="success">{success}</div>}
      </Panel>
      <Panel title="Audit trail">
        <div className="table">
          {reviews.map(r => (
            <div className="row" key={r.id}>
              <b>{r.decision}</b>
              <span>
                {r.complaint_id ? `Complaint #${r.complaint_id}` : r.fraud_alert_id ? `Alert #${r.fraud_alert_id}` : 'General'} • {r.comments || 'No comments'}
                {r.corrected_classification ? ` (Corrected: ${r.corrected_classification})` : ''}
              </span>
              <em>{r.reviewer}</em>
            </div>
          ))}
        </div>
        {!reviews.length && <div className="empty">No reviews recorded.</div>}
      </Panel>
    </div>
  )
}
