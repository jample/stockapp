import React from 'react';
import axios from 'axios';

// Default retry configuration
const DEFAULT_RETRY_CONFIG = {
  maxRetries: 3,
  baseDelay: 1000, // 1 second
  maxDelay: 10000, // 10 seconds
  backoffFactor: 2,
  retryableStatuses: [408, 429, 500, 502, 503, 504],
  retryableErrors: ['ECONNABORTED', 'ENOTFOUND', 'ECONNRESET', 'ETIMEDOUT']
};

// Sleep utility for delays
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

// Calculate delay with exponential backoff and jitter
const calculateDelay = (attempt, config) => {
  const exponentialDelay = config.baseDelay * Math.pow(config.backoffFactor, attempt - 1);
  const jitter = Math.random() * 0.1 * exponentialDelay; // Add 10% jitter
  return Math.min(exponentialDelay + jitter, config.maxDelay);
};

// Check if error is retryable
const isRetryableError = (error, config) => {
  // Network errors
  if (error.code && config.retryableErrors.includes(error.code)) {
    return true;
  }
  
  // HTTP status codes
  if (error.response?.status && config.retryableStatuses.includes(error.response.status)) {
    return true;
  }
  
  // Timeout errors
  if (error.code === 'ECONNABORTED' && error.message.includes('timeout')) {
    return true;
  }
  
  return false;
};

// API request with retry logic
export const apiRequestWithRetry = async (requestConfig, retryConfig = {}) => {
  const config = { ...DEFAULT_RETRY_CONFIG, ...retryConfig };
  let lastError;
  
  for (let attempt = 1; attempt <= config.maxRetries + 1; attempt++) {
    try {
      const response = await axios(requestConfig);
      return response;
    } catch (error) {
      lastError = error;
      
      // Don't retry on last attempt or non-retryable errors
      if (attempt === config.maxRetries + 1 || !isRetryableError(error, config)) {
        throw error;
      }
      
      // Calculate delay and wait
      const delay = calculateDelay(attempt, config);
      console.warn(`API request failed (attempt ${attempt}/${config.maxRetries + 1}). Retrying in ${delay}ms...`, error.message);
      
      await sleep(delay);
    }
  }
  
  throw lastError;
};

// Create axios instance with default configuration
export const createApiClient = (baseConfig = {}) => {
  const client = axios.create({
    timeout: 10000,
    ...baseConfig
  });
  
  // Add request interceptor for logging
  client.interceptors.request.use(
    (config) => {
      console.debug('API Request:', config.method?.toUpperCase(), config.url);
      return config;
    },
    (error) => {
      console.error('API Request Error:', error);
      return Promise.reject(error);
    }
  );
  
  // Add response interceptor for logging
  client.interceptors.response.use(
    (response) => {
      console.debug('API Response:', response.status, response.config.url);
      return response;
    },
    (error) => {
      console.error('API Response Error:', error.response?.status, error.config?.url, error.message);
      return Promise.reject(error);
    }
  );
  
  return client;
};

