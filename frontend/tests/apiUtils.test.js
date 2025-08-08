import axios from 'axios';
import { apiRequestWithRetry, stockApi, classifyError, createApiClient } from '../src/utils/apiUtils';

// Mock axios
jest.mock('axios');
const mockedAxios = axios;

// Mock axios.create
mockedAxios.create = jest.fn((config = {}) => ({
  defaults: { timeout: 10000, ...config },
  interceptors: {
    request: { handlers: [{}], use: jest.fn() },
    response: { handlers: [{}], use: jest.fn() }
  }
}));

// Mock console methods to avoid noise in tests
const originalConsoleWarn = console.warn;
const originalConsoleDebug = console.debug;
const originalConsoleError = console.error;

beforeEach(() => {
  jest.clearAllMocks();
  console.warn = jest.fn();
  console.debug = jest.fn();
  console.error = jest.fn();
});

afterEach(() => {
  console.warn = originalConsoleWarn;
  console.debug = originalConsoleDebug;
  console.error = originalConsoleError;
});

describe('apiRequestWithRetry', () => {
  test('succeeds on first attempt', async () => {
    const mockResponse = { data: 'success' };
    mockedAxios.mockResolvedValueOnce(mockResponse);

    const result = await apiRequestWithRetry({ url: '/test' });

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledTimes(1);
  });

  test('retries on retryable error and eventually succeeds', async () => {
    const mockError = { response: { status: 500 } };
    const mockResponse = { data: 'success' };
    
    mockedAxios
      .mockRejectedValueOnce(mockError)
      .mockRejectedValueOnce(mockError)
      .mockResolvedValueOnce(mockResponse);

    const result = await apiRequestWithRetry({ url: '/test' });

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledTimes(3);
  });

  test('fails after max retries', async () => {
    const mockError = { response: { status: 500 } };
    mockedAxios.mockRejectedValue(mockError);

    await expect(apiRequestWithRetry({ url: '/test' }, { maxRetries: 2 }))
      .rejects.toBe(mockError);

    expect(mockedAxios).toHaveBeenCalledTimes(3); // 1 initial + 2 retries
  });

  test('does not retry on non-retryable error', async () => {
    const mockError = { response: { status: 404 } };
    mockedAxios.mockRejectedValueOnce(mockError);

    await expect(apiRequestWithRetry({ url: '/test' }))
      .rejects.toBe(mockError);

    expect(mockedAxios).toHaveBeenCalledTimes(1);
  });

  test('retries on network errors', async () => {
    const mockError = { code: 'ECONNRESET' };
    const mockResponse = { data: 'success' };
    
    mockedAxios
      .mockRejectedValueOnce(mockError)
      .mockResolvedValueOnce(mockResponse);

    const result = await apiRequestWithRetry({ url: '/test' });

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledTimes(2);
  });

  test('retries on timeout errors', async () => {
    const mockError = { code: 'ECONNABORTED', message: 'timeout of 5000ms exceeded' };
    const mockResponse = { data: 'success' };
    
    mockedAxios
      .mockRejectedValueOnce(mockError)
      .mockResolvedValueOnce(mockResponse);

    const result = await apiRequestWithRetry({ url: '/test' });

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledTimes(2);
  });

  test('uses custom retry configuration', async () => {
    const mockError = { response: { status: 500 } };
    mockedAxios.mockRejectedValue(mockError);

    const customConfig = { maxRetries: 1, baseDelay: 100 };

    await expect(apiRequestWithRetry({ url: '/test' }, customConfig))
      .rejects.toBe(mockError);

    expect(mockedAxios).toHaveBeenCalledTimes(2); // 1 initial + 1 retry
  });
});

describe('stockApi', () => {
  test('searchStocks makes correct API call', async () => {
    const mockResponse = { data: [{ symbol: 'AAPL' }] };
    mockedAxios.mockResolvedValueOnce(mockResponse);

    const result = await stockApi.searchStocks('AAPL', { limit: 5 });

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledWith({
      method: 'GET',
      url: '/api/stocks/search',
      params: { query: 'AAPL', limit: 5 },
      timeout: 5000
    });
  });

  test('getStockData makes correct API call', async () => {
    const mockResponse = { data: { symbol: 'AAPL', data: [] } };
    mockedAxios.mockResolvedValueOnce(mockResponse);

    const result = await stockApi.getStockData('AAPL', '1y');

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledWith({
      method: 'GET',
      url: '/api/stocks/AAPL/data',
      params: { period: '1y' },
      timeout: 15000
    });
  });

  test('getKPIAnalysis makes correct API call with array indicators', async () => {
    const mockResponse = { data: { indicators: {} } };
    mockedAxios.mockResolvedValueOnce(mockResponse);

    const indicators = ['macd', 'rsi'];
    const result = await stockApi.getKPIAnalysis('AAPL', indicators);

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledWith({
      method: 'GET',
      url: '/api/analytics/AAPL/kpi',
      params: { indicators: 'macd,rsi' },
      timeout: 20000
    });
  });

  test('getKPIAnalysis makes correct API call with string indicators', async () => {
    const mockResponse = { data: { indicators: {} } };
    mockedAxios.mockResolvedValueOnce(mockResponse);

    const result = await stockApi.getKPIAnalysis('AAPL', 'macd,rsi');

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledWith({
      method: 'GET',
      url: '/api/analytics/AAPL/kpi',
      params: { indicators: 'macd,rsi' },
      timeout: 20000
    });
  });

  test('refreshStockData makes correct API call', async () => {
    const mockResponse = { data: { success: true } };
    mockedAxios.mockResolvedValueOnce(mockResponse);

    const result = await stockApi.refreshStockData('AAPL');

    expect(result).toBe(mockResponse);
    expect(mockedAxios).toHaveBeenCalledWith({
      method: 'POST',
      url: '/api/stocks/AAPL/refresh',
      timeout: 30000
    });
  });
});

describe('classifyError', () => {
  // Mock navigator.onLine
  const originalOnLine = navigator.onLine;
  
  afterEach(() => {
    Object.defineProperty(navigator, 'onLine', {
      writable: true,
      value: originalOnLine
    });
  });

  test('classifies offline error', () => {
    Object.defineProperty(navigator, 'onLine', {
      writable: true,
      value: false
    });

    const result = classifyError({});
    expect(result).toEqual({ type: 'offline', message: 'You are currently offline' });
  });

  test('classifies timeout error', () => {
    const error = { code: 'ECONNABORTED' };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'timeout', message: 'Request timed out' });
  });

  test('classifies 404 error', () => {
    const error = { response: { status: 404 } };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'not_found', message: 'Resource not found' });
  });

  test('classifies 429 error', () => {
    const error = { response: { status: 429 } };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'rate_limit', message: 'Too many requests' });
  });

  test('classifies 500 error', () => {
    const error = { response: { status: 500 } };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'server_error', message: 'Server error' });
  });

  test('classifies 400 error', () => {
    const error = { response: { status: 400 } };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'client_error', message: 'Request error' });
  });

  test('classifies network error', () => {
    const error = { code: 'ENOTFOUND' };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'network', message: 'Network error' });
  });

  test('classifies unknown error', () => {
    const error = { message: 'Unknown error' };
    const result = classifyError(error);
    expect(result).toEqual({ type: 'unknown', message: 'Unknown error' });
  });
});

describe('createApiClient', () => {
  test('creates axios instance with default config', () => {
    const client = createApiClient();
    expect(client.defaults.timeout).toBe(10000);
  });

  test('creates axios instance with custom config', () => {
    const customConfig = { timeout: 5000, baseURL: '/api' };
    const client = createApiClient(customConfig);
    expect(client.defaults.timeout).toBe(5000);
    expect(client.defaults.baseURL).toBe('/api');
  });

  test('has request and response interceptors', () => {
    const client = createApiClient();
    expect(client.interceptors.request.handlers).toHaveLength(1);
    expect(client.interceptors.response.handlers).toHaveLength(1);
  });
});