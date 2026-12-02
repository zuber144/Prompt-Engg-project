export function Panel({ title, right, children }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>{title}</h2>
        {right && <div>{right}</div>}
      </div>
      {children}
    </section>
  )
}

export function EmptyChart() {
  return <div className="empty chart-empty">No recorded data</div>
}

export function StateBox({ title, detail }) {
  return (
    <div className="state-box">
      <h2>{title}</h2>
      {detail && <p>{detail}</p>}
    </div>
  )
}

export function RiskBadge({ level }) {
  const safe = String(level || 'unknown').toLowerCase()
  return <span className={`risk ${safe}`}>{level || 'Unknown'}</span>
}

export function ResultView({ v }) {
  return (
    <dl className="result-list">
      {Object.entries(v).map(([k, val]) => (
        <div key={k}>
          <dt>{k.replaceAll('_', ' ')}</dt>
          <dd>{Array.isArray(val) ? (val.length ? val.join(', ') : 'None') : String(val)}</dd>
        </div>
      ))}
    </dl>
  )
}
