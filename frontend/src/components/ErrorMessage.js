import React from 'react';

const ErrorMessage = ({ 
  error, 
  onRetry, 
  onDismiss,
  variant = 'danger',
  size = 'medium',
  showRetry = true,
  showDismiss = true,
  className = '',
  testId = 'error-message'
}) => {
  const getErrorMessage = () => {
    if (typeof error === 'string') {
      return error;
    }
    
    if (error?.message) {
      return error.message;
    }
    
    if (error?.response?.data?.detail) {
      return error.response.data.detail;
    }
    
    if (error?.response?.statusText) {
      return `Error: ${error.response.statusText}`;
    }
    
    return 'An unexpected error occurred. Please try again.';
  };

  const getErrorIcon = () => {
    switch (variant) {
      case 'warning':
        return '⚠️';
      case 'info':
        return 'ℹ️';
      case 'danger':
      default:
        return '❌';
    }
  };

  const getSizeClass = () => {
    switch (size) {
      case 'small':
        return 'alert-sm';
      case 'large':
        return 'alert-lg';
      default:
        return '';
    }
  };

  const alertClass = `alert alert-${variant} ${getSizeClass()} ${showDismiss ? 'alert-dismissible' : ''} ${className}`;

  return (
    <div className={alertClass} role="alert" data-testid={testId}>
      <div className="d-flex align-items-start gap-2">
        <span className="flex-shrink-0" style={{ fontSize: '1.2em' }}>
          {getErrorIcon()}
        </span>
        <div className="flex-grow-1">
          <div className="fw-bold mb-1">Error</div>
          <div className="mb-2">{getErrorMessage()}</div>
          
          {showRetry && onRetry && (
            <button 
              className={`btn btn-outline-${variant} btn-sm me-2`}
              onClick={onRetry}
              data-testid="retry-button"
            >
              <i className="bi bi-arrow-clockwise me-1"></i>
              Try Again
            </button>
          )}
        </div>
        
        {showDismiss && onDismiss && (
          <button 
            type="button" 
            className="btn-close" 
            onClick={onDismiss}
            aria-label="Close"
            data-testid="dismiss-button"
          ></button>
        )}
      </div>
    </div>
  );
};

// Network error component with specific messaging
export const NetworkErrorMessage = ({ onRetry, isOffline = false, className = '' }) => {
  const message = isOffline 
    ? 'You appear to be offline. Please check your internet connection and try again.'
    : 'Network error occurred. Please check your connection and try again.';

  return (
    <ErrorMessage
      error={message}
      onRetry={onRetry}
      variant="warning"
      className={className}
      testId="network-error-message"
    />
  );
};

// API error component with specific messaging
export const APIErrorMessage = ({ error, onRetry, className = '' }) => {
  const getAPIErrorMessage = () => {
    if (error?.response?.status === 404) {
      return 'The requested data was not found. Please check the stock symbol and try again.';
    }
    
    if (error?.response?.status === 429) {
      return 'Too many requests. Please wait a moment and try again.';
    }
    
    if (error?.response?.status >= 500) {
      return 'Server error occurred. Please try again later.';
    }
    
    if (error?.code === 'ECONNABORTED') {
      return 'Request timed out. Please try again.';
    }
    
    return error?.message || 'API request failed. Please try again.';
  };

  return (
    <ErrorMessage
      error={getAPIErrorMessage()}
      onRetry={onRetry}
      variant="danger"
      className={className}
      testId="api-error-message"
    />
  );
};

// Full page error component
export const FullPageError = ({ 
  error, 
  onRetry, 
  title = 'Something went wrong',
  className = '' 
}) => {
  return (
    <div className={`d-flex flex-column align-items-center justify-content-center p-5 text-center ${className}`} 
         style={{ minHeight: '400px' }}
         data-testid="full-page-error">
      <div className="mb-4" style={{ fontSize: '4rem' }}>
        😞
      </div>
      <h2 className="h4 text-danger mb-3">{title}</h2>
      <ErrorMessage 
        error={error}
        onRetry={onRetry}
        showDismiss={false}
        className="border-0 bg-transparent p-0"
      />
    </div>
  );
};

export default ErrorMessage;