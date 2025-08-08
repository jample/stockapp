import React from 'react';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { renderHook } from '@testing-library/react';
import { 
  useOnlineStatus, 
  useConnectionStatus, 
  OfflineNotification, 
  ConnectionQualityIndicator,
  shouldRetryRequest 
} from '../src/utils/offlineDetection';

// Mock navigator properties
const mockNavigator = (onLine = true, connection = null) => {
  Object.defineProperty(navigator, 'onLine', {
    writable: true,
    value: onLine
  });

  if (connection) {
    Object.defineProperty(navigator, 'connection', {
      writable: true,
      value: connection
    });
  }
};

// Mock window event listeners
const mockEventListeners = () => {
  const listeners = {};
  
  window.addEventListener = jest.fn((event, callback) => {
    if (!listeners[event]) listeners[event] = [];
    listeners[event].push(callback);
  });
  
  window.removeEventListener = jest.fn((event, callback) => {
    if (listeners[event]) {
      listeners[event] = listeners[event].filter(cb => cb !== callback);
    }
  });

  return {
    trigger: (event) => {
      if (listeners[event]) {
        listeners[event].forEach(callback => callback());
      }
    }
  };
};

describe('useOnlineStatus', () => {
  let eventTrigger;

  beforeEach(() => {
    eventTrigger = mockEventListeners();
    mockNavigator(true);
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  test('returns initial online status', () => {
    mockNavigator(true);
    const { result } = renderHook(() => useOnlineStatus());
    
    expect(result.current.isOnline).toBe(true);
    expect(result.current.wasOffline).toBe(false);
  });

  test('returns initial offline status', () => {
    mockNavigator(false);
    const { result } = renderHook(() => useOnlineStatus());
    
    expect(result.current.isOnline).toBe(false);
    expect(result.current.wasOffline).toBe(false);
  });

  test('updates status when going offline', () => {
    mockNavigator(true);
    const { result } = renderHook(() => useOnlineStatus());
    
    expect(result.current.isOnline).toBe(true);
    
    act(() => {
      mockNavigator(false);
      eventTrigger.trigger('offline');
    });
    
    expect(result.current.isOnline).toBe(false);
    expect(result.current.wasOffline).toBe(true);
  });

  test('updates status when coming back online', () => {
    mockNavigator(false);
    const { result } = renderHook(() => useOnlineStatus());
    
    act(() => {
      mockNavigator(false);
      eventTrigger.trigger('offline');
    });
    
    expect(result.current.wasOffline).toBe(true);
    
    act(() => {
      mockNavigator(true);
      eventTrigger.trigger('online');
    });
    
    expect(result.current.isOnline).toBe(true);
    expect(result.current.wasOffline).toBe(false);
  });

  test('cleans up event listeners on unmount', () => {
    const { unmount } = renderHook(() => useOnlineStatus());
    
    unmount();
    
    expect(window.removeEventListener).toHaveBeenCalledWith('online', expect.any(Function));
    expect(window.removeEventListener).toHaveBeenCalledWith('offline', expect.any(Function));
  });
});

describe('useConnectionStatus', () => {
  let eventTrigger;

  beforeEach(() => {
    eventTrigger = mockEventListeners();
    mockNavigator(true);
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  test('returns initial connection status', () => {
    const mockConnection = {
      type: 'wifi',
      effectiveType: '4g',
      downlink: 10,
      rtt: 50,
      saveData: false,
      addEventListener: jest.fn(),
      removeEventListener: jest.fn()
    };
    
    mockNavigator(true, mockConnection);
    const { result } = renderHook(() => useConnectionStatus());
    
    expect(result.current.isOnline).toBe(true);
    expect(result.current.connectionType).toBe('wifi');
    expect(result.current.effectiveType).toBe('4g');
    expect(result.current.downlink).toBe(10);
    expect(result.current.rtt).toBe(50);
    expect(result.current.saveData).toBe(false);
  });

  test('handles missing connection API', () => {
    mockNavigator(true, null);
    const { result } = renderHook(() => useConnectionStatus());
    
    expect(result.current.isOnline).toBe(true);
    expect(result.current.connectionType).toBe('unknown');
    expect(result.current.effectiveType).toBe('unknown');
    expect(result.current.downlink).toBe(0);
    expect(result.current.rtt).toBe(0);
  });
});

describe('OfflineNotification', () => {
  beforeEach(() => {
    mockNavigator(true);
    mockEventListeners();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  test('does not render when online', () => {
    mockNavigator(true);
    render(<OfflineNotification />);
    
    expect(screen.queryByTestId('offline-notification')).not.toBeInTheDocument();
  });

  test('renders when offline', () => {
    mockNavigator(false);
    render(<OfflineNotification />);
    
    expect(screen.getByTestId('offline-notification')).toBeInTheDocument();
    expect(screen.getByText("You're Offline")).toBeInTheDocument();
  });

  test('shows retry button when onRetry is provided and offline', () => {
    mockNavigator(false);
    const onRetry = jest.fn();
    render(<OfflineNotification onRetry={onRetry} />);
    
    const retryButton = screen.getByTestId('offline-retry-button');
    expect(retryButton).toBeInTheDocument();
    
    fireEvent.click(retryButton);
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  test('can be dismissed', () => {
    mockNavigator(false);
    render(<OfflineNotification />);
    
    const dismissButton = screen.getByTestId('offline-dismiss-button');
    fireEvent.click(dismissButton);
    
    expect(screen.queryByTestId('offline-notification')).not.toBeInTheDocument();
  });

  test('shows back online message temporarily', async () => {
    mockNavigator(false);
    const { rerender } = render(<OfflineNotification />);
    
    expect(screen.getByText("You're Offline")).toBeInTheDocument();
    
    // Simulate coming back online
    mockNavigator(true);
    rerender(<OfflineNotification />);
    
    expect(screen.getByText('Back Online!')).toBeInTheDocument();
    
    // Should disappear after timeout (mocked)
    await act(async () => {
      await new Promise(resolve => setTimeout(resolve, 3100));
    });
  });

  test('applies custom className', () => {
    mockNavigator(false);
    const customClass = 'custom-notification-class';
    render(<OfflineNotification className={customClass} />);
    
    expect(screen.getByTestId('offline-notification')).toHaveClass(customClass);
  });
});

describe('ConnectionQualityIndicator', () => {
  beforeEach(() => {
    mockEventListeners();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  test('shows offline status when offline', () => {
    mockNavigator(false);
    render(<ConnectionQualityIndicator />);
    
    expect(screen.getByTestId('connection-quality')).toBeInTheDocument();
    expect(screen.getByText('Offline')).toBeInTheDocument();
    expect(screen.getByText('Offline')).toHaveClass('bg-danger');
  });

  test('shows excellent quality for 4g connection', () => {
    const mockConnection = {
      effectiveType: '4g',
      downlink: 15,
      rtt: 50,
      addEventListener: jest.fn(),
      removeEventListener: jest.fn()
    };
    
    mockNavigator(true, mockConnection);
    render(<ConnectionQualityIndicator />);
    
    expect(screen.getByText('Excellent')).toBeInTheDocument();
    expect(screen.getByText('Excellent')).toHaveClass('bg-success');
    expect(screen.getByText(/4G.*15Mbps.*50ms/)).toBeInTheDocument();
  });

  test('shows good quality for 3g connection', () => {
    const mockConnection = {
      effectiveType: '3g',
      downlink: 2,
      rtt: 200,
      addEventListener: jest.fn(),
      removeEventListener: jest.fn()
    };
    
    mockNavigator(true, mockConnection);
    render(<ConnectionQualityIndicator />);
    
    expect(screen.getByText('Good')).toBeInTheDocument();
    expect(screen.getByText('Good')).toHaveClass('bg-info');
  });

  test('shows poor quality for slow connection', () => {
    const mockConnection = {
      effectiveType: '2g',
      downlink: 0.5,
      rtt: 800,
      addEventListener: jest.fn(),
      removeEventListener: jest.fn()
    };
    
    mockNavigator(true, mockConnection);
    render(<ConnectionQualityIndicator />);
    
    expect(screen.getByText('Poor')).toBeInTheDocument();
    expect(screen.getByText('Poor')).toHaveClass('bg-warning');
  });

  test('applies custom className', () => {
    mockNavigator(true);
    const customClass = 'custom-quality-class';
    render(<ConnectionQualityIndicator className={customClass} />);
    
    expect(screen.getByTestId('connection-quality')).toHaveClass(customClass);
  });
});

describe('shouldRetryRequest', () => {
  test('returns false when offline', () => {
    const connectionStatus = { isOnline: false };
    const error = { response: { status: 500 } };
    
    const result = shouldRetryRequest(error, connectionStatus);
    expect(result).toBe(false);
  });

  test('returns false for client errors (4xx)', () => {
    const connectionStatus = { isOnline: true };
    const error = { response: { status: 404 } };
    
    const result = shouldRetryRequest(error, connectionStatus);
    expect(result).toBe(false);
  });

  test('returns true for server errors (5xx)', () => {
    const connectionStatus = { isOnline: true };
    const error = { response: { status: 500 } };
    
    const result = shouldRetryRequest(error, connectionStatus);
    expect(result).toBe(true);
  });

  test('returns true for network errors', () => {
    const connectionStatus = { isOnline: true };
    const error = { code: 'ECONNABORTED' };
    
    const result = shouldRetryRequest(error, connectionStatus);
    expect(result).toBe(true);
  });

  test('returns true for connection errors', () => {
    const connectionStatus = { isOnline: true };
    const error = { code: 'ENOTFOUND' };
    
    const result = shouldRetryRequest(error, connectionStatus);
    expect(result).toBe(true);
  });

  test('returns false for other errors', () => {
    const connectionStatus = { isOnline: true };
    const error = { message: 'Some other error' };
    
    const result = shouldRetryRequest(error, connectionStatus);
    expect(result).toBe(false);
  });
});