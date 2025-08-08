import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import '@testing-library/jest-dom';
import ChartDashboard from '../src/components/ChartDashboard';

// Mock chartjs-adapter-date-fns
jest.mock('chartjs-adapter-date-fns', () => ({}));

// Mock mobile optimization utilities
jest.mock('../src/utils/mobileOptimization', () => ({
  isMobileDevice: jest.fn(() => false),
  getMobileChartConfig: jest.fn(() => ({
    responsive: true,
    maintainAspectRatio: false,
    devicePixelRatio: 1,
    animation: { duration: 1000 },
    elements: {
      point: { radius: 3, hoverRadius: 6 },
      line: { borderWidth: 2 },
    },
    plugins: {
      legend: {
        position: 'top',
        labels: { boxWidth: 20, padding: 20, font: { size: 12 } },
      },
      tooltip: {
        titleFont: { size: 14 },
        bodyFont: { size: 13 },
        padding: 12,
      },
    },
    scales: {
      x: {
        ticks: { font: { size: 12 }, maxTicksLimit: 10 },
      },
      y: {
        ticks: { font: { size: 12 } },
      },
    },
  })),
  optimizeChartDataForMobile: jest.fn((data) => data),
  addTouchSupport: jest.fn(),
  debounce: jest.fn((fn) => fn),
}));

// Mock Chart.js components
jest.mock('react-chartjs-2', () => ({
  Line: ({ data, options }) => (
    <div data-testid="line-chart" data-chart-data={JSON.stringify(data)} data-chart-options={JSON.stringify(options)}>
      Line Chart Mock
    </div>
  ),
  Bar: ({ data, options }) => (
    <div data-testid="bar-chart" data-chart-data={JSON.stringify(data)} data-chart-options={JSON.stringify(options)}>
      Bar Chart Mock
    </div>
  ),
}));

// Mock Chart.js registration
jest.mock('chart.js', () => ({
  Chart: {
    register: jest.fn(),
  },
  CategoryScale: {},
  LinearScale: {},
  PointElement: {},
  LineElement: {},
  BarElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
  TimeScale: {},
}));

// Mock react-router-dom useParams
const mockUseParams = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useParams: () => mockUseParams(),
}));

// Mock fetch
global.fetch = jest.fn();

const mockStockData = {
  symbol: 'AAPL',
  data: [
    {
      date: '2023-01-01',
      open: 100,
      high: 105,
      low: 95,
      close: 102,
      volume: 1000000,
    },
    {
      date: '2023-01-02',
      open: 102,
      high: 108,
      low: 100,
      close: 106,
      volume: 1200000,
    },
    {
      date: '2023-01-03',
      open: 106,
      high: 110,
      low: 104,
      close: 108,
      volume: 900000,
    },
  ],
  lastUpdated: '2023-01-03T16:00:00Z',
};

const renderWithRouter = (component) => {
  return render(
    <BrowserRouter>
      {component}
    </BrowserRouter>
  );
};

