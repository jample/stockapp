import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import ErrorMessage, { NetworkErrorMessage, APIErrorMessage, FullPageError } from '../src/components/ErrorMessage';

describe('ErrorMessage', () => {
  test('renders with string error', () => {
    const errorMessage = 'Something went wrong';
    render(<ErrorMessage error={errorMessage} />);
    
    expect(screen.getByTestId('error-message')).toBeInTheDocument();
    expect(screen.getByText('Error')).toBeInTheDocument();
    expect(screen.getByText(errorMessage)).toBeInTheDocument();
  });

  test('renders with error object', () => {
    const error = new Error('Test error message');
    render(<ErrorMessage error={error} />);
    
    expect(screen.getByText('Test error message')).toBeInTheDocument();
  });

  test('renders with axios error response', () => {
    const error = {
      response: {
        data: { detail: 'API error message' },
        statusText: 'Bad Request'
      }
    };
    render(<ErrorMessage error={error} />);
    
    expect(screen.getByText('API error message')).toBeInTheDocument();
  });

  test('calls onRetry when retry button is clicked', () => {
    const onRetry = jest.fn();
    render(<ErrorMessage error="Test error" onRetry={onRetry} />);
    
    const retryButton = screen.getByTestId('retry-button');
    fireEvent.click(retryButton);
    
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  test('calls onDismiss when dismiss button is clicked', () => {
    const onDismiss = jest.fn();
    render(<ErrorMessage error="Test error" onDismiss={onDismiss} />);
    
    const dismissButton = screen.getByTestId('dismiss-button');
    fireEvent.click(dismissButton);
    
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });

  test('hides retry button when showRetry is false', () => {
    render(<ErrorMessage error="Test error" onRetry={jest.fn()} showRetry={false} />);
    
    expect(screen.queryByTestId('retry-button')).not.toBeInTheDocument();
  });

  test('hides dismiss button when showDismiss is false', () => {
    render(<ErrorMessage error="Test error" onDismiss={jest.fn()} showDismiss={false} />);
    
    expect(screen.queryByTestId('dismiss-button')).not.toBeInTheDocument();
  });

  test('renders with different variants', () => {
    const { rerender } = render(<ErrorMessage error="Test error" variant="warning" />);
    expect(screen.getByTestId('error-message')).toHaveClass('alert-warning');

    rerender(<ErrorMessage error="Test error" variant="info" />);
    expect(screen.getByTestId('error-message')).toHaveClass('alert-info');

    rerender(<ErrorMessage error="Test error" variant="danger" />);
    expect(screen.getByTestId('error-message')).toHaveClass('alert-danger');
  });

  test('renders with different sizes', () => {
    const { rerender } = render(<ErrorMessage error="Test error" size="small" />);
    expect(screen.getByTestId('error-message')).toHaveClass('alert-sm');

    rerender(<ErrorMessage error="Test error" size="large" />);
    expect(screen.getByTestId('error-message')).toHaveClass('alert-lg');
  });

  test('applies custom className', () => {
    const customClass = 'custom-error-class';
    render(<ErrorMessage error="Test error" className={customClass} />);
    
    expect(screen.getByTestId('error-message')).toHaveClass(customClass);
  });

  test('uses custom testId', () => {
    const customTestId = 'custom-error-message';
    render(<ErrorMessage error="Test error" testId={customTestId} />);
    
    expect(screen.getByTestId(customTestId)).toBeInTheDocument();
  });
});

describe('NetworkErrorMessage', () => {
  test('renders default network error message', () => {
    render(<NetworkErrorMessage />);
    
    expect(screen.getByTestId('network-error-message')).toBeInTheDocument();
    expect(screen.getByText(/Network error occurred/)).toBeInTheDocument();
  });

  test('renders offline message when isOffline is true', () => {
    render(<NetworkErrorMessage isOffline={true} />);
    
    expect(screen.getByText(/You appear to be offline/)).toBeInTheDocument();
  });

  test('calls onRetry when retry button is clicked', () => {
    const onRetry = jest.fn();
    render(<NetworkErrorMessage onRetry={onRetry} />);
    
    const retryButton = screen.getByTestId('retry-button');
    fireEvent.click(retryButton);
    
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe('APIErrorMessage', () => {
  test('renders 404 error message', () => {
    const error = { response: { status: 404 } };
    render(<APIErrorMessage error={error} />);
    
    expect(screen.getByText(/not found/)).toBeInTheDocument();
  });

  test('renders 429 error message', () => {
    const error = { response: { status: 429 } };
    render(<APIErrorMessage error={error} />);
    
    expect(screen.getByText(/Too many requests/)).toBeInTheDocument();
  });

  test('renders 500 error message', () => {
    const error = { response: { status: 500 } };
    render(<APIErrorMessage error={error} />);
    
    expect(screen.getByText(/Server error/)).toBeInTheDocument();
  });

  test('renders timeout error message', () => {
    const error = { code: 'ECONNABORTED' };
    render(<APIErrorMessage error={error} />);
    
    expect(screen.getByText(/timed out/)).toBeInTheDocument();
  });

  test('renders generic error message for unknown errors', () => {
    const error = { message: 'Unknown error' };
    render(<APIErrorMessage error={error} />);
    
    expect(screen.getByText('Unknown error')).toBeInTheDocument();
  });

  test('calls onRetry when retry button is clicked', () => {
    const onRetry = jest.fn();
    const error = { message: 'Test error' };
    render(<APIErrorMessage error={error} onRetry={onRetry} />);
    
    const retryButton = screen.getByTestId('retry-button');
    fireEvent.click(retryButton);
    
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe('FullPageError', () => {
  test('renders with default title', () => {
    render(<FullPageError error="Test error" />);
    
    expect(screen.getByTestId('full-page-error')).toBeInTheDocument();
    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
    expect(screen.getByText('Test error')).toBeInTheDocument();
  });

  test('renders with custom title', () => {
    const customTitle = 'Custom Error Title';
    render(<FullPageError error="Test error" title={customTitle} />);
    
    expect(screen.getByText(customTitle)).toBeInTheDocument();
  });

  test('calls onRetry when retry button is clicked', () => {
    const onRetry = jest.fn();
    render(<FullPageError error="Test error" onRetry={onRetry} />);
    
    const retryButton = screen.getByTestId('retry-button');
    fireEvent.click(retryButton);
    
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  test('applies custom className', () => {
    const customClass = 'custom-full-page-error';
    render(<FullPageError error="Test error" className={customClass} />);
    
    expect(screen.getByTestId('full-page-error')).toHaveClass(customClass);
  });

  test('has proper styling and layout', () => {
    render(<FullPageError error="Test error" />);
    
    const container = screen.getByTestId('full-page-error');
    expect(container).toHaveClass('d-flex', 'flex-column', 'align-items-center', 'justify-content-center');
    expect(container).toHaveStyle({ minHeight: '400px' });
  });
});