// Stock API specific methods with retry logic
export const stockApi = {
  // Search stocks with retry
  searchStocks: async (query, options = {}) => {
    const { limit = 10, ...retryConfig } = options;
    
    return apiRequestWithRetry({
      method: 'GET',
      url: '/api/stocks/search',
      params: { query, limit },
      timeout: 5000
    }, retryConfig);
  },
  
  // Get stock data with retry
  getStockData: async (symbol, period = '1y', options = {}) => {
    const { forceRefresh, ...retryOptions } = options;
    const params = { period };
    
    if (forceRefresh) {
      params.force_refresh = true;
    }
    
    return apiRequestWithRetry({
      method: 'GET',
      url: `/api/stocks/${symbol}/data`,
      params: params,
      timeout: 15000
    }, retryOptions);
  },
  
  // Get KPI analysis with retry
  getKPIAnalysis: async (symbol, indicators = [], options = {}) => {
    const { forceRefresh, ...retryOptions } = options;
    const indicatorString = Array.isArray(indicators) ? indicators.join(',') : indicators;
    const params = { indicators: indicatorString };
    
    if (forceRefresh) {
      params.force_refresh = true;
    }
    
    return apiRequestWithRetry({
      method: 'GET',
      url: `/api/analytics/${symbol}/kpi`,
      params: params,
      timeout: 20000
    }, retryOptions);
  },
  
  // Refresh stock data with retry
  refreshStockData: async (symbol, options = {}) => {
    return apiRequestWithRetry({
      method: 'POST',
      url: `/api/stocks/${symbol}/refresh`,
      timeout: 30000
    }, options);
  },

  // Get realtime quotes for multiple symbols
  getRealtimeQuotes: async (symbols, options = {}) => {
    const { ...retryOptions } = options;
    
    // Convert array to comma-separated string if needed
    const symbolsParam = Array.isArray(symbols) ? symbols.join(',') : symbols;
    
    return apiRequestWithRetry({
      method: 'GET',
      url: '/api/stocks/realtime',
      params: { symbols: symbolsParam },
      timeout: 30000
    }, retryOptions);
  },

  // MACD Analysis endpoints
  calculateMACD: async (symbol, parameters = {}, options = {}) => {
    const { forceRefresh, ...retryOptions } = options;
    const requestData = {
      fast_period: parameters.fastPeriod || 12,
      slow_period: parameters.slowPeriod || 26,
      signal_period: parameters.signalPeriod || 9,
      force_update: forceRefresh || false
    };

    return apiRequestWithRetry({
      method: 'POST',
      url: `/api/macd/${symbol}/calculate`,
      data: requestData,
      timeout: 20000
    }, retryOptions);
  },

  getMACDAnalysis: async (symbol, parameters = {}, options = {}) => {
    const { includeDataPoints = false, ...retryOptions } = options;
    const params = {
      fast_period: parameters.fastPeriod || 12,
      slow_period: parameters.slowPeriod || 26,
      signal_period: parameters.signalPeriod || 9,
      include_data_points: includeDataPoints
    };

    return apiRequestWithRetry({
      method: 'GET',
      url: `/api/macd/${symbol}`,
      params: params,
      timeout: 15000
    }, retryOptions);
  },

  getMACDSignal: async (symbol, parameters = {}, options = {}) => {
    const params = {
      fast_period: parameters.fastPeriod || 12,
      slow_period: parameters.slowPeriod || 26,
      signal_period: parameters.signalPeriod || 9
    };

    return apiRequestWithRetry({
      method: 'GET',
      url: `/api/macd/${symbol}/signal`,
      params: params,
      timeout: 10000
    }, options);
  },

  listMACDSymbols: async (options = {}) => {
    return apiRequestWithRetry({
      method: 'GET',
      url: '/api/macd/',
      timeout: 5000
    }, options);
  },

  deleteMACDAnalysis: async (symbol, parameters = {}, options = {}) => {
    const params = {
      fast_period: parameters.fastPeriod || 12,
      slow_period: parameters.slowPeriod || 26,
      signal_period: parameters.signalPeriod || 9
    };

    return apiRequestWithRetry({
      method: 'DELETE',
      url: `/api/macd/${symbol}`,
      params: params,
      timeout: 10000
    }, options);
  }
};

// Error classification utilities
export const classifyError = (error) => {
  if (!navigator.onLine) {
    return { type: 'offline', message: 'You are currently offline' };
  }
  
  if (error.code === 'ECONNABORTED') {
    return { type: 'timeout', message: 'Request timed out' };
  }
  
  if (error.response) {
    const status = error.response.status;
    
    if (status === 404) {
      return { type: 'not_found', message: 'Resource not found' };
    }
    
    if (status === 429) {
      return { type: 'rate_limit', message: 'Too many requests' };
    }
    
    if (status >= 500) {
      return { type: 'server_error', message: 'Server error' };
    }
    
    if (status >= 400) {
      return { type: 'client_error', message: 'Request error' };
    }
  }
  
  if (error.code && ['ENOTFOUND', 'ECONNRESET', 'ETIMEDOUT'].includes(error.code)) {
    return { type: 'network', message: 'Network error' };
  }
  
  return { type: 'unknown', message: 'Unknown error' };
};

// Hook for managing API state with retry
export const useApiState = (initialState = null) => {
  const [data, setData] = React.useState(initialState);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState(null);
  const [retryCount, setRetryCount] = React.useState(0);
  
  const execute = async (apiCall, ...args) => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await apiCall(...args);
      setData(response.data);
      setRetryCount(0);
      return response.data;
    } catch (err) {
      setError(err);
      throw err;
    } finally {
      setLoading(false);
    }
  };
  
  const retry = async (apiCall, ...args) => {
    setRetryCount(prev => prev + 1);
    return execute(apiCall, ...args);
  };
  
  const reset = () => {
    setData(initialState);
    setLoading(false);
    setError(null);
    setRetryCount(0);
  };
  
  return {
    data,
    loading,
    error,
    retryCount,
    execute,
    retry,
    reset
  };
};

export default apiRequestWithRetry;