describe('ChartDashboard', () => {
  beforeEach(() => {
    fetch.mockClear();
    mockUseParams.mockReturnValue({ symbol: 'AAPL' });
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('Component Rendering', () => {
    test('renders loading state initially', () => {
      fetch.mockImplementation(() => new Promise(() => {})); // Never resolves
      
      renderWithRouter(<ChartDashboard />);
      
      expect(screen.getByText('Loading chart data for AAPL...')).toBeInTheDocument();
    });

    test('renders chart dashboard with data', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });

      expect(screen.getByText('Price Analysis')).toBeInTheDocument();
      expect(screen.getByText('Volume Analysis')).toBeInTheDocument();
      expect(screen.getByText('Technical Indicators')).toBeInTheDocument();
    });

    test('renders error state when fetch fails', async () => {
      fetch.mockRejectedValueOnce(new Error('Network error'));

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('Error Loading Chart Data')).toBeInTheDocument();
      });

      expect(screen.getByText('Network error')).toBeInTheDocument();
      expect(screen.getByText('Try Again')).toBeInTheDocument();
    });
  });

  describe('Tab Navigation', () => {
    beforeEach(async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
    });

    test('switches to volume tab and renders bar chart', async () => {
      const volumeTab = screen.getByText('Volume Analysis');
      fireEvent.click(volumeTab);

      await waitFor(() => {
        expect(screen.getByTestId('bar-chart')).toBeInTheDocument();
      });

      expect(volumeTab).toHaveClass('active');
    });

    test('switches to technical indicators tab', async () => {
      const technicalTab = screen.getByText('Technical Indicators');
      fireEvent.click(technicalTab);

      await waitFor(() => {
        expect(screen.getByTestId('line-chart')).toBeInTheDocument();
      });

      expect(technicalTab).toHaveClass('active');
    });

    test('price analysis tab is active by default', () => {
      const priceTab = screen.getByText('Price Analysis');
      expect(priceTab).toHaveClass('active');
    });
  });

  describe('Chart Controls', () => {
    beforeEach(async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
    });

    test('changes time range and refetches data', async () => {
      const timeRangeSelect = screen.getByLabelText('Time Range');
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      fireEvent.change(timeRangeSelect, { target: { value: '3m' } });

      await waitFor(() => {
        expect(fetch).toHaveBeenCalledWith('/api/stocks/AAPL/data?period=3m');
      });
    });

    test('changes chart type for price analysis', async () => {
      const chartTypeSelect = screen.getByLabelText('Chart Type');
      
      fireEvent.change(chartTypeSelect, { target: { value: 'candlestick' } });

      await waitFor(() => {
        const lineChart = screen.getByTestId('line-chart');
        const chartData = JSON.parse(lineChart.getAttribute('data-chart-data'));
        expect(chartData.datasets).toHaveLength(4); // High, Low, Open, Close
      });
    });

    test('refresh button refetches data', async () => {
      const refreshButton = screen.getByText('Refresh');
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      fireEvent.click(refreshButton);

      await waitFor(() => {
        expect(fetch).toHaveBeenCalledWith('/api/stocks/AAPL/data?period=1y');
      });
    });
  });

  describe('Chart Data Preparation', () => {
    beforeEach(async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
    });

    test('prepares price chart data correctly', () => {
      const lineChart = screen.getByTestId('line-chart');
      const chartData = JSON.parse(lineChart.getAttribute('data-chart-data'));
      
      expect(chartData.datasets[0].label).toBe('AAPL Price');
      expect(chartData.datasets[0].data).toEqual([102, 106, 108]);
    });

    test('prepares volume chart data correctly', async () => {
      const volumeTab = screen.getByText('Volume Analysis');
      fireEvent.click(volumeTab);

      await waitFor(() => {
        const barChart = screen.getByTestId('bar-chart');
        const chartData = JSON.parse(barChart.getAttribute('data-chart-data'));
        
        expect(chartData.datasets[0].label).toBe('AAPL Volume');
        expect(chartData.datasets[0].data).toEqual([1000000, 1200000, 900000]);
      });
    });

    test('prepares technical indicators chart data correctly', async () => {
      const technicalTab = screen.getByText('Technical Indicators');
      fireEvent.click(technicalTab);

      await waitFor(() => {
        const lineChart = screen.getByTestId('line-chart');
        const chartData = JSON.parse(lineChart.getAttribute('data-chart-data'));
        
        expect(chartData.datasets).toHaveLength(3); // Price, SMA 20, SMA 50
        expect(chartData.datasets[0].label).toBe('AAPL Price');
        expect(chartData.datasets[1].label).toBe('SMA 20');
        expect(chartData.datasets[2].label).toBe('SMA 50');
      });
    });
  });

  describe('Chart Options', () => {
    beforeEach(async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
    });

    test('sets correct chart options for price analysis', () => {
      const lineChart = screen.getByTestId('line-chart');
      const chartOptions = JSON.parse(lineChart.getAttribute('data-chart-options'));
      
      expect(chartOptions.plugins.title.text).toBe('AAPL - Price Analysis');
      expect(chartOptions.scales.y.title.text).toBe('Price ($)');
    });

    test('sets correct chart options for volume analysis', async () => {
      const volumeTab = screen.getByText('Volume Analysis');
      fireEvent.click(volumeTab);

      await waitFor(() => {
        const barChart = screen.getByTestId('bar-chart');
        const chartOptions = JSON.parse(barChart.getAttribute('data-chart-options'));
        
        expect(chartOptions.plugins.title.text).toBe('AAPL - Volume Analysis');
        expect(chartOptions.scales.y.title.text).toBe('Volume');
      });
    });
  });

  describe('Chart Info Display', () => {
    beforeEach(async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
    });

    test('displays correct chart information', () => {
      expect(screen.getByText('AAPL')).toBeInTheDocument();
      expect(screen.getAllByText('1 Year')).toHaveLength(2); // One in select, one in info
      expect(screen.getByText('3')).toBeInTheDocument(); // Data points
    });
  });

  describe('Error Handling', () => {
    test('handles API error response', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        statusText: 'Not Found',
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('Failed to fetch data: Not Found')).toBeInTheDocument();
      });
    });

    test('retry button works after error', async () => {
      fetch.mockRejectedValueOnce(new Error('Network error'));

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('Network error')).toBeInTheDocument();
      });

      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      const retryButton = screen.getByText('Try Again');
      fireEvent.click(retryButton);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
    });
  });

  describe('Responsive Behavior', () => {
    test('renders without chart type selector on non-price tabs', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockStockData,
      });

      renderWithRouter(<ChartDashboard />);

      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });

      // Chart type selector should be visible on price tab
      expect(screen.getByLabelText('Chart Type')).toBeInTheDocument();

      // Switch to volume tab
      const volumeTab = screen.getByText('Volume Analysis');
      fireEvent.click(volumeTab);

      // Chart type selector should not be visible on volume tab
      expect(screen.queryByLabelText('Chart Type')).not.toBeInTheDocument();
    });
  });
});