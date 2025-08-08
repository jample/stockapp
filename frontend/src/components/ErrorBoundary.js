import React from 'react';
import { FullPageError } from './ErrorMessage';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Error caught by boundary:', error, errorInfo);
    this.setState({ errorInfo });
    
    // Log error to monitoring service if available
    if (window.gtag) {
      window.gtag('event', 'exception', {
        description: error.toString(),
        fatal: true
      });
    }
  }

  handleRetry = () => {
    this.setState({ hasError: false, error: null, errorInfo: null });
  };

  handleRefresh = () => {
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      const isDevelopment = process.env.NODE_ENV === 'development';
      
      return (
        <div className="min-vh-100 d-flex align-items-center justify-content-center bg-light">
          <div className="container">
            <div className="row justify-content-center">
              <div className="col-12 col-md-8 col-lg-6">
                <div className="card shadow">
                  <div className="card-body p-4">
                    <FullPageError
                      error={this.state.error}
                      title="Application Error"
                      onRetry={this.handleRetry}
                      className="border-0 bg-transparent p-0"
                    />
                    
                    <div className="text-center mt-4">
                      <button 
                        className="btn btn-outline-primary me-2"
                        onClick={this.handleRetry}
                        data-testid="error-boundary-retry"
                      >
                        Try Again
                      </button>
                      <button 
                        className="btn btn-primary"
                        onClick={this.handleRefresh}
                        data-testid="error-boundary-refresh"
                      >
                        Refresh Page
                      </button>
                    </div>
                    
                    {isDevelopment && this.state.errorInfo && (
                      <details className="mt-4">
                        <summary className="btn btn-link p-0 text-start">
                          Show Error Details (Development)
                        </summary>
                        <pre className="mt-2 p-3 bg-light border rounded small text-danger">
                          {this.state.error && this.state.error.toString()}
                          <br />
                          {this.state.errorInfo.componentStack}
                        </pre>
                      </details>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;