import { useState } from 'react'
import { RefreshCw, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import { Panel, RiskBadge } from '../components/Common'

const makeTxId = () => `TX-${Math.floor(10000 + Math.random() * 90000)}`

const FRAUD_SCENARIOS = [
  {
    label: 'Cross-Border 5x Spike (Critical)',
    data: {
      customer_id: 'CUST-100',
      amount: '52000',
      location: 'London',
      merchant: 'Luxury Goods Ltd',
      transaction_type: 'Card Purchase',
      previous_amount: '800',
      previous_location: 'Mumbai',
      time_difference_minutes: '20',
      channel: 'Online',
    },
  },
  {
    label: 'Crypto Velocity Anomaly (High)',
    data: {
      customer_id: 'CUST-305',
      amount: '18000',
      location: 'Singapore',
      merchant: 'Global CryptoX',
      transaction_type: 'Wire Transfer',
      previous_amount: '250',
      previous_location: 'Delhi',
      time_difference_minutes: '8',
      channel: 'Crypto',
    },
  },
  {
    label: 'Normal Local POS (Low)',
    data: {
      customer_id: 'CUST-410',
      amount: '120',
      location: 'Mumbai',
      merchant: 'FreshMart',
      transaction_type: 'Card Purchase',
      previous_amount: '110',
      previous_location: 'Mumbai',
      time_difference_minutes: '1440',
      channel: 'POS',
    },
  },
]

export default function FraudDetection() {
  const [form, setForm] = useState(() => ({
    transaction_id: makeTxId(),
    customer_id: 'CUST-100',
    amount: '52000',
    timestamp: new Date().toISOString(),
    location: 'London',
    merchant: 'Luxury Goods Ltd',
    transaction_type: 'Card Purchase',
    previous_amount: '800',
    previous_location: 'Mumbai',
    time_difference_minutes: '20',
    channel: 'Online',
    provider: '',
  }))
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const submit = async () => {
    setBusy(true)
    setError('')
    setSuccess('')
    setResult(null)
    try {
      const payload = {
        ...form,
        amount: Number(form.amount),
        previous_amount: form.previous_amount ? Number(form.previous_amount) : null,
        time_difference_minutes: form.time_difference_minutes ? Number(form.time_difference_minutes) : null,
        provider: form.provider || null,
      }
      const r = await api.post('/fraud/analyze', payload)
      setResult(r.data)
      setSuccess(`Alert #${r.data.alert_id} generated (Advisory only — requires human analyst review).`)
      setForm(prev => ({ ...prev, transaction_id: makeTxId() }))
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setBusy(false)
    }
  }

  const fields = [
    ['transaction_id', 'Transaction ID'],
    ['customer_id', 'Customer ID'],
    ['amount', 'Amount'],
    ['timestamp', 'Timestamp'],
    ['location', 'Location'],
    ['merchant', 'Merchant'],
    ['transaction_type', 'Transaction type'],
    ['previous_amount', 'Previous amount'],
    ['previous_location', 'Previous location'],
    ['time_difference_minutes', 'Time difference (minutes)'],
    ['channel', 'Channel'],
  ]

  return (
    <div className="content two-col">
      <Panel title="Synthetic transaction">
        <div className="scenario-bar">
          <span className="scenario-label">Quick scenarios:</span>
          {FRAUD_SCENARIOS.map(s => (
            <button
              key={s.label}
              type="button"
              className="chip-btn"
              onClick={() =>
                setForm(prev => ({
                  ...prev,
                  ...s.data,
                  transaction_id: makeTxId(),
                  timestamp: new Date().toISOString(),
                }))
              }
            >
              {s.label}
            </button>
          ))}
        </div>
        <div className="form-grid">
          {fields.map(([key, label]) => (
            <label key={key}>
              {label}
              <input value={form[key] || ''} onChange={e => setForm({ ...form, [key]: e.target.value })} />
            </label>
          ))}
          <label>
            LLM provider
            <select value={form.provider} onChange={e => setForm({ ...form, provider: e.target.value })}>
              <option value="">Default (from server config)</option>
              <option value="groq">Groq API</option>
              <option value="ollama">Ollama (Local)</option>
            </select>
          </label>
        </div>
        <button className="primary" disabled={busy} onClick={submit}>
          {busy ? <RefreshCw className="spin" size={17} /> : <ShieldAlert size={17} />} Analyze risk
        </button>
        {error && <div className="error">{error}</div>}
        {success && <div className="success">{success}</div>}
      </Panel>
      <Panel title="AI-assisted risk assessment">
        {result ? (
          <>
            <div className="risk-row">
              <RiskBadge level={`${result.validated_output.risk_level} risk`} />
              <span className="score-pill">Deterministic Score: {result.deterministic_risk_score}/100 ({result.deterministic_risk_hint})</span>
            </div>
            <p>{result.validated_output.explanation}</p>
            <h4>Deterministic Python indicators</h4>
            <ul>{result.deterministic_indicators.length ? result.deterministic_indicators.map((x, i) => <li key={i}>{x}</li>) : <li>None triggered</li>}</ul>
            <h4>AI-identified risk indicators</h4>
            <ul>{result.validated_output.identified_risk_indicators.map((x, i) => <li key={i}>{x}</li>)}</ul>
            <h4>Supporting evidence</h4>
            <ul>{result.validated_output.supporting_transaction_evidence.map((x, i) => <li key={i}>{x}</li>)}</ul>
            {result.validated_output.missing_information?.length > 0 && (
              <>
                <h4>Missing information</h4>
                <ul>{result.validated_output.missing_information.map((x, i) => <li key={i}>{x}</li>)}</ul>
              </>
            )}
            <h4>Recommended investigation action</h4>
            <p>{result.validated_output.recommended_investigation_action}</p>
          </>
        ) : (
          <div className="empty">
            <ShieldAlert size={28} /> Enter synthetic transaction details for hybrid Python + LLM analysis.
          </div>
        )}
      </Panel>
    </div>
  )
}
