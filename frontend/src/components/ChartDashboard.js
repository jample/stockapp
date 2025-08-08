import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  TimeScale,
} from 'chart.js';
import { Line, Bar } from 'react-chartjs-2';
import 'chartjs-adapter-date-fns';
import LoadingSpinner, { ChartSkeleton } from './LoadingSpinner';
import ErrorMessage, { FullPageError } from './ErrorMessage';
import { OfflineNotification, useOnlineStatus } from '../utils/offlineDetection';
import { stockApi, classifyError } from '../utils/apiUtils';
import { 
  isMobileDevice, 
  getMobileChartConfig, 
  optimizeChartDataForMobile,
  addTouchSupport,
  debounce 
} from '../utils/mobileOptimization';

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  TimeScale
);

const ChartDashboard = () => {
  const { symbol } = useParams();
  const [searchParams] = useSearchParams();
  const [stockData, setStockData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('price');
  const [timeRange, setTimeRange] = useState('1y');
  const [chartType, setChartType] = useState('line');
  const [isMobile, setIsMobile] = useState(isMobileDevice());
  const [customDateRange, setCustomDateRange] = useState(null);
  const [displayedDateRange, setDisplayedDateRange] = useState('');
  const [retryCount, setRetryCount] = useState(0);
  const { isOnline } = useOnlineStatus();
  const chartContainerRef = useRef(null);

  // Time range options
  const timeRangeOptions = [
    { value: '1m', label: '1 Month' },
    { value: '3m', label: '3 Months' },
    { value: '6m', label: '6 Months' },
    { value: '1y', label: '1 Year' },
    { value: '2y', label: '2 Years' },
  ];

  // Chart type options
  const chartTypeOptions = [
    { value: 'line', label: 'Line Chart' },
    { value: 'candlestick', label: 'Candlestick' },
    { value: 'area', label: 'Area Chart' },
  ];

  // Tab options
  const tabOptions = [
    { value: 'price', label: 'Price Analysis' },
    { value: 'volume', label: 'Volume Analysis' },
    { value: 'technical', label: 'Technical Indicators' },
  ];

  // Parse URL parameters and set initial state
  useEffect(() => {
    const urlPeriod = searchParams.get('period');
    const urlStartDate = searchParams.get('startDate');
    const urlEndDate = searchParams.get('endDate');

    if (urlPeriod === 'custom' && urlStartDate && urlEndDate) {
      setCustomDateRange({ startDate: urlStartDate, endDate: urlEndDate });
      setTimeRange('custom');
      setDisplayedDateRange(`${urlStartDate} to ${urlEndDate}`);
    } else if (urlPeriod && urlPeriod !== 'custom') {
      setTimeRange(urlPeriod);
      setDisplayedDateRange('');
    }
  }, [searchParams]);

  // Filter data based on custom date range
  const filterDataByDateRange = useCallback((data, startDate, endDate) => {
    if (!startDate || !endDate || !data) return data;

    const start = new Date(startDate);
    const end = new Date(endDate);
    end.setHours(23, 59, 59, 999); // Include the entire end date

    return {
      ...data,
      data: data.data.filter(point => {
        const pointDate = new Date(point.date);
        return pointDate >= start && pointDate <= end;
      })
    };
  }, []);

  // Fetch stock data
  const fetchStockData = useCallback(async () => {
    if (!symbol) return;

    if (!isOnline) {
      setError(new Error('You are offline. Please check your connection and try again.'));
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // Determine the period to fetch from API
      let apiPeriod = timeRange;
      if (timeRange === 'custom' && customDateRange) {
        // For custom ranges, fetch a broader period and filter client-side
        const start = new Date(customDateRange.startDate);
        const end = new Date(customDateRange.endDate);
        const diffTime = Math.abs(end - start);
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
        
        if (diffDays <= 7) apiPeriod = '1mo';
        else if (diffDays <= 30) apiPeriod = '3mo';
        else if (diffDays <= 90) apiPeriod = '6mo';
        else if (diffDays <= 365) apiPeriod = '1y';
        else apiPeriod = '2y';
      }

      // Check if force refresh is requested from URL
      const forceRefresh = searchParams.get('forceRefresh') === 'true';
      
      const response = await stockApi.getStockData(symbol, apiPeriod, {
        maxRetries: retryCount < 3 ? 3 - retryCount : 0,
        forceRefresh: forceRefresh
      });

      let processedData = response.data;

      // Apply custom date filtering if needed
      if (timeRange === 'custom' && customDateRange) {
        processedData = filterDataByDateRange(
          processedData, 
          customDateRange.startDate, 
          customDateRange.endDate
        );
      }

      setStockData(processedData);
      setRetryCount(0);
    } catch (err) {
      console.error('Chart data fetch error:', err);
      setError(err);
      setRetryCount(prev => prev + 1);
    } finally {
      setLoading(false);
    }
  }, [symbol, timeRange, customDateRange, isOnline, retryCount, filterDataByDateRange]);

  // Force refresh function that bypasses cache
  const forceRefreshData = useCallback(async () => {
    if (!symbol) return;

    if (!isOnline) {
      setError(new Error('You are offline. Please check your connection and try again.'));
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // Determine the period to fetch from API
      let apiPeriod = timeRange;
      if (timeRange === 'custom' && customDateRange) {
        const start = new Date(customDateRange.startDate);
        const end = new Date(customDateRange.endDate);
        const diffTime = Math.abs(end - start);
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
        
        if (diffDays <= 7) apiPeriod = '1mo';
        else if (diffDays <= 30) apiPeriod = '3mo';
        else if (diffDays <= 90) apiPeriod = '6mo';
        else if (diffDays <= 365) apiPeriod = '1y';
        else apiPeriod = '2y';
      }

      const response = await stockApi.getStockData(symbol, apiPeriod, {
        maxRetries: 3,
        forceRefresh: true // Always force refresh
      });

      let processedData = response.data;

      // Apply custom date filtering if needed
      if (timeRange === 'custom' && customDateRange) {
        processedData = filterDataByDateRange(
          processedData, 
          customDateRange.startDate, 
          customDateRange.endDate
        );
      }

      setStockData(processedData);
      setRetryCount(0);
    } catch (err) {
      console.error('Force refresh error:', err);
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [symbol, timeRange, customDateRange, isOnline, filterDataByDateRange]);

  useEffect(() => {
    fetchStockData();
  }, [fetchStockData]);

  // Handle window resize for responsive behavior
  useEffect(() => {
    const handleResize = debounce(() => {
      setIsMobile(isMobileDevice());
    }, 250);

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Add touch support for mobile chart interactions
  useEffect(() => {
    if (chartContainerRef.current && isMobile) {
      addTouchSupport(chartContainerRef.current, {
        onSwipeLeft: () => {
          // Switch to next tab
          const currentIndex = tabOptions.findIndex(tab => tab.value === activeTab);
          const nextIndex = (currentIndex + 1) % tabOptions.length;
          setActiveTab(tabOptions[nextIndex].value);
        },
        onSwipeRight: () => {
          // Switch to previous tab
          const currentIndex = tabOptions.findIndex(tab => tab.value === activeTab);
          const prevIndex = currentIndex === 0 ? tabOptions.length - 1 : currentIndex - 1;
          setActiveTab(tabOptions[prevIndex].value);
        }
      });
    }
  }, [activeTab, isMobile]);

  // Prepare chart data based on active tab and chart type
  const prepareChartData = () => {
    if (!stockData || !stockData.data) return null;

    const data = stockData.data;
    const labels = data.map(item => new Date(item.date));

    switch (activeTab) {
      case 'price':
        return preparePriceChartData(data, labels);
      case 'volume':
        return prepareVolumeChartData(data, labels);
      case 'technical':
        return prepareTechnicalChartData(data, labels);
      default:
        return null;
    }
  };

  const preparePriceChartData = (data, labels) => {
    // Optimize data for mobile performance
    const optimizedData = optimizeChartDataForMobile(data, isMobile ? 50 : 200);
    const optimizedLabels = optimizeChartDataForMobile(labels, isMobile ? 50 : 200);
    
    const baseDataset = {
      label: `${symbol} Price`,
      data: optimizedData.map(item => item.close),
      borderColor: 'rgb(75, 192, 192)',
      backgroundColor: chartType === 'area' ? 'rgba(75, 192, 192, 0.2)' : 'rgba(75, 192, 192, 0.1)',
      fill: chartType === 'area',
      tension: 0.1,
    };

    if (chartType === 'candlestick') {
      // For candlestick, we'll use high/low/open/close data
      return {
        labels: optimizedLabels,
        datasets: [
          {
            label: 'High',
            data: optimizedData.map(item => item.high),
            borderColor: 'rgb(255, 99, 132)',
            backgroundColor: 'rgba(255, 99, 132, 0.1)',
            fill: false,
          },
          {
            label: 'Low',
            data: optimizedData.map(item => item.low),
            borderColor: 'rgb(54, 162, 235)',
            backgroundColor: 'rgba(54, 162, 235, 0.1)',
            fill: false,
          },
          {
            label: 'Open',
            data: optimizedData.map(item => item.open),
            borderColor: 'rgb(255, 205, 86)',
            backgroundColor: 'rgba(255, 205, 86, 0.1)',
            fill: false,
          },
          {
            label: 'Close',
            data: optimizedData.map(item => item.close),
            borderColor: 'rgb(75, 192, 192)',
            backgroundColor: 'rgba(75, 192, 192, 0.1)',
            fill: false,
          },
        ],
      };
    }

    return {
      labels: optimizedLabels,
      datasets: [baseDataset],
    };
  };

  const prepareVolumeChartData = (data, labels) => {
    return {
      labels,
      datasets: [
        {
          label: `${symbol} Volume`,
          data: data.map(item => item.volume),
          backgroundColor: 'rgba(153, 102, 255, 0.6)',
          borderColor: 'rgb(153, 102, 255)',
          borderWidth: 1,
        },
      ],
    };
  };

  const prepareTechnicalChartData = (data, labels) => {
    // Calculate simple moving averages for demonstration
    const sma20 = calculateSMA(data.map(item => item.close), 20);
    const sma50 = calculateSMA(data.map(item => item.close), 50);

    return {
      labels,
      datasets: [
        {
          label: `${symbol} Price`,
          data: data.map(item => item.close),
          borderColor: 'rgb(75, 192, 192)',
          backgroundColor: 'rgba(75, 192, 192, 0.1)',
          fill: false,
        },
        {
          label: 'SMA 20',
          data: sma20,
          borderColor: 'rgb(255, 99, 132)',
          backgroundColor: 'rgba(255, 99, 132, 0.1)',
          fill: false,
          borderDash: [5, 5],
        },
        {
          label: 'SMA 50',
          data: sma50,
          borderColor: 'rgb(54, 162, 235)',
          backgroundColor: 'rgba(54, 162, 235, 0.1)',
          fill: false,
          borderDash: [10, 5],
        },
      ],
    };
  };

  // Simple Moving Average calculation
  const calculateSMA = (prices, period) => {
    const sma = [];
    for (let i = 0; i < prices.length; i++) {
      if (i < period - 1) {
        sma.push(null);
      } else {
        const sum = prices.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
        sma.push(sum / period);
      }
    }
    return sma;
  };

  // Chart options with mobile optimization
  const getChartOptions = () => {
    const mobileConfig = getMobileChartConfig();
    
    const baseOptions = {
      ...mobileConfig,
      plugins: {
        ...mobileConfig.plugins,
        title: {
          display: !isMobile, // Hide title on mobile to save space
          text: `${symbol} - ${tabOptions.find(tab => tab.value === activeTab)?.label}`,
          font: {
            size: 14,
          },
        },
        tooltip: {
          ...mobileConfig.plugins.tooltip,
          mode: 'index',
          intersect: false,
        },
      },
      scales: {
        ...mobileConfig.scales,
        x: {
          ...mobileConfig.scales.x,
          type: 'time',
          time: {
            displayFormats: {
              day: isMobile ? 'M/d' : 'MMM dd',
              week: isMobile ? 'M/d' : 'MMM dd',
              month: isMobile ? 'M/yy' : 'MMM yyyy',
            },
          },
          title: {
            display: !isMobile,
            text: 'Date',
          },
        },
        y: {
          ...mobileConfig.scales.y,
          title: {
            display: !isMobile,
            text: activeTab === 'volume' ? 'Volume' : 'Price ($)',
          },
          ticks: {
            ...mobileConfig.scales.y.ticks,
            callback: function(value) {
              if (activeTab === 'volume') {
                return isMobile ? (value / 1000000).toFixed(1) + 'M' : value.toLocaleString();
              }
              return isMobile ? '$' + value.toFixed(0) : '$' + value.toFixed(2);
            },
          },
        },
      },
      interaction: {
        mode: 'nearest',
        axis: 'x',
        intersect: false,
      },
    };

    return baseOptions;
  };

  const chartData = prepareChartData();

  if (loading) {
    return (
      <div className="container-fluid px-2 px-md-3">
        <div className="chart-dashboard bg-white rounded shadow-sm">
          <div className="p-3 p-md-4">
            <div className="row align-items-center mb-3 mb-md-4">
              <div className="col-12 col-md-6 mb-2 mb-md-0">
                <h2 className="h4 h3-md mb-0">
                  <span className="d-none d-sm-inline">Chart Dashboard - </span>
                  <span className="fw-bold text-primary">{symbol}</span>
                </h2>
              </div>
            </div>
            
            <ChartSkeleton height="clamp(300px, 50vh, 500px)" className="mb-3 mb-md-4" />
            
            <div className="d-flex flex-column align-items-center justify-content-center p-3">
              <LoadingSpinner 
                size="large" 
                message={`Loading chart data for ${symbol}...`}
                className="mb-3"
              />
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container-fluid px-2 px-md-3">
        <div className="chart-dashboard bg-white rounded shadow-sm">
          <OfflineNotification onRetry={fetchStockData} />
          <FullPageError
            error={error}
            onRetry={fetchStockData}
            title="Error Loading Chart Data"
            className="p-5"
          />
        </div>
      </div>
    );
  }

  return (
    <div className="container-fluid px-2 px-md-3">
      <div className="chart-dashboard bg-white rounded shadow-sm">
        <div className="p-3 p-md-4">
          {/* Header with responsive layout */}
          <div className="row align-items-center mb-3 mb-md-4">
            <div className="col-12 col-md-6 mb-2 mb-md-0">
              <h2 className="h4 h3-md mb-0">
                <span className="d-none d-sm-inline">Chart Dashboard - </span>
                <span className="fw-bold text-primary">{symbol}</span>
              </h2>
            </div>
            
            {/* Controls */}
            <div className="col-12 col-md-6">
              <div className="row g-2 align-items-end">
                <div className="col-12 col-sm-6">
                  <div className="alert alert-info py-2 mb-0">
                    <small>
                      <strong>Analysis Period:</strong> {' '}
                      {timeRange === 'custom' && displayedDateRange 
                        ? displayedDateRange 
                        : timeRangeOptions.find(opt => opt.value === timeRange)?.label || timeRange.toUpperCase()
                      }
                      {stockData?.data?.length && (
                        <span className="ms-2">({stockData.data.length} data points)</span>
                      )}
                    </small>
                  </div>
                </div>

                {activeTab === 'price' && (
                  <div className="col-12 col-sm-6">
                    <label htmlFor="chartType" className="form-label small mb-1">Chart Type</label>
                    <select
                      id="chartType"
                      value={chartType}
                      onChange={(e) => setChartType(e.target.value)}
                      className="form-select form-select-sm"
                    >
                      {chartTypeOptions.map(option => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div className="col-6 col-sm-3">
                  <button 
                    onClick={fetchStockData} 
                    className="btn btn-outline-primary btn-sm w-100"
                    disabled={loading}
                    title="Refresh data (may use cached data)"
                  >
                    {loading ? (
                      <>
                        <LoadingSpinner size="small" showMessage={false} inline />
                        <span className="ms-1 d-none d-md-inline">Loading...</span>
                      </>
                    ) : (
                      <>
                        <i className="bi bi-arrow-clockwise me-1"></i>
                        <span className="d-none d-md-inline">Refresh</span>
                        <span className="d-md-none">↻</span>
                      </>
                    )}
                  </button>
                </div>
                <div className="col-6 col-sm-3">
                  <button 
                    onClick={forceRefreshData} 
                    className="btn btn-success btn-sm w-100"
                    disabled={loading}
                    title="Force refresh data from source (bypasses cache)"
                  >
                    {loading ? (
                      <>
                        <LoadingSpinner size="small" showMessage={false} inline />
                        <span className="ms-1 d-none d-md-inline">Loading...</span>
                      </>
                    ) : (
                      <>
                        <i className="bi bi-cloud-download me-1"></i>
                        <span className="d-none d-md-inline">Force Refresh</span>
                        <span className="d-md-none">⟳</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Tab Navigation with responsive design */}
          <ul className="nav nav-tabs nav-fill mb-3 mb-md-4" role="tablist">
            {tabOptions.map(tab => (
              <li key={tab.value} className="nav-item" role="presentation">
                <button
                  className={`nav-link ${activeTab === tab.value ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab.value)}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab.value}
                >
                  <span className="d-none d-sm-inline">{tab.label}</span>
                  <span className="d-sm-none">
                    {tab.value === 'price' ? '📈' : tab.value === 'volume' ? '📊' : '🔧'}
                  </span>
                </button>
              </li>
            ))}
          </ul>

          {/* Chart Container with responsive height and touch support */}
          <div 
            ref={chartContainerRef}
            className="chart-container position-relative mb-3 mb-md-4" 
            style={{height: 'clamp(300px, 50vh, 500px)'}}
          >
            {chartData && (
              <>
                {activeTab === 'volume' ? (
                  <Bar data={chartData} options={getChartOptions()} />
                ) : (
                  <Line data={chartData} options={getChartOptions()} />
                )}
              </>
            )}
            
            {/* Mobile swipe indicator */}
            {isMobile && (
              <div className="position-absolute bottom-0 start-50 translate-middle-x mb-2">
                <small className="text-muted">
                  <i className="bi bi-arrow-left-right"></i> Swipe to change tabs
                </small>
              </div>
            )}
          </div>

          {/* Chart Info with responsive grid */}
          <div className="row g-2 g-md-3">
            <div className="col-6 col-md-3">
              <div className="bg-light p-2 p-md-3 rounded text-center">
                <div className="small text-muted mb-1">Symbol</div>
                <div className="fw-bold">{symbol}</div>
              </div>
            </div>
            <div className="col-6 col-md-3">
              <div className="bg-light p-2 p-md-3 rounded text-center">
                <div className="small text-muted mb-1">Time Range</div>
                <div className="fw-bold small">
                  {timeRange === 'custom' && displayedDateRange 
                    ? displayedDateRange 
                    : timeRangeOptions.find(opt => opt.value === timeRange)?.label || timeRange.toUpperCase()
                  }
                </div>
              </div>
            </div>
            <div className="col-6 col-md-3">
              <div className="bg-light p-2 p-md-3 rounded text-center">
                <div className="small text-muted mb-1">Data Points</div>
                <div className="fw-bold">{stockData?.data?.length || 0}</div>
              </div>
            </div>
            <div className="col-6 col-md-3">
              <div className="bg-light p-2 p-md-3 rounded text-center">
                <div className="small text-muted mb-1">Last Updated</div>
                <div className="fw-bold small">
                  {stockData?.lastUpdated ? new Date(stockData.lastUpdated).toLocaleDateString() : 'N/A'}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChartDashboard;