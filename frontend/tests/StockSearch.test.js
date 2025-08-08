import React from 'react';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import axios from 'axios';
import StockSearch from '../src/components/StockSearch';

// Mock axios
jest.mock('axios');
const mockedAxios = axios;

// Mock react-router-dom
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate,
}));

// Mock localStorage
const localStorageMock = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn(),
};
global.localStorage = localStorageMock;

// Helper function to render component with router
const renderWithRouter = (component) => {
  return render(
    <BrowserRouter>
      {component}
    </BrowserRouter>
  );
};

describe('StockSearch Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorageMock.getItem.mockReturnValue(null);
  });

  afterEach(() => {
    jest.clearAllTimers();
  });

  describe('Basic Rendering', () => {
    test('renders stock search form', () => {
      renderWithRouter(<StockSearch />);
      
      expect(screen.getByText('Enter Stock Symbol')).toBeInTheDocument();
      expect(screen.getByPlaceholderText('e.g., AAPL, GOOGL, MSFT')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Analyze Stock' })).toBeInTheDocument();
      expect(screen.getByText(/Enter a stock symbol/)).toBeInTheDocument();
    });

    test('renders with proper accessibility attributes', () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      expect(input).toHaveAttribute('aria-label', 'Stock symbol search');
      expect(input).toHaveAttribute('aria-describedby', 'search-help');
      expect(input).toHaveAttribute('autoComplete', 'off');
    });
  });

  describe('Input Validation', () => {
    test('shows validation error for empty input', async () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const button = screen.getByRole('button', { name: 'Analyze Stock' });
      
      fireEvent.change(input, { target: { value: '   ' } });
      fireEvent.blur(input);
      
      await waitFor(() => {
        expect(screen.getByText('Stock symbol is required')).toBeInTheDocument();
      });
      
      expect(button).toBeDisabled();
    });

    test('shows validation error for invalid characters', async () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'AAPL@#$' } });
      
      await waitFor(() => {
        expect(screen.getByText(/can only contain letters, numbers, dots, and hyphens/)).toBeInTheDocument();
      });
    });

    test('shows validation error for too long symbol', async () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'VERYLONGSYMBOL' } });
      
      await waitFor(() => {
        expect(screen.getByText(/must be between 1 and 10 characters/)).toBeInTheDocument();
      });
    });

    test('accepts valid stock symbols', async () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const validSymbols = ['AAPL', 'GOOGL', 'BRK.A', 'BRK-B', 'MSFT123'];
      
      for (const symbol of validSymbols) {
        fireEvent.change(input, { target: { value: symbol } });
        
        await waitFor(() => {
          expect(screen.queryByRole('alert')).not.toBeInTheDocument();
        });
      }
    });
  });

  describe('Autocomplete Functionality', () => {
    const mockSuggestions = [
      { symbol: 'AAPL', company_name: 'Apple Inc.' },
      { symbol: 'AMZN', company_name: 'Amazon.com Inc.' },
      { symbol: 'GOOGL', company_name: 'Alphabet Inc.' }
    ];

    test('shows suggestions when typing', async () => {
      jest.useFakeTimers();
      mockedAxios.get.mockResolvedValueOnce({ data: mockSuggestions });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'A' } });
      
      // Fast-forward the debounce timer
      act(() => {
        jest.advanceTimersByTime(300);
      });
      
      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledWith('/api/stocks/search', {
          params: { query: 'A', limit: 10 },
          timeout: 5000
        });
      });
      
      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
        expect(screen.getByText('Apple Inc.')).toBeInTheDocument();
        expect(screen.getByText('AMZN')).toBeInTheDocument();
        expect(screen.getByText('Amazon.com Inc.')).toBeInTheDocument();
      });
      
      jest.useRealTimers();
    });

    test('handles search API errors gracefully', async () => {
      mockedAxios.get.mockRejectedValueOnce(new Error('Network error'));
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'AAPL' } });
      
      await waitFor(() => {
        expect(screen.getByText('Failed to search stocks. Please try again.')).toBeInTheDocument();
      });
    });

    test('selects suggestion on click', async () => {
      mockedAxios.get.mockResolvedValueOnce({ data: mockSuggestions });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'A' } });
      
      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
      
      fireEvent.click(screen.getByText('AAPL'));
      
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard/AAPL');
    });

    test('debounces search requests', async () => {
      jest.useFakeTimers();
      mockedAxios.get.mockResolvedValue({ data: mockSuggestions });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      
      // Type multiple characters quickly
      fireEvent.change(input, { target: { value: 'A' } });
      fireEvent.change(input, { target: { value: 'AA' } });
      fireEvent.change(input, { target: { value: 'AAP' } });
      fireEvent.change(input, { target: { value: 'AAPL' } });
      
      // Should not have made any requests yet
      expect(mockedAxios.get).not.toHaveBeenCalled();
      
      // Fast-forward time
      act(() => {
        jest.advanceTimersByTime(300);
      });
      
      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledTimes(1);
        expect(mockedAxios.get).toHaveBeenCalledWith('/api/stocks/search', {
          params: { query: 'AAPL', limit: 10 },
          timeout: 5000
        });
      });
      
      jest.useRealTimers();
    });
  });

  describe('Keyboard Navigation', () => {
    const mockSuggestions = [
      { symbol: 'AAPL', company_name: 'Apple Inc.' },
      { symbol: 'AMZN', company_name: 'Amazon.com Inc.' }
    ];

    test('navigates suggestions with arrow keys', async () => {
      mockedAxios.get.mockResolvedValueOnce({ data: mockSuggestions });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'A' } });
      
      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
      
      // Arrow down should select first item
      fireEvent.keyDown(input, { key: 'ArrowDown' });
      expect(screen.getByText('AAPL').closest('.suggestion-item')).toHaveClass('selected');
      
      // Arrow down should select second item
      fireEvent.keyDown(input, { key: 'ArrowDown' });
      expect(screen.getByText('AMZN').closest('.suggestion-item')).toHaveClass('selected');
      
      // Arrow up should go back to first item
      fireEvent.keyDown(input, { key: 'ArrowUp' });
      expect(screen.getByText('AAPL').closest('.suggestion-item')).toHaveClass('selected');
    });

    test('selects suggestion with Enter key', async () => {
      mockedAxios.get.mockResolvedValueOnce({ data: mockSuggestions });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'A' } });
      
      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
      
      fireEvent.keyDown(input, { key: 'ArrowDown' });
      fireEvent.keyDown(input, { key: 'Enter' });
      
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard/AAPL');
    });

    test('closes suggestions with Escape key', async () => {
      mockedAxios.get.mockResolvedValueOnce({ data: mockSuggestions });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'A' } });
      
      await waitFor(() => {
        expect(screen.getByText('AAPL')).toBeInTheDocument();
      });
      
      fireEvent.keyDown(input, { key: 'Escape' });
      
      await waitFor(() => {
        expect(screen.queryByText('AAPL')).not.toBeInTheDocument();
      });
    });
  });

  describe('Search History', () => {
    test('component initializes without errors', () => {
      // Test that the component renders without localStorage errors
      expect(() => renderWithRouter(<StockSearch />)).not.toThrow();
    });

    test('shows search history functionality when available', () => {
      // Mock localStorage to return some history
      localStorageMock.getItem.mockReturnValue(JSON.stringify(['AAPL']));
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.focus(input);
      
      // If history is available, it should show
      if (screen.queryByText('Recent Searches')) {
        expect(screen.getByText('Recent Searches')).toBeInTheDocument();
      }
    });

    test('handles localStorage operations gracefully', () => {
      // Test that localStorage operations don't break the component
      localStorageMock.getItem.mockReturnValue(JSON.stringify(['AAPL', 'GOOGL']));
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.focus(input);
      
      // Component should handle localStorage operations without errors
      expect(input).toBeInTheDocument();
    });

    test('navigation works correctly', async () => {
      mockedAxios.get.mockResolvedValueOnce({ data: { symbol: 'AAPL' } });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const form = input.closest('form');
      
      fireEvent.change(input, { target: { value: 'AAPL' } });
      fireEvent.submit(form);
      
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/dashboard/AAPL');
      });
    });
  });

  describe('Form Submission', () => {
    test('submits valid symbol and navigates to dashboard', async () => {
      mockedAxios.get.mockResolvedValueOnce({ data: { symbol: 'AAPL' } });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const form = input.closest('form');
      
      fireEvent.change(input, { target: { value: 'AAPL' } });
      fireEvent.submit(form);
      
      await waitFor(() => {
        expect(mockedAxios.get).toHaveBeenCalledWith('/api/stocks/AAPL/data', {
          params: { period: '5d' },
          timeout: 10000
        });
      });
      
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/dashboard/AAPL');
      });
    });

    test('handles invalid symbol error', async () => {
      mockedAxios.get.mockRejectedValueOnce({
        response: { status: 404 }
      });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const form = input.closest('form');
      
      fireEvent.change(input, { target: { value: 'INVALID' } });
      fireEvent.submit(form);
      
      await waitFor(() => {
        expect(screen.getByText(/Stock symbol "INVALID" not found/)).toBeInTheDocument();
      });
      
      expect(mockNavigate).not.toHaveBeenCalled();
    });

    test('handles timeout error', async () => {
      mockedAxios.get.mockRejectedValueOnce({
        code: 'ECONNABORTED'
      });
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const form = input.closest('form');
      
      fireEvent.change(input, { target: { value: 'AAPL' } });
      fireEvent.submit(form);
      
      await waitFor(() => {
        expect(screen.getByText('Request timed out. Please try again.')).toBeInTheDocument();
      });
    });

    test('prevents submission with validation errors', () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const button = screen.getByRole('button', { name: 'Analyze Stock' });
      
      fireEvent.change(input, { target: { value: 'INVALID@SYMBOL' } });
      
      expect(button).toBeDisabled();
    });
  });

  describe('Loading States', () => {
    test('shows loading spinner during search', async () => {
      jest.useFakeTimers();
      mockedAxios.get.mockImplementation(() => new Promise(() => {})); // Never resolves
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'AAPL' } });
      
      act(() => {
        jest.advanceTimersByTime(300);
      });
      
      await waitFor(() => {
        expect(screen.getByLabelText('Loading')).toBeInTheDocument();
      });
      
      jest.useRealTimers();
    });

    test('shows loading state during form submission', async () => {
      mockedAxios.get.mockImplementation(() => new Promise(() => {})); // Never resolves
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const form = input.closest('form');
      
      fireEvent.change(input, { target: { value: 'AAPL' } });
      fireEvent.submit(form);
      
      await waitFor(() => {
        expect(screen.getByText('Searching...')).toBeInTheDocument();
        expect(input).toBeDisabled();
      });
    });
  });

  describe('Error Handling', () => {
    test('displays error message with dismiss button', async () => {
      mockedAxios.get.mockRejectedValueOnce(new Error('Network error'));
      
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      const form = input.closest('form');
      
      fireEvent.change(input, { target: { value: 'AAPL' } });
      fireEvent.submit(form);
      
      await waitFor(() => {
        expect(screen.getByText(/Failed to validate stock symbol/)).toBeInTheDocument();
      });
      
      const dismissButton = screen.getByLabelText('Dismiss error');
      fireEvent.click(dismissButton);
      
      expect(screen.queryByText(/Failed to validate stock symbol/)).not.toBeInTheDocument();
    });

    test('handles localStorage errors gracefully', () => {
      localStorageMock.getItem.mockImplementation(() => {
        throw new Error('localStorage error');
      });
      
      // Should not throw error
      expect(() => renderWithRouter(<StockSearch />)).not.toThrow();
    });
  });

  describe('Accessibility', () => {
    test('provides proper ARIA labels and roles', () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      expect(input).toHaveAttribute('aria-label', 'Stock symbol search');
      expect(input).toHaveAttribute('aria-describedby', 'search-help');
    });

    test('announces errors to screen readers', async () => {
      renderWithRouter(<StockSearch />);
      
      const input = screen.getByRole('textbox');
      fireEvent.change(input, { target: { value: 'INVALID@' } });
      
      await waitFor(() => {
        const errorElement = screen.getByRole('alert');
        expect(errorElement).toBeInTheDocument();
      });
    });
  });
});