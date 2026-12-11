import { NavLink, Route, Routes } from 'react-router-dom'
import { useEffect, useState } from 'react'
import BrandMark from './components/BrandMark'
import { applyTheme, initialTheme, type Theme } from './theme'
import DashboardPage from './pages/DashboardPage'
import InventoryPage from './pages/InventoryPage'
import SalesPage from './pages/SalesPage'
import PurchasesPage from './pages/PurchasesPage'
import ReportsPage from './pages/ReportsPage'
import ImportPage from './pages/ImportPage'
import StockIntelligencePage from './pages/StockIntelligencePage'
import JobQueuePage from './pages/JobQueuePage'

const links = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/inventory', label: 'Inventory' },
  { to: '/sales', label: 'Sales / POS' },
  { to: '/job-queue', label: 'Job Queue' },
  { to: '/purchases', label: 'Purchases' },
  { to: '/stock-intelligence', label: 'Stock Intelligence' },
  { to: '/reports', label: 'Reports' },
  { to: '/import', label: 'Sales File Import' },
]

export default function App() {
  const [theme, setTheme] = useState<Theme>(initialTheme)

  useEffect(() => {
    applyTheme(theme)
  }, [theme])

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <BrandMark />
          <span className="brand-mark">
            KYGS<span>MOTO</span>
          </span>
        </div>
        <nav className="nav-links">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <button
          type="button"
          className="theme-toggle"
          aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
          title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
        >
          {theme === 'dark' ? '☀' : '☾'}
          <span className="theme-toggle-text">
            {theme === 'dark' ? 'Light' : 'Dark'}
          </span>
        </button>
      </header>
      <main className="main">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/inventory" element={<InventoryPage />} />
          <Route path="/sales" element={<SalesPage />} />
          <Route path="/job-queue" element={<JobQueuePage />} />
          <Route path="/purchases" element={<PurchasesPage />} />
          <Route path="/stock-intelligence" element={<StockIntelligencePage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/import" element={<ImportPage />} />
        </Routes>
      </main>
    </div>
  )
}
