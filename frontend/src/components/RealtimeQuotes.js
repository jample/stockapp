import React, { useState, useEffect, useCallback } from 'react';
import { stockApi } from '../utils/apiUtils';
import LoadingSpinner from './LoadingSpinner';
import ErrorMessage from './ErrorMessage';

const RealtimeQuotes = () => {
  const [quotes, setQuotes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [symbols, setSymbols] = useState('AAPL,GOOGL,MSFT,TSLA');
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [refreshInterval, setRefreshInterval] = useState(30); // seconds
  const [lastUpdate, setLastUpdate] = useState(null);

  const fetchQuotes = useCallback(async () => {
    if (!symbols.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const response = await stockApi.getRealtimeQuotes(symbols);
      setQuotes(response.data.data || []);
      setLastUpdate(new Date());
    } catch (err) {
      setError(err.message || 'Failed to fetch realtime quotes');
      console.error('Error fetching realtime quotes:', err);
    } finally {
      setLoading(false);
    }
  }, [symbols]);

  // Auto-refresh effect
  useEffect(() => {
    let intervalId;
    
    if (autoRefresh && refreshInterval > 0) {
      intervalId = setInterval(fetchQuotes, refreshInterval * 1000);
    }

    return () => {
      if (intervalId) {
        clearInterval(intervalId);
      }
    };
  }, [autoRefresh, refreshInterval, fetchQuotes]);

  const handleSymbolsChange = (e) => {
    setSymbols(e.target.value);
  };

  const handleRefreshIntervalChange = (e) => {
    setRefreshInterval(parseInt(e.target.value));
  };

  const formatPrice = (price) => {
    return price ? `$${price.toFixed(2)}` : 'N/A';
  };

  const formatChange = (change, changePercent) => {
    if (change === null || changePercent === null) return 'N/A';
    
    const sign = change >= 0 ? '+' : '';
    const className = change >= 0 ? 'text-success' : 'text-danger';
    
    return (
      <span className={className}>
        {sign}{change.toFixed(2)} ({sign}{changePercent.toFixed(2)}%)
      </span>
    );
  };

  const formatVolume = (volume) => {
    if (!volume) return 'N/A';
    return volume.toLocaleString();
  };

  const formatMarketCap = (marketCap) => {
    if (!marketCap) return 'N/A';
    
    if (marketCap >= 1e12) {
      return `$${(marketCap / 1e12).toFixed(2)}T`;
    } else if (marketCap >= 1e9) {
      return `$${(marketCap / 1e9).toFixed(2)}B`;
    } else if (marketCap >= 1e6) {
      return `$${(marketCap / 1e6).toFixed(2)}M`;
    }
    return `$${marketCap.toLocaleString()}`;
  };

  return (
    <div className="container-fluid py-4">
      <div className="row">
        <div className="col-12">
          <div className="card">
            <div className="card-header">
              <h3 className="card-title mb-0">📈 Realtime Stock Quotes</h3>
            </div>
            <div className="card-body">
              {/* Controls */}
              <div className="row mb-4">
                <div className="col-md-6">
                  <label htmlFor="symbols" className="form-label">
                    Stock Symbols (comma-separated):
                  </label>
                  <input
                    type="text"
                    id="symbols"
                    className="form-control"
                    value={symbols}
                    onChange={handleSymbolsChange}
                    placeholder="AAPL,GOOGL,MSFT,TSLA"
                  />
                  <small className="form-text text-muted">
                    Enter stock symbols separated by commas (max 50 symbols)
                  </small>
                </div>
                <div className="col-md-3">
                  <label htmlFor="refreshInterval" className="form-label">
                    Refresh Interval (seconds):
                  </label>
                  <select
                    id="refreshInterval"
                    className="form-select"
                    value={refreshInterval}
                    onChange={handleRefreshIntervalChange}
                  >
                    <option value={10}>10 seconds</option>
                    <option value={30}>30 seconds</option>
                    <option value={60}>1 minute</option>
                    <option value={300}>5 minutes</option>
                  </select>
                </div>
                <div className="col-md-3 d-flex align-items-end">
                  <div className="form-check me-3">
                    <input
                      className="form-check-input"
                      type="checkbox"
                      id="autoRefresh"
                      checked={autoRefresh}
                      onChange={(e) => setAutoRefresh(e.target.checked)}
                    />
                    <label className="form-check-label" htmlFor="autoRefresh">
                      Auto Refresh
                    </label>
                  </div>
                  <button
                    className="btn btn-primary"
                    onClick={fetchQuotes}
                    disabled={loading}
                  >
                    {loading ? 'Fetching...' : 'Refresh Now'}
                  </button>
                </div>
              </div>

              {/* Last Update Info */}
              {lastUpdate && (
                <div className="alert alert-info">
                  <small>
                    Last updated: {lastUpdate.toLocaleTimeString()}
                    {autoRefresh && ` (Auto-refresh every ${refreshInterval}s)`}
                  </small>
                </div>
              )}

              {/* Loading State */}
              {loading && <LoadingSpinner message="Fetching realtime quotes..." />}

              {/* Error State */}
              {error && <ErrorMessage message={error} />}

              {/* Quotes Table */}
              {quotes.length > 0 && (
                <div className="table-responsive">
                  <table className="table table-striped table-hover">
                    <thead className="table-dark">
                      <tr>
                        <th>Symbol</th>
                        <th>Company</th>
                        <th>Price</th>
                        <th>Change</th>
                        <th>Volume</th>
                        <th>Market Cap</th>
                        <th>Day Range</th>
                        <th>Exchange</th>
                      </tr>
                    </thead>
                    <tbody>
                      {quotes.map((quote, index) => (
                        <tr key={`${quote.symbol}-${index}`}>
                          <td>
                            <strong>{quote.symbol}</strong>
                          </td>
                          <td>
                            <small>{quote.company_name || 'N/A'}</small>
                          </td>
                          <td>
                            {quote.error ? (
                              <span className="text-danger">Error</span>
                            ) : (
                              <strong>{formatPrice(quote.current_price)}</strong>
                            )}
                          </td>
                          <td>
                            {quote.error ? (
                              <small className="text-muted">{quote.error}</small>
                            ) : (
                              formatChange(quote.price_change, quote.price_change_percent)
                            )}
                          </td>
                          <td>
                            <small>{formatVolume(quote.volume)}</small>
                          </td>
                          <td>
                            <small>{formatMarketCap(quote.market_cap)}</small>
                          </td>
                          <td>
                            <small>
                              {quote.day_low && quote.day_high
                                ? `${formatPrice(quote.day_low)} - ${formatPrice(quote.day_high)}`
                                : 'N/A'}
                            </small>
                          </td>
                          <td>
                            <small>
                              {quote.exchange || 'N/A'}
                              {quote.currency && ` (${quote.currency})`}
                            </small>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* No Data State */}
              {!loading && !error && quotes.length === 0 && symbols.trim() && (
                <div className="alert alert-warning">
                  <p className="mb-0">
                    No quotes available. Click "Refresh Now" to fetch data for the specified symbols.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RealtimeQuotes;