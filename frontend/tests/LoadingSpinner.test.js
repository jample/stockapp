import React from 'react';
import { render, screen } from '@testing-library/react';
import LoadingSpinner, { ChartSkeleton, TableSkeleton, KPICardSkeleton } from '../src/components/LoadingSpinner';

describe('LoadingSpinner', () => {
  test('renders with default props', () => {
    render(<LoadingSpinner />);
    
    expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
    expect(screen.getByText('Loading...')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveAttribute('aria-label', 'Loading...');
  });

  test('renders with custom message', () => {
    const customMessage = 'Loading custom data...';
    render(<LoadingSpinner message={customMessage} />);
    
    expect(screen.getByText(customMessage)).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveAttribute('aria-label', customMessage);
  });

  test('renders with different sizes', () => {
    const { rerender } = render(<LoadingSpinner size="small" />);
    expect(screen.getByRole('status')).toHaveClass('spinner-border-sm');

    rerender(<LoadingSpinner size="large" />);
    expect(screen.getByRole('status')).toHaveClass('spinner-border-lg');

    rerender(<LoadingSpinner size="medium" />);
    expect(screen.getByRole('status')).not.toHaveClass('spinner-border-sm');
    expect(screen.getByRole('status')).not.toHaveClass('spinner-border-lg');
  });

  test('renders with different variants', () => {
    const { rerender } = render(<LoadingSpinner variant="success" />);
    expect(screen.getByRole('status')).toHaveClass('text-success');

    rerender(<LoadingSpinner variant="danger" />);
    expect(screen.getByRole('status')).toHaveClass('text-danger');
  });

  test('renders inline version', () => {
    render(<LoadingSpinner inline />);
    
    const container = screen.getByTestId('loading-spinner');
    expect(container).toHaveClass('d-inline-flex');
  });

  test('hides message when showMessage is false', () => {
    render(<LoadingSpinner showMessage={false} />);
    
    expect(screen.queryByText('Loading...')).not.toBeInTheDocument();
    expect(screen.getByRole('status')).toBeInTheDocument();
  });

  test('applies custom className', () => {
    const customClass = 'custom-spinner-class';
    render(<LoadingSpinner className={customClass} />);
    
    expect(screen.getByTestId('loading-spinner')).toHaveClass(customClass);
  });

  test('uses custom testId', () => {
    const customTestId = 'custom-loading-spinner';
    render(<LoadingSpinner testId={customTestId} />);
    
    expect(screen.getByTestId(customTestId)).toBeInTheDocument();
  });
});

describe('ChartSkeleton', () => {
  test('renders with default props', () => {
    render(<ChartSkeleton />);
    
    const skeleton = screen.getByTestId('chart-skeleton');
    expect(skeleton).toBeInTheDocument();
    expect(skeleton).toHaveStyle({ height: '400px' });
  });

  test('renders with custom height', () => {
    const customHeight = '300px';
    render(<ChartSkeleton height={customHeight} />);
    
    const skeleton = screen.getByTestId('chart-skeleton');
    expect(skeleton).toHaveStyle({ height: customHeight });
  });

  test('applies custom className', () => {
    const customClass = 'custom-chart-skeleton';
    render(<ChartSkeleton className={customClass} />);
    
    expect(screen.getByTestId('chart-skeleton')).toHaveClass(customClass);
  });

  test('contains loading spinner', () => {
    render(<ChartSkeleton />);
    
    expect(screen.getByRole('status')).toBeInTheDocument();
  });
});

describe('TableSkeleton', () => {
  test('renders with default props', () => {
    render(<TableSkeleton />);
    
    const skeleton = screen.getByTestId('table-skeleton');
    expect(skeleton).toBeInTheDocument();
    
    // Should have 5 rows by default (plus header)
    const rows = skeleton.querySelectorAll('.d-flex');
    expect(rows).toHaveLength(6); // 1 header + 5 data rows
  });

  test('renders with custom rows and columns', () => {
    const rows = 3;
    const columns = 6;
    render(<TableSkeleton rows={rows} columns={columns} />);
    
    const skeleton = screen.getByTestId('table-skeleton');
    const rowElements = skeleton.querySelectorAll('.d-flex');
    expect(rowElements).toHaveLength(rows + 1); // +1 for header
    
    // Check first row has correct number of columns
    const firstRow = rowElements[0];
    const columnElements = firstRow.querySelectorAll('.placeholder');
    expect(columnElements).toHaveLength(columns);
  });

  test('applies custom className', () => {
    const customClass = 'custom-table-skeleton';
    render(<TableSkeleton className={customClass} />);
    
    expect(screen.getByTestId('table-skeleton')).toHaveClass(customClass);
  });
});

describe('KPICardSkeleton', () => {
  test('renders with default props', () => {
    render(<KPICardSkeleton />);
    
    const skeleton = screen.getByTestId('kpi-card-skeleton');
    expect(skeleton).toBeInTheDocument();
    expect(skeleton).toHaveClass('card', 'h-100');
  });

  test('applies custom className', () => {
    const customClass = 'custom-kpi-skeleton';
    render(<KPICardSkeleton className={customClass} />);
    
    expect(screen.getByTestId('kpi-card-skeleton')).toHaveClass(customClass);
  });

  test('has card structure', () => {
    render(<KPICardSkeleton />);
    
    expect(screen.getByTestId('kpi-card-skeleton')).toHaveClass('card');
    expect(screen.getByTestId('kpi-card-skeleton').querySelector('.card-header')).toBeInTheDocument();
    expect(screen.getByTestId('kpi-card-skeleton').querySelector('.card-body')).toBeInTheDocument();
  });
});