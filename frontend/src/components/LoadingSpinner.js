import React from 'react';

const LoadingSpinner = ({ 
  size = 'medium', 
  message = 'Loading...', 
  variant = 'primary',
  inline = false,
  showMessage = true,
  className = '',
  testId = 'loading-spinner'
}) => {
  const getSizeClass = () => {
    switch (size) {
      case 'small':
        return 'spinner-border-sm';
      case 'large':
        return 'spinner-border-lg';
      default:
        return '';
    }
  };

  const getVariantClass = () => {
    return `text-${variant}`;
  };

  const containerClass = inline 
    ? 'd-inline-flex align-items-center gap-2' 
    : 'd-flex flex-column align-items-center justify-content-center';

  return (
    <div className={`${containerClass} ${className}`} data-testid={testId}>
      <div 
        className={`spinner-border ${getSizeClass()} ${getVariantClass()}`} 
        role="status"
        aria-label={message}
      >
        <span className="visually-hidden">{message}</span>
      </div>
      {showMessage && (
        <span className={`${inline ? '' : 'mt-2'} text-muted`}>
          {message}
        </span>
      )}
    </div>
  );
};

// Skeleton loader for charts
export const ChartSkeleton = ({ height = '400px', className = '' }) => {
  return (
    <div 
      className={`bg-light rounded d-flex align-items-center justify-content-center ${className}`}
      style={{ height, minHeight: '200px' }}
      data-testid="chart-skeleton"
    >
      <div className="text-center">
        <div className="placeholder-glow">
          <div className="placeholder bg-secondary" style={{ width: '80%', height: '20px', marginBottom: '10px' }}></div>
          <div className="placeholder bg-secondary" style={{ width: '60%', height: '15px', marginBottom: '10px' }}></div>
          <div className="placeholder bg-secondary" style={{ width: '70%', height: '15px' }}></div>
        </div>
        <LoadingSpinner size="small" message="Loading chart..." showMessage={false} />
      </div>
    </div>
  );
};

// Skeleton loader for data tables
export const TableSkeleton = ({ rows = 5, columns = 4, className = '' }) => {
  return (
    <div className={`${className}`} data-testid="table-skeleton">
      <div className="placeholder-glow">
        {/* Table header */}
        <div className="d-flex gap-3 mb-3 p-2 bg-light rounded">
          {Array.from({ length: columns }).map((_, index) => (
            <div 
              key={`header-${index}`}
              className="placeholder bg-secondary flex-fill"
              style={{ height: '20px' }}
            ></div>
          ))}
        </div>
        
        {/* Table rows */}
        {Array.from({ length: rows }).map((_, rowIndex) => (
          <div key={`row-${rowIndex}`} className="d-flex gap-3 mb-2 p-2">
            {Array.from({ length: columns }).map((_, colIndex) => (
              <div 
                key={`cell-${rowIndex}-${colIndex}`}
                className="placeholder bg-light flex-fill"
                style={{ height: '16px' }}
              ></div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

// Skeleton loader for KPI cards
export const KPICardSkeleton = ({ className = '' }) => {
  return (
    <div className={`card h-100 ${className}`} data-testid="kpi-card-skeleton">
      <div className="card-header">
        <div className="placeholder-glow">
          <div className="placeholder bg-secondary" style={{ width: '60%', height: '20px' }}></div>
        </div>
      </div>
      <div className="card-body">
        <div className="placeholder-glow">
          <div className="d-flex justify-content-center mb-3">
            <div className="placeholder bg-light rounded-circle" style={{ width: '100px', height: '100px' }}></div>
          </div>
          <div className="placeholder bg-light mb-2" style={{ width: '80%', height: '16px' }}></div>
          <div className="placeholder bg-light mb-2" style={{ width: '60%', height: '16px' }}></div>
          <div className="placeholder bg-light" style={{ width: '70%', height: '16px' }}></div>
        </div>
      </div>
    </div>
  );
};

export default LoadingSpinner;