import { useState, useEffect } from 'react';

// Custom hook for online/offline detection
export const useOnlineStatus = () => {
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [wasOffline, setWasOffline] = useState(false);

  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      if (wasOffline) {
        // User came back online after being offline
        console.log('Connection restored');
        setWasOffline(false);
      }
    };

    const handleOffline = () => {
      setIsOnline(false);
      setWasOffline(true);
      console.log('Connection lost');
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [wasOffline]);

  return { isOnline, wasOffline };
};

// Enhanced online status with connection quality detection
export const useConnectionStatus = () => {
  const [connectionStatus, setConnectionStatus] = useState({
    isOnline: navigator.onLine,
    connectionType: 'unknown',
    effectiveType: 'unknown',
    downlink: 0,
    rtt: 0,
    saveData: false
  });

  useEffect(() => {
    const updateConnectionStatus = () => {
      const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
      
      setConnectionStatus(prev => ({
        ...prev,
        isOnline: navigator.onLine,
        connectionType: connection?.type || 'unknown',
        effectiveType: connection?.effectiveType || 'unknown',
        downlink: connection?.downlink || 0,
        rtt: connection?.rtt || 0,
        saveData: connection?.saveData || false
      }));
    };

    const handleOnline = () => {
      updateConnectionStatus();
      console.log('Connection restored');
    };

    const handleOffline = () => {
      updateConnectionStatus();
      console.log('Connection lost');
    };

    const handleConnectionChange = () => {
      updateConnectionStatus();
      console.log('Connection changed');
    };

    // Initial update
    updateConnectionStatus();

    // Event listeners
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    
    const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    if (connection) {
      connection.addEventListener('change', handleConnectionChange);
    }

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
      
      if (connection) {
        connection.removeEventListener('change', handleConnectionChange);
      }
    };
  }, []);

  return connectionStatus;
};

// Offline notification component
export const OfflineNotification = ({ className = '', onRetry }) => {
  const { isOnline, wasOffline } = useOnlineStatus();
  const [showNotification, setShowNotification] = useState(!isOnline);

  useEffect(() => {
    if (!isOnline) {
      setShowNotification(true);
    } else if (wasOffline) {
      // Show "back online" message briefly
      setShowNotification(true);
      const timer = setTimeout(() => {
        setShowNotification(false);
      }, 3000);
      return () => clearTimeout(timer);
    }
  }, [isOnline, wasOffline]);

  if (!showNotification) return null;

  return (
    <div 
      className={`alert ${isOnline ? 'alert-success' : 'alert-warning'} alert-dismissible fade show ${className}`}
      role="alert"
      data-testid="offline-notification"
    >
      <div className="d-flex align-items-center gap-2">
        <span className="flex-shrink-0">
          {isOnline ? '✅' : '📡'}
        </span>
        <div className="flex-grow-1">
          <strong>
            {isOnline ? 'Back Online!' : 'You\'re Offline'}
          </strong>
          <div className="small">
            {isOnline 
              ? 'Your connection has been restored.' 
              : 'Please check your internet connection. Some features may not work properly.'
            }
          </div>
        </div>
        {!isOnline && onRetry && (
          <button 
            className="btn btn-outline-warning btn-sm"
            onClick={onRetry}
            data-testid="offline-retry-button"
          >
            Retry
          </button>
        )}
        <button 
          type="button" 
          className="btn-close" 
          onClick={() => setShowNotification(false)}
          aria-label="Close"
          data-testid="offline-dismiss-button"
        ></button>
      </div>
    </div>
  );
};

// Connection quality indicator
export const ConnectionQualityIndicator = ({ className = '' }) => {
  const connectionStatus = useConnectionStatus();

  const getQualityInfo = () => {
    if (!connectionStatus.isOnline) {
      return { level: 'offline', color: 'danger', text: 'Offline' };
    }

    const { effectiveType, downlink, rtt } = connectionStatus;

    if (effectiveType === '4g' || downlink > 10) {
      return { level: 'excellent', color: 'success', text: 'Excellent' };
    }

    if (effectiveType === '3g' || (downlink > 1.5 && rtt < 300)) {
      return { level: 'good', color: 'info', text: 'Good' };
    }

    if (effectiveType === '2g' || rtt > 500) {
      return { level: 'poor', color: 'warning', text: 'Poor' };
    }

    return { level: 'unknown', color: 'secondary', text: 'Unknown' };
  };

  const quality = getQualityInfo();

  return (
    <div className={`d-flex align-items-center gap-2 ${className}`} data-testid="connection-quality">
      <div className={`badge bg-${quality.color}`}>
        {quality.text}
      </div>
      <small className="text-muted">
        {connectionStatus.isOnline && (
          <>
            {connectionStatus.effectiveType.toUpperCase()} 
            {connectionStatus.downlink > 0 && ` • ${connectionStatus.downlink}Mbps`}
            {connectionStatus.rtt > 0 && ` • ${connectionStatus.rtt}ms`}
          </>
        )}
      </small>
    </div>
  );
};

// Utility to check if request should be retried based on connection
export const shouldRetryRequest = (error, connectionStatus) => {
  // Don't retry if offline
  if (!connectionStatus.isOnline) {
    return false;
  }

  // Don't retry client errors (4xx)
  if (error.response?.status >= 400 && error.response?.status < 500) {
    return false;
  }

  // Retry network errors and server errors
  if (error.code === 'ECONNABORTED' || 
      error.code === 'ENOTFOUND' || 
      error.response?.status >= 500) {
    return true;
  }

  return false;
};

export default useOnlineStatus;