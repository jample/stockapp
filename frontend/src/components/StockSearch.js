import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import LoadingSpinner from './LoadingSpinner';
import ErrorMessage, { APIErrorMessage } from './ErrorMessage';
import { OfflineNotification, useOnlineStatus } from '../utils/offlineDetection';
import { stockApi, classifyError } from '../utils/apiUtils';

const StockSearch = () => {
  const [symbol, setSymbol] = useState('');
  const [period, setPeriod] = useState('1y');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [useCustomDateRange, setUseCustomDateRange] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [searchHistory, setSearchHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [validationError, setValidationError] = useState('');
  const [dateRangeError, setDateRangeError] = useState('');
  const [forceRefresh, setForceRefresh] = useState(false);
  const { isOnline } = useOnlineStatus();

  const navigate = useNavigate();
  const inputRef = useRef(null);
  const suggestionsRef = useRef(null);
  const debounceRef = useRef(null);

  // Available time periods (less than 2 years)
  const timePeriods = [
    { value: '5d', label: '5 Days' },
    { value: '1mo', label: '1 Month' },
    { value: '3mo', label: '3 Months' },
    { value: '6mo', label: '6 Months' },
    { value: '1y', label: '1 Year' },
    { value: 'ytd', label: 'Year to Date' },
    { value: 'custom', label: 'Custom Range' }
  ];

  // Load search history from localStorage on component mount
  useEffect(() => {
    const savedHistory = localStorage.getItem('stockSearchHistory');
    if (savedHistory) {
      try {
        setSearchHistory(JSON.parse(savedHistory));
      } catch (e) {
        console.error('Error parsing search history:', e);
        localStorage.removeItem('stockSearchHistory');
      }
    }

    // Set default end date to today and start date to 1 year ago
    const today = new Date();
    const oneYearAgo = new Date(today);
    oneYearAgo.setFullYear(today.getFullYear() - 1);

    setEndDate(today.toISOString().split('T')[0]);
    setStartDate(oneYearAgo.toISOString().split('T')[0]);
  }, []);

  // Save search history to localStorage whenever it changes
  useEffect(() => {
    if (searchHistory.length > 0) {
      localStorage.setItem('stockSearchHistory', JSON.stringify(searchHistory));
    }
  }, [searchHistory]);

  // Validate stock symbol format
  const validateSymbol = useCallback((value) => {
    const trimmedValue = value.trim();

    if (!trimmedValue) {
      return 'Stock symbol is required';
    }

    if (trimmedValue.length < 1 || trimmedValue.length > 10) {
      return 'Stock symbol must be between 1 and 10 characters';
    }

    if (!/^[A-Za-z0-9.-]+$/.test(trimmedValue)) {
      return 'Stock symbol can only contain letters, numbers, dots, and hyphens';
    }

    return '';
  }, []);

  // Validate date range
  const validateDateRange = useCallback((start, end) => {
    if (!start || !end) {
      return 'Both start and end dates are required';
    }

    const startDate = new Date(start);
    const endDate = new Date(end);
    const today = new Date();
    const twoYearsAgo = new Date(today);
    twoYearsAgo.setFullYear(today.getFullYear() - 2);

    if (startDate >= endDate) {
      return 'Start date must be before end date';
    }

    if (endDate > today) {
      return 'End date cannot be in the future';
    }

    if (startDate < twoYearsAgo) {
      return 'Start date cannot be more than 2 years ago';
    }

    const diffTime = Math.abs(endDate - startDate);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

    if (diffDays > 730) { // ~2 years
      return 'Date range cannot exceed 2 years';
    }

    return '';
  }, []);

  // Debounced search function
  const debouncedSearch = useCallback(async (query) => {
    if (!query.trim() || query.length < 1) {
      setSuggestions([]);
      setShowSuggestions(false);
      return;
    }

    if (!isOnline) {
      setError('You are offline. Please check your connection and try again.');
      return;
    }

    try {
      setLoading(true);
      setError('');

      const response = await stockApi.searchStocks(query.trim(), { limit: 10 });

      setSuggestions(response.data || []);
      setShowSuggestions(true);
      setSelectedIndex(-1);
    } catch (err) {
      console.error('Search error:', err);
      const errorInfo = classifyError(err);
      setError(errorInfo.message);
      setSuggestions([]);
      setShowSuggestions(false);
    } finally {
      setLoading(false);
    }
  }, [isOnline]);

  // Handle input change with debouncing
  const handleInputChange = (e) => {
    const value = e.target.value.toUpperCase();
    setSymbol(value);
    setError('');

    // Real-time validation
    const validationErr = validateSymbol(value);
    setValidationError(validationErr);

    // Clear previous debounce
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
    }

    // Debounce search
    debounceRef.current = setTimeout(() => {
      if (!validationErr) {
        debouncedSearch(value);
      }
    }, 300);
  };

  // Handle input focus
  const handleInputFocus = () => {
    if (symbol.trim()) {
      setShowSuggestions(suggestions.length > 0);
    } else {
      setShowHistory(searchHistory.length > 0);
    }
  };

  // Handle input blur with delay to allow for suggestion clicks
  const handleInputBlur = () => {
    setTimeout(() => {
      setShowSuggestions(false);
      setShowHistory(false);
      setSelectedIndex(-1);
    }, 200);
  };

  // Handle keyboard navigation
  const handleKeyDown = (e) => {
    const items = showSuggestions ? suggestions : (showHistory ? searchHistory : []);

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex(prev => (prev < items.length - 1 ? prev + 1 : prev));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex(prev => (prev > 0 ? prev - 1 : -1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (selectedIndex >= 0 && items[selectedIndex]) {
        const selectedItem = items[selectedIndex];
        const selectedSymbol = typeof selectedItem === 'string' ? selectedItem : selectedItem.symbol;
        handleSymbolSelect(selectedSymbol);
      } else {
        handleSubmit(e);
      }
    } else if (e.key === 'Escape') {
      setShowSuggestions(false);
      setShowHistory(false);
      setSelectedIndex(-1);
      inputRef.current?.blur();
    }
  };

  // Handle period change
  const handlePeriodChange = (e) => {
    const selectedPeriod = e.target.value;
    setPeriod(selectedPeriod);
    setUseCustomDateRange(selectedPeriod === 'custom');
    setDateRangeError('');
  };

  // Handle date changes
  const handleStartDateChange = (e) => {
    setStartDate(e.target.value);
    setDateRangeError('');
  };

  const handleEndDateChange = (e) => {
    setEndDate(e.target.value);
    setDateRangeError('');
  };

  // Build query parameters for navigation
  const buildQueryParams = () => {
    const params = new URLSearchParams();

    if (useCustomDateRange) {
      params.set('startDate', startDate);
      params.set('endDate', endDate);
      params.set('period', 'custom');
    } else {
      params.set('period', period);
    }

    if (forceRefresh) {
      params.set('forceRefresh', 'true');
    }

    return params.toString();
  };

  // Handle suggestion or history item selection
  const handleSymbolSelect = (selectedSymbol) => {
    setSymbol(selectedSymbol);
    setShowSuggestions(false);
    setShowHistory(false);
    setSelectedIndex(-1);
    setValidationError('');

    // Add to search history if not already present
    if (!searchHistory.includes(selectedSymbol)) {
      const newHistory = [selectedSymbol, ...searchHistory.slice(0, 9)]; // Keep max 10 items
      setSearchHistory(newHistory);
    }

    // Navigate to dashboard with query parameters
    const queryParams = buildQueryParams();
    navigate(`/dashboard/${selectedSymbol}${queryParams ? `?${queryParams}` : ''}`);
  };

  // Handle form submission
  const handleSubmit = async (e) => {
    e.preventDefault();

    const trimmedSymbol = symbol.trim();
    if (!trimmedSymbol) return;

    const validationErr = validateSymbol(trimmedSymbol);
    if (validationErr) {
      setValidationError(validationErr);
      return;
    }

    // Validate date range if using custom dates
    if (useCustomDateRange) {
      const dateErr = validateDateRange(startDate, endDate);
      if (dateErr) {
        setDateRangeError(dateErr);
        return;
      }
    }

    if (!isOnline) {
      setError('You are offline. Please check your connection and try again.');
      return;
    }

    setLoading(true);
    setError('');

    try {
      // Validate symbol exists by trying to fetch basic data
      const testPeriod = useCustomDateRange ? '5d' : period;
      await stockApi.getStockData(trimmedSymbol, testPeriod);

      // Add to search history
      if (!searchHistory.includes(trimmedSymbol)) {
        const newHistory = [trimmedSymbol, ...searchHistory.slice(0, 9)];
        setSearchHistory(newHistory);
      }

      // Navigate to dashboard with query parameters
      const queryParams = buildQueryParams();
      navigate(`/dashboard/${trimmedSymbol}${queryParams ? `?${queryParams}` : ''}`);
    } catch (err) {
      console.error('Symbol validation error:', err);
      const errorInfo = classifyError(err);

      if (err.response?.status === 404) {
        setError(`Stock symbol "${trimmedSymbol}" not found. Please check the symbol and try again.`);
      } else {
        setError(errorInfo.message);
      }
    } finally {
      setLoading(false);
    }
  };

  // Clear search history
  const clearHistory = () => {
    setSearchHistory([]);
    localStorage.removeItem('stockSearchHistory');
    setShowHistory(false);
  };

  return (
    <div className="row justify-content-center">
      <div className="col-12 col-sm-10 col-md-8 col-lg-6">
        <div className="stock-search">
          <div className="p-3 p-md-4">
            <h2 className="h4 mb-3 mb-md-4">Stock Analysis Configuration</h2>
            <div className="search-container">
              <form onSubmit={handleSubmit}>
                {/* Stock Symbol Input */}
                <div className="mb-4">
                  <label htmlFor="stock-symbol" className="form-label fw-bold">Stock Symbol</label>
                  <div className="input-container position-relative">
                    <input
                      ref={inputRef}
                      id="stock-symbol"
                      type="text"
                      value={symbol}
                      onChange={handleInputChange}
                      onFocus={handleInputFocus}
                      onBlur={handleInputBlur}
                      onKeyDown={handleKeyDown}
                      placeholder="e.g., AAPL, GOOGL, MSFT"
                      disabled={loading}
                      className={`form-control form-control-lg search-input ${validationError ? 'is-invalid' : ''}`}
                      autoComplete="off"
                      aria-label="Stock symbol search"
                      aria-describedby="symbol-help"
                    />

                    {loading && (
                      <div className="position-absolute top-50 end-0 translate-middle-y me-3">
                        <LoadingSpinner size="small" showMessage={false} inline />
                      </div>
                    )}

                    {/* Suggestions dropdown */}
                    {showSuggestions && suggestions.length > 0 && (
                      <div ref={suggestionsRef} className="suggestions-dropdown position-absolute w-100 bg-white border border-top-0 rounded-bottom shadow-sm" role="listbox" style={{ zIndex: 1050 }}>
                        {suggestions.map((suggestion, index) => (
                          <div
                            key={suggestion.symbol}
                            className={`suggestion-item p-3 border-bottom ${index === selectedIndex ? 'bg-light' : ''} ${index === suggestions.length - 1 ? 'border-bottom-0' : ''}`}
                            onClick={() => handleSymbolSelect(suggestion.symbol)}
                            role="option"
                            aria-selected={index === selectedIndex}
                            style={{ cursor: 'pointer' }}
                          >
                            <div className="d-flex flex-column">
                              <span className="fw-bold text-primary small">{suggestion.symbol}</span>
                              {suggestion.company_name && (
                                <span className="text-muted small text-truncate">{suggestion.company_name}</span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Search history dropdown */}
                    {showHistory && searchHistory.length > 0 && (
                      <div className="history-dropdown position-absolute w-100 bg-white border rounded-bottom shadow-sm" role="listbox" style={{ zIndex: 1050 }}>
                        <div className="d-flex justify-content-between align-items-center p-2 bg-light border-bottom">
                          <span className="small fw-bold text-muted">Recent Searches</span>
                          <button
                            type="button"
                            onClick={clearHistory}
                            className="btn btn-link btn-sm p-0 text-primary"
                            aria-label="Clear search history"
                          >
                            Clear
                          </button>
                        </div>
                        {searchHistory.map((historyItem, index) => (
                          <div
                            key={historyItem}
                            className={`history-item p-3 border-bottom ${index === selectedIndex ? 'bg-light' : ''} ${index === searchHistory.length - 1 ? 'border-bottom-0' : ''}`}
                            onClick={() => handleSymbolSelect(historyItem)}
                            role="option"
                            aria-selected={index === selectedIndex}
                            style={{ cursor: 'pointer', fontFamily: 'monospace' }}
                          >
                            {historyItem}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                  <div id="symbol-help" className="form-text">
                    <small>Enter a stock symbol (e.g., AAPL for Apple Inc.)</small>
                  </div>
                </div>

                {/* Time Period Selection */}
                <div className="mb-4">
                  <label htmlFor="time-period" className="form-label fw-bold">Time Period</label>
                  <select
                    id="time-period"
                    value={period}
                    onChange={handlePeriodChange}
                    disabled={loading}
                    className="form-select form-select-lg"
                    aria-describedby="period-help"
                  >
                    {timePeriods.map(p => (
                      <option key={p.value} value={p.value}>{p.label}</option>
                    ))}
                  </select>
                  <div id="period-help" className="form-text">
                    <small>Select the time period for stock data analysis (maximum 2 years)</small>
                  </div>
                </div>

                {/* Custom Date Range */}
                {useCustomDateRange && (
                  <div className="mb-4">
                    <label className="form-label fw-bold">Custom Date Range</label>
                    <div className="row g-3">
                      <div className="col-md-6">
                        <label htmlFor="start-date" className="form-label">From Date</label>
                        <input
                          id="start-date"
                          type="date"
                          value={startDate}
                          onChange={handleStartDateChange}
                          disabled={loading}
                          className={`form-control ${dateRangeError ? 'is-invalid' : ''}`}
                          max={endDate || new Date().toISOString().split('T')[0]}
                        />
                      </div>
                      <div className="col-md-6">
                        <label htmlFor="end-date" className="form-label">To Date</label>
                        <input
                          id="end-date"
                          type="date"
                          value={endDate}
                          onChange={handleEndDateChange}
                          disabled={loading}
                          className={`form-control ${dateRangeError ? 'is-invalid' : ''}`}
                          min={startDate}
                          max={new Date().toISOString().split('T')[0]}
                        />
                      </div>
                    </div>
                    {dateRangeError && (
                      <div className="invalid-feedback d-block">
                        <small>{dateRangeError}</small>
                      </div>
                    )}
                    <div className="form-text">
                      <small>Select a custom date range (maximum 2 years, cannot be in the future)</small>
                    </div>
                  </div>
                )}

                {/* Force Refresh Option */}
                <div className="mb-4">
                  <div className="form-check">
                    <input
                      className="form-check-input"
                      type="checkbox"
                      id="force-refresh"
                      checked={forceRefresh}
                      onChange={(e) => setForceRefresh(e.target.checked)}
                      disabled={loading}
                    />
                    <label className="form-check-label" htmlFor="force-refresh">
                      <span className="fw-bold">Force Refresh Data</span>
                      <div className="form-text mt-1">
                        <small>Fetch fresh data from the source instead of using cached data. This may take longer but ensures the most up-to-date information.</small>
                      </div>
                    </label>
                  </div>
                </div>

                <div className="d-grid">
                  <button
                    type="submit"
                    disabled={loading || !symbol.trim() || !!validationError || !!dateRangeError}
                    className="btn btn-primary btn-lg"
                  >
                    {loading ? (
                      <>
                        <LoadingSpinner size="small" showMessage={false} inline />
                        <span className="ms-2">Analyzing...</span>
                      </>
                    ) : (
                      'Analyze Stock'
                    )}
                  </button>
                </div>
              </form>

              {/* Validation error */}
              {validationError && (
                <div className="alert alert-danger mt-3 mb-0" role="alert">
                  <small>{validationError}</small>
                </div>
              )}

              {/* Offline notification */}
              <OfflineNotification
                className="mt-3 mb-0"
                onRetry={() => {
                  if (symbol.trim()) {
                    debouncedSearch(symbol.trim());
                  }
                }}
              />

              {/* General error */}
              {error && (
                <APIErrorMessage
                  error={error}
                  onRetry={() => {
                    if (symbol.trim()) {
                      debouncedSearch(symbol.trim());
                    }
                  }}
                  onDismiss={() => setError('')}
                  className="mt-3 mb-0"
                />
              )}

              <div className="form-text mt-3 text-start">
                <small>Configure your stock analysis parameters above. The system will fetch and analyze data according to your specifications.</small>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StockSearch;