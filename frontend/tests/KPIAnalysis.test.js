import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import axios from 'axios';
import KPIAnalysis from '../src/components/KPIAnalysis';

// Mock axios
jest.mock('axios');
const mockedAxios = axios;

// Mock Chart.js components
jest.mock('react-chartjs-2', () => ({
  Doughnut: ({ data, options }) => (
    <div data-testid="doughnut-chart" data-chart-data={JSON.stringify(data)} data-chart-options={JSON.stringify(options)}>
      Mocked Doughnut Chart
    </div>
  ),
  Line: ({ data, options }) => (
    <div data-testid="line-chart" data-chart-data={JSON.stringify(data)} data-chart-options={JSON.stringify(options)}>
      Mocked Line Chart
    </div>
  )
}));

// Mock react-router-dom useParams
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useParams: () => ({ symbol: 'AAPL' })
}));

// Mock KPI data
const mockKPIData = {
  symbol: 'AAPL',
  timestamp: '2024-01-15T10:30:00Z',
  current_price: 185.25,
  indicators: {
    trend: {
      macd: {
        macd_line: 0.0234,
        signal_line: 0.0189,
        histogram: 0.0045,
        signal: 'bullish_crossover',
        interpretation: 'MACD line crossed above signal line, indicating potential bullish momentum'
      },
      sma_20: {
        value: 182.45,
        signal: 'bullish',
        interpretation: 'Price is above 20-day SMA, indicating upward trend'
      },
      sma_50: {
        value: 178.90,
        signal: 'bullish',
        interpretation: 'Price is above 50-day SMA, confirming upward trend'
      },
      bollinger_bands: {
        upper: 188.50,
        middle: 182.45,
        lower: 176.40,
        bandwidth: 0.0658,
        percent_b: 0.73,
        signal: 'neutral',
        interpretation: 'Price is within normal range of Bollinger Bands'
      }
    },
    momentum: {
      rsi: {
        value: 65.8,
        signal: 'neutral',
        interpretation: 'RSI indicates neutral momentum, neither overbought nor oversold'
      },
      stochastic: {
        k_percent: 72.3,
        d_percent: 68.9,
        signal: 'overbought',
        interpretation: 'Stochastic oscillator suggests potential overbought conditions'
      },
      williams_r: {
        value: -25.4,
        signal: 'neutral',
        interpretation: 'Williams %R indicates neutral momentum conditions'
      },
      cci: {
        value: 45.2,
        signal: 'neutral',
        interpretation: 'CCI shows neutral momentum with no extreme conditions'
      }
    }
  },
  overall_signal: 'buy',
  confidence_score: 72.5,
  recommendations: [
    'Consider buying on current bullish momentum',
    'Monitor for potential overbought conditions',
    'Set stop-loss below 20-day SMA at $182.45'
  ]
};

const renderKPIAnalysis = () => {
  return render(
    <BrowserRouter>
      <KPIAnalysis />
    </BrowserRouter>
  );
};

describe('KPIAnalysis Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Loading State', () => {
    it('should display loading spinner while fetching data', () => {
      mockedAxios.get.mockImplementation(() => new Promise(() => {})); // Never resolves
      
      renderKPIAnalysis();
      
      expect(screen.getByText('Loading KPI analysis for AAPL...')).toBeInTheDocument();
      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
    });
  });

  describe('Error Handling', () => {
    it('should display error message when API call fails', async () => {
      const errorMessage = 'Failed to fetch KPI analysis';
      mockedAxios.get.mockRejectedValue({
        response: {
          data: {
            detail: {
              message: errorMessage
            }
          }
        }
      });

      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Error Loading KPI Analysis')).toBeInTheDocument();
        expect(screen.getByText(errorMessage)).toBeInTheDocument();
      });
    });

    it('should display generic error message when no specific error is provided', async () => {
      mockedAxios.get.mockRejectedValue(new Error('Network error'));

      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Failed to fetch KPI analysis')).toBeInTheDocument();
      });
    });

    it('should allow retry when error occurs', async () => {
      mockedAxios.get
        .mockRejectedValueOnce(new Error('Network error'))
        .mockResolvedValueOnce({ data: mockKPIData });

      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Try Again')).toBeInTheDocument();
      });

      fireEvent.click(screen.getByText('Try Again'));

      await waitFor(() => {
        expect(screen.getByText('KPI Analysis for AAPL')).toBeInTheDocument();
      });
    });
  });

  describe('Successful Data Loading', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display KPI analysis header with stock symbol and price', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('KPI Analysis for AAPL')).toBeInTheDocument();
        expect(screen.getByText('Current Price: $185.25')).toBeInTheDocument();
      });
    });

    it('should display overall signal and confidence score', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('BUY')).toBeInTheDocument();
        expect(screen.getByText('73%')).toBeInTheDocument();
        expect(screen.getByText('Confidence')).toBeInTheDocument();
      });
    });

    it('should display recommendations when available', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Recommendations')).toBeInTheDocument();
        expect(screen.getByText('Consider buying on current bullish momentum')).toBeInTheDocument();
        expect(screen.getByText('Monitor for potential overbought conditions')).toBeInTheDocument();
      });
    });

    it('should render gauge charts for confidence score', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const gaugeCharts = screen.getAllByTestId('doughnut-chart');
        expect(gaugeCharts.length).toBeGreaterThan(0);
      });
    });
  });

  describe('Indicator Selection', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display indicator selection checkboxes', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Select Technical Indicators')).toBeInTheDocument();
        expect(screen.getByLabelText(/MACD/)).toBeInTheDocument();
        expect(screen.getByLabelText(/RSI/)).toBeInTheDocument();
        expect(screen.getByLabelText(/Simple Moving Average/)).toBeInTheDocument();
        expect(screen.getByLabelText(/Bollinger Bands/)).toBeInTheDocument();
      });
    });

    it('should have default indicators selected', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByLabelText(/MACD/)).toBeChecked();
        expect(screen.getByLabelText(/RSI/)).toBeChecked();
        expect(screen.getByLabelText(/Simple Moving Average/)).toBeChecked();
        expect(screen.getByLabelText(/Bollinger Bands/)).toBeChecked();
      });
    });

    it('should update selection when checkbox is clicked', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const macdCheckbox = screen.getByLabelText(/MACD/);
        expect(macdCheckbox).toBeChecked();
        
        fireEvent.click(macdCheckbox);
        expect(macdCheckbox).not.toBeChecked();
      });
    });

    it('should refetch data when indicator selection changes', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledWith('/api/analytics/AAPL/kpi?indicators=macd,rsi,sma,bollinger');
      });

      const rsiCheckbox = screen.getByLabelText(/RSI/);
      fireEvent.click(rsiCheckbox);

      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledWith('/api/analytics/AAPL/kpi?indicators=macd,sma,bollinger');
      });
    });
  });

  describe('Technical Indicators Display', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display trend indicators section', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Trend Indicators')).toBeInTheDocument();
        // Look for indicator cards specifically
        const indicatorCards = document.querySelectorAll('.indicator-card h4');
        const cardTexts = Array.from(indicatorCards).map(card => card.textContent);
        expect(cardTexts).toContain('MACD');
        expect(cardTexts).toContain('BOLLINGER_BANDS');
      });
    });

    it('should display momentum indicators section', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Momentum Indicators')).toBeInTheDocument();
        // Look for indicator cards specifically
        const indicatorCards = document.querySelectorAll('.indicator-card h4');
        const cardTexts = Array.from(indicatorCards).map(card => card.textContent);
        expect(cardTexts).toContain('RSI');
        expect(cardTexts).toContain('Stochastic Oscillator');
      });
    });

    it('should display additional momentum indicators', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Momentum Indicators')).toBeInTheDocument();
        // Look for indicator cards specifically
        const indicatorCards = document.querySelectorAll('.indicator-card h4');
        const cardTexts = Array.from(indicatorCards).map(card => card.textContent);
        expect(cardTexts).toContain('Williams %R');
        expect(cardTexts).toContain('Commodity Channel Index');
      });
    });

    it('should display signal badges with correct styling', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const signalBadges = document.querySelectorAll('.signal-badge');
        expect(signalBadges.length).toBeGreaterThan(0);
        
        // Check for specific signal badge content
        const badgeTexts = Array.from(signalBadges).map(badge => badge.textContent);
        expect(badgeTexts).toContain('bullish_crossover');
        expect(badgeTexts).toContain('neutral');
      });
    });

    it('should display indicator interpretations', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('MACD line crossed above signal line, indicating potential bullish momentum')).toBeInTheDocument();
        expect(screen.getByText('RSI indicates neutral momentum, neither overbought nor oversold')).toBeInTheDocument();
      });
    });
  });

  describe('MACD Indicator Display', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display MACD values correctly', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('MACD: 0.0234')).toBeInTheDocument();
        expect(screen.getByText('Signal: 0.0189')).toBeInTheDocument();
        expect(screen.getByText('Histogram: 0.0045')).toBeInTheDocument();
      });
    });
  });

  describe('RSI Indicator Display', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display RSI gauge chart', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const gaugeCharts = screen.getAllByTestId('doughnut-chart');
        expect(gaugeCharts.length).toBeGreaterThan(1); // At least confidence + RSI
      });
    });

    it('should display RSI zones', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Overbought (70+)')).toBeInTheDocument();
        expect(screen.getByText('Neutral (30-70)')).toBeInTheDocument();
        expect(screen.getByText('Oversold (0-30)')).toBeInTheDocument();
      });
    });
  });

  describe('Bollinger Bands Display', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display Bollinger Bands values', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        // Check that Bollinger Bands display is present
        const bollingerDisplay = document.querySelector('.bollinger-display');
        expect(bollingerDisplay).toBeInTheDocument();
        
        // Check for the presence of band elements
        const bands = document.querySelectorAll('.band');
        expect(bands.length).toBeGreaterThan(0);
      });
    });
  });

  describe('Additional Momentum Indicators Display', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display Williams %R gauge chart', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const gaugeCharts = screen.getAllByTestId('doughnut-chart');
        expect(gaugeCharts.length).toBeGreaterThan(2); // At least confidence + RSI + Williams %R
      });
    });

    it('should display CCI value', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('45.20')).toBeInTheDocument();
      });
    });
  });

  describe('Refresh Functionality', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should display refresh button', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('Refresh Data')).toBeInTheDocument();
      });
    });

    it('should show refreshing state when refresh is clicked', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const refreshButton = screen.getByText('Refresh Data');
        fireEvent.click(refreshButton);
        expect(screen.getByText('Refreshing...')).toBeInTheDocument();
      });
    });

    it('should refetch data when refresh is clicked', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledTimes(1);
        
        const refreshButton = screen.getByText('Refresh Data');
        fireEvent.click(refreshButton);
      });

      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledTimes(2);
      });
    });
  });

  describe('Responsive Design', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should apply responsive CSS classes', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const kpiAnalysis = document.querySelector('.kpi-analysis');
        expect(kpiAnalysis).toBeInTheDocument();
        
        const indicatorsGrid = document.querySelector('.indicators-grid');
        expect(indicatorsGrid).toBeInTheDocument();
      });
    });
  });

  describe('Signal Color Coding', () => {
    beforeEach(() => {
      mockedAxios.get.mockResolvedValue({ data: mockKPIData });
    });

    it('should apply correct CSS classes for different signals', async () => {
      renderKPIAnalysis();

      await waitFor(() => {
        const buySignal = document.querySelector('.signal-display.buy');
        expect(buySignal).toBeInTheDocument();
        
        const bullishBadges = document.querySelectorAll('.signal-badge.bullish_crossover');
        expect(bullishBadges.length).toBeGreaterThan(0);
      });
    });
  });

  describe('Data Validation', () => {
    it('should handle missing indicator data gracefully', async () => {
      const incompleteData = {
        ...mockKPIData,
        indicators: {
          trend: {
            macd: {
              signal: 'neutral',
              interpretation: 'MACD data incomplete'
            }
          }
        }
      };

      mockedAxios.get.mockResolvedValue({ data: incompleteData });
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.getByText('KPI Analysis for AAPL')).toBeInTheDocument();
        // Should not crash with incomplete data
      });
    });

    it('should handle empty recommendations array', async () => {
      const dataWithoutRecommendations = {
        ...mockKPIData,
        recommendations: []
      };

      mockedAxios.get.mockResolvedValue({ data: dataWithoutRecommendations });
      renderKPIAnalysis();

      await waitFor(() => {
        expect(screen.queryByText('Recommendations')).not.toBeInTheDocument();
      });
    });
  });
});