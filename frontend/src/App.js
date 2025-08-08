import React from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation, Link } from 'react-router-dom';
import StockSearch from './components/StockSearch';
import ChartDashboard from './components/ChartDashboard';
import KPIAnalysis from './components/KPIAnalysis';
import MACDAnalysis from './components/MACDAnalysis';
import RealtimeQuotes from './components/RealtimeQuotes';
import ErrorBoundary from './components/ErrorBoundary';
import './styles/App.css';

// Navigation component for mobile-friendly navigation
function Navigation() {
  const location = useLocation();
  const pathParts = location.pathname.split('/');
  const symbol = pathParts[2];

  if (location.pathname === '/') {
    return null; // No navigation on home page
  }

  return (
    <nav className="navbar navbar-expand-lg navbar-dark bg-primary sticky-top">
      <div className="container-fluid">
        <Link className="navbar-brand d-flex align-items-center" to="/">
          <span className="me-2">📈</span>
          <span className="d-none d-sm-inline">Stock Analytics</span>
          <span className="d-sm-none">Analytics</span>
        </Link>
        
        {/* Global navigation items */}
        <div className="navbar-nav me-auto">
          <Link 
            className={`nav-link ${location.pathname === '/realtime' ? 'active' : ''}`}
            to="/realtime"
          >
            <span className="me-1">⚡</span>
            <span className="d-none d-md-inline">Realtime</span>
          </Link>
        </div>
        
        {symbol && (
          <>
            <button 
              className="navbar-toggler" 
              type="button" 
              data-bs-toggle="collapse" 
              data-bs-target="#navbarNav"
              aria-controls="navbarNav" 
              aria-expanded="false" 
              aria-label="Toggle navigation"
            >
              <span className="navbar-toggler-icon"></span>
            </button>
            
            <div className="collapse navbar-collapse" id="navbarNav">
              <ul className="navbar-nav ms-auto">
                <li className="nav-item">
                  <Link 
                    className={`nav-link ${location.pathname.includes('/dashboard/') ? 'active' : ''}`}
                    to={`/dashboard/${symbol}`}
                  >
                    <span className="d-lg-none">📊</span>
                    <span className="d-none d-lg-inline">Charts</span>
                  </Link>
                </li>
                <li className="nav-item">
                  <Link 
                    className={`nav-link ${location.pathname.includes('/kpi/') ? 'active' : ''}`}
                    to={`/kpi/${symbol}`}
                  >
                    <span className="d-lg-none">📈</span>
                    <span className="d-none d-lg-inline">KPI Analysis</span>
                  </Link>
                </li>
                <li className="nav-item">
                  <Link 
                    className={`nav-link ${location.pathname.includes('/macd/') ? 'active' : ''}`}
                    to={`/macd/${symbol}`}
                  >
                    <span className="d-lg-none">📊</span>
                    <span className="d-none d-lg-inline">MACD</span>
                  </Link>
                </li>
              </ul>
            </div>
          </>
        )}
      </div>
    </nav>
  );
}

function App() {
  return (
    <ErrorBoundary>
      <Router>
        <div className="App min-vh-100 d-flex flex-column">
          <Navigation />
          
          <header className="App-header py-3 py-md-4">
            <div className="container">
              <h1 className="h2 h1-md mb-0 text-center">
                <span className="d-none d-md-inline">Stock Analytics Dashboard</span>
                <span className="d-md-none">Stock Analytics</span>
              </h1>
            </div>
          </header>
          
          <main className="flex-grow-1">
            <div className="container-fluid px-2 px-md-3">
              <Routes>
                <Route path="/" element={<StockSearch />} />
                <Route path="/dashboard/:symbol" element={<ChartDashboard />} />
                <Route path="/kpi/:symbol" element={<KPIAnalysis />} />
                <Route path="/macd/:symbol" element={<MACDAnalysis />} />
                <Route path="/realtime" element={<RealtimeQuotes />} />
              </Routes>
            </div>
          </main>
          
          <footer className="bg-light py-3 mt-auto">
            <div className="container text-center">
              <small className="text-muted">
                Stock Analytics Dashboard - Real-time market analysis
              </small>
            </div>
          </footer>
        </div>
      </Router>
    </ErrorBoundary>
  );
}

export default App;