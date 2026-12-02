import { useEffect, useState } from 'react'
import {
  LayoutDashboard, MessageSquareText, History, ShieldAlert, Receipt,
  FlaskConical, GitCompare, BarChart3, ClipboardCheck, Settings, Menu, AlertTriangle
} from 'lucide-react'
import { api } from './api'
import Overview from './pages/Overview'
import Triage from './pages/Triage'
import ComplaintHistory from './pages/ComplaintHistory'
import FraudDetection from './pages/FraudDetection'
import TransactionAnalysis from './pages/TransactionAnalysis'
import PromptLab from './pages/PromptLab'
import PromptComparison from './pages/PromptComparison'
import EvaluationResults from './pages/EvaluationResults'
import HumanReview from './pages/HumanReview'
import SystemSettings from './pages/SystemSettings'
import './App.css'

const NAV = [
  ['Overview', LayoutDashboard],
  ['Triage', MessageSquareText],
  ['Complaint History', History],
  ['Fraud Detection', ShieldAlert],
  ['Transaction Analysis', Receipt],
  ['Prompt Lab', FlaskConical],
  ['Prompt Comparison', GitCompare],
  ['Evaluation Results', BarChart3],
  ['Human Review', ClipboardCheck],
  ['System Settings', Settings],
]

function App() {
  const [page, setPage] = useState('Overview')
  const [menuOpen, setMenuOpen] = useState(false)
  const [health, setHealth] = useState(null)

  useEffect(() => {
    api.get('/health').then(r => setHealth(r.data)).catch(() => setHealth(null))
  }, [page])

  const statusText = health
    ? `${health.llm_provider?.toUpperCase()} (${health.active_model}) • ${health.database_backend}`
    : 'Backend disconnected'

  return (
    <div className="app-shell">
      <aside className={menuOpen ? 'sidebar open' : 'sidebar'}>
        <div className="brand"><ShieldAlert size={24} /><span>BankGuard <b>AI</b></span></div>
        <nav>
          {NAV.map(([label, Icon]) => (
            <button
              key={label}
              className={page === label ? 'nav-item active' : 'nav-item'}
              onClick={() => { setPage(label); setMenuOpen(false) }}
            >
              <Icon size={18} />{label}
            </button>
          ))}
        </nav>
        <div className="prototype">
          <AlertTriangle size={16} />
          <span>Prototype<br /><small>Human review required</small></span>
        </div>
      </aside>
      <main>
        <header>
          <button className="menu-btn" onClick={() => setMenuOpen(!menuOpen)}><Menu size={20} /></button>
          <div><span className="eyebrow">ZERO-SHOT PROMPT ARCHITECTURE</span><h1>{page}</h1></div>
          <div className={`live ${health ? '' : 'offline'}`}><i /> {statusText}</div>
        </header>
        {page === 'Overview' && <Overview />}
        {page === 'Triage' && <Triage />}
        {page === 'Complaint History' && <ComplaintHistory />}
        {page === 'Fraud Detection' && <FraudDetection />}
        {page === 'Transaction Analysis' && <TransactionAnalysis />}
        {page === 'Prompt Lab' && <PromptLab />}
        {page === 'Prompt Comparison' && <PromptComparison />}
        {page === 'Evaluation Results' && <EvaluationResults />}
        {page === 'Human Review' && <HumanReview />}
        {page === 'System Settings' && <SystemSettings />}
      </main>
    </div>
  )
}

export default App
