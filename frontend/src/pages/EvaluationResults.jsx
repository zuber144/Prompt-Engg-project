import { useEffect, useState } from 'react'
import { BarChart3, Play, RefreshCw } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { api } from '../api'
import { Panel } from '../components/Common'

export default function EvaluationResults() {
  const [results, setResults] = useState([])
  const [sampleLimit, setSampleLimit] = useState(10)
  const [provider, setProvider] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const load = async () => {
    try {
      const r = await api.get('/evaluation/results')
      setResults(r.data)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    }
  }

  useEffect(() => {
    let active = true
    api.get('/evaluation/results')
      .then(r => { if (active) setResults(r.data) })
      .catch(e => { if (active) setError(e.response?.data?.detail || e.message) })
    return () => { active = false }
  }, [])

  const runEval = async () => {
    setBusy(true)
    setError('')
    setSuccess('')
    try {
      const r = await api.post('/evaluation/run', {
        name: `Zero-Shot Eval (${sampleLimit} samples)`,
        sample_limit: Number(sampleLimit),
        versions: ['basic-v1', 'engineered-v2'],
        provider: provider || null,
        run_consistency: true,
        run_fraud: true,
      })
      setSuccess(`Evaluation #${r.data.id} completed on ${r.data.metrics.provider}/${r.data.metrics.model}.`)
      load()
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setBusy(false)
    }
  }

  const latest = results[0]?.metrics
  const chartData = latest?.experiments
    ? Object.entries(latest.experiments).map(([ver, m]) => ({
        version: ver,
        Accuracy: Math.round((m.accuracy || 0) * 100),
        F1: Math.round((m.f1_score || 0) * 100),
        SchemaValid: Math.round((m.schema_validation_rate || 0) * 100),
      }))
    : []

  return (
    <div className="content">
      <Panel title="Run Live Prompt Evaluation Experiment">
        <div className="lab-controls">
          <label>
            Sample size (clean complaints)
            <input type="number" min={1} max={200} value={sampleLimit} onChange={e => setSampleLimit(e.target.value)} />
          </label>
          <label>
            LLM Provider
            <select value={provider} onChange={e => setProvider(e.target.value)}>
              <option value="">Default</option>
              <option value="groq">Groq API</option>
              <option value="ollama">Ollama (Local)</option>
            </select>
          </label>
        </div>
        <div className="form-foot">
          <span>Executes real model calls; no fabricated or mock metrics are ever generated.</span>
          <button className="primary" disabled={busy} onClick={runEval}>
            {busy ? <RefreshCw className="spin" size={17} /> : <Play size={17} />} Run Evaluation
          </button>
        </div>
        {error && <div className="error">{error}</div>}
        {success && <div className="success">{success}</div>}
      </Panel>

      {latest && (
        <div className="chart-grid">
          <Panel title="Basic vs Engineered Zero-Shot (%)">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={chartData}>
                <XAxis dataKey="version" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Accuracy" fill="#2563eb" />
                <Bar dataKey="F1" fill="#14b8a6" />
                <Bar dataKey="SchemaValid" fill="#f59e0b" />
              </BarChart>
            </ResponsiveContainer>
          </Panel>
          <Panel title="Security, Consistency & Fraud Summary">
            <dl className="result-list">
              <div><dt>Provider / Model</dt><dd>{latest.provider} / {latest.model}</dd></div>
              <div><dt>Injection Resistance</dt><dd>{latest.injection_resistance ? `${Math.round(latest.injection_resistance.resistance_rate * 100)}% (${latest.injection_resistance.resisted}/${latest.injection_resistance.samples})` : 'N/A'}</dd></div>
              <div><dt>Consistency Rate</dt><dd>{latest.consistency_rate != null ? `${Math.round(latest.consistency_rate * 100)}%` : 'N/A'}</dd></div>
              <div><dt>Deterministic Fraud FP</dt><dd>{latest.fraud_analysis ? `${Math.round(latest.fraud_analysis.deterministic_false_positive_rate * 100)}%` : 'N/A'}</dd></div>
              <div><dt>LLM Fraud FP</dt><dd>{latest.fraud_analysis ? `${Math.round(latest.fraud_analysis.llm_false_positive_rate * 100)}%` : 'N/A'}</dd></div>
            </dl>
          </Panel>
        </div>
      )}

      <Panel title="Saved Evaluation Runs">
        {results.length ? (
          <div className="table">
            {results.map(r => (
              <div className="row" key={r.id}>
                <b>#{r.id}</b>
                <span>{r.name} • {r.metrics?.provider}/{r.metrics?.model}</span>
                <em>{new Date(r.created_at).toLocaleString()}</em>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty"><BarChart3 size={24} /> No live evaluation runs recorded yet.</div>
        )}
      </Panel>
    </div>
  )
}
