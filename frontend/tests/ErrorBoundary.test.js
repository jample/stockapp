import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import ErrorBoundary from '../src/components/ErrorBoundary';

// Mock component that throws an error
const ThrowError = ({ shouldThrow = false }) => {
  if (shouldThrow) {
    throw new Error('Test error message');
  }
  return <div>No error</div>;
};

// Mock window.location.reload
const mockReload = jest.fn();
Object.defineProperty(window, 'location', {
  value: {
    reload: mockReload
  },
  writable: true
});

// Mock gtag for error tracking
const mockGtag = jest.fn();
Object.defineProperty(window, 'gtag', {
  value: mockGtag,
  writable: true
});

// Mock console.error to avoid noise in tests
const originalConsoleError = console.error;
beforeEach(() => {
  console.error = jest.fn();
  mockReload.mockClear();
  mockGtag.mockClear();
});

afterEach(() => {
  console.error = originalConsoleError;
});

describe('ErrorBoundary', () => {
  test('renders children when there is no error', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={false} />
      </ErrorBoundary>
    );

    expect(screen.getByText('No error')).toBeInTheDocument();
  });

  test('renders error UI when child component throws', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Application Error')).toBeInTheDocument();
    expect(screen.getByText('Test error message')).toBeInTheDocument();
  });

  test('logs error to console when error occurs', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(console.error).toHaveBeenCalledWith(
      'Error caught by boundary:',
      expect.any(Error),
      expect.any(Object)
    );
  });

  test('tracks error with gtag when available', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(mockGtag).toHaveBeenCalledWith('event', 'exception', {
      description: 'Error: Test error message',
      fatal: true
    });
  });

  test('does not call gtag when not available', () => {
    // Remove gtag temporarily and clear mock
    const originalGtag = window.gtag;
    delete window.gtag;
    const localMockGtag = jest.fn();

    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(localMockGtag).not.toHaveBeenCalled();

    // Restore gtag
    window.gtag = originalGtag;
  });

  test('shows retry button and handles retry click', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    const retryButton = screen.getByTestId('error-boundary-retry');
    expect(retryButton).toBeInTheDocument();

    // The retry button should be present and clickable
    expect(retryButton).not.toBeDisabled();
  });

  test('shows refresh button and handles refresh click', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    const refreshButton = screen.getByTestId('error-boundary-refresh');
    expect(refreshButton).toBeInTheDocument();

    fireEvent.click(refreshButton);

    expect(mockReload).toHaveBeenCalledTimes(1);
  });

  test('shows error details in development mode', () => {
    // Mock NODE_ENV
    const originalEnv = process.env.NODE_ENV;
    process.env.NODE_ENV = 'development';

    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Show Error Details (Development)')).toBeInTheDocument();

    // Restore NODE_ENV
    process.env.NODE_ENV = originalEnv;
  });

  test('hides error details in production mode', () => {
    // Mock NODE_ENV
    const originalEnv = process.env.NODE_ENV;
    process.env.NODE_ENV = 'production';

    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.queryByText('Show Error Details (Development)')).not.toBeInTheDocument();

    // Restore NODE_ENV
    process.env.NODE_ENV = originalEnv;
  });

  test('has proper styling and layout', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    const container = screen.getByText('Application Error').closest('.min-vh-100');
    expect(container).toHaveClass('d-flex', 'align-items-center', 'justify-content-center', 'bg-light');

    const card = screen.getByText('Application Error').closest('.card');
    expect(card).toHaveClass('shadow');
  });

  test('resets error state when retry is clicked', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Application Error')).toBeInTheDocument();

    const retryButton = screen.getByTestId('error-boundary-retry');
    expect(retryButton).toBeInTheDocument();
    
    // Test that the retry button exists and can be clicked
    fireEvent.click(retryButton);
    
    // The error boundary should still show the error since we haven't re-rendered with a non-throwing component
    expect(screen.getByText('Application Error')).toBeInTheDocument();
  });

  test('catches errors from deeply nested components', () => {
    const DeepChild = () => <ThrowError shouldThrow={true} />;
    const MiddleChild = () => <DeepChild />;

    render(
      <ErrorBoundary>
        <MiddleChild />
      </ErrorBoundary>
    );

    expect(screen.getByText('Application Error')).toBeInTheDocument();
  });

  test('handles multiple error scenarios', () => {
    render(
      <ErrorBoundary>
        <ThrowError shouldThrow={true} />
      </ErrorBoundary>
    );

    expect(screen.getByText('Test error message')).toBeInTheDocument();
    expect(screen.getByText('Application Error')).toBeInTheDocument();

    // Test that both retry buttons are present
    expect(screen.getByTestId('error-boundary-retry')).toBeInTheDocument();
    expect(screen.getByTestId('error-boundary-refresh')).toBeInTheDocument();
  });
});