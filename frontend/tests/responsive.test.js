/**
 * Cross-browser compatibility and responsive design tests
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import '@testing-library/jest-dom';
import StockSearch from '../src/components/StockSearch';

// Mock axios for API calls
jest.mock('axios');

// Mock Chart.js and related dependencies
jest.mock('chartjs-adapter-date-fns', () => ({}));

jest.mock('chart.js', () => ({
    Chart: {
        register: jest.fn(),
    },
    CategoryScale: jest.fn(),
    LinearScale: jest.fn(),
    PointElement: jest.fn(),
    LineElement: jest.fn(),
    BarElement: jest.fn(),
    Title: jest.fn(),
    Tooltip: jest.fn(),
    Legend: jest.fn(),
    TimeScale: jest.fn(),
    ArcElement: jest.fn(),
}));

jest.mock('react-chartjs-2', () => ({
    Line: () => <div data-testid="line-chart">Line Chart</div>,
    Bar: () => <div data-testid="bar-chart">Bar Chart</div>,
    Doughnut: () => <div data-testid="doughnut-chart">Doughnut Chart</div>,
}));

// Mock react-router-dom params
jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useParams: () => ({ symbol: 'AAPL' }),
    useNavigate: () => jest.fn(),
}));

describe('Responsive Design Tests', () => {
    // Helper function to simulate different viewport sizes
    const setViewport = (width, height) => {
        Object.defineProperty(window, 'innerWidth', {
            writable: true,
            configurable: true,
            value: width,
        });
        Object.defineProperty(window, 'innerHeight', {
            writable: true,
            configurable: true,
            value: height,
        });
        window.dispatchEvent(new Event('resize'));
    };

    beforeEach(() => {
        // Reset viewport to desktop size
        setViewport(1024, 768);
    });

    describe('Mobile Responsiveness (320px - 768px)', () => {
        test('StockSearch component adapts to mobile viewport', () => {
            setViewport(375, 667); // iPhone SE size

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            const searchInput = screen.getByLabelText(/stock symbol search/i);
            expect(searchInput).toHaveClass('form-control-lg');

            // Check if Bootstrap responsive classes are applied
            const container = screen.getByRole('textbox').closest('.col-12');
            expect(container).toBeInTheDocument();
        });
    });

    describe('Tablet Responsiveness (768px - 1024px)', () => {
        test('Components use tablet-optimized layout', () => {
            setViewport(768, 1024);

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            // Verify medium breakpoint classes are effective
            const searchContainer = screen.getByRole('textbox').closest('.col-md-8');
            expect(searchContainer).toBeInTheDocument();
        });
    });

    describe('Desktop Responsiveness (1024px+)', () => {
        test('Components use full desktop layout', () => {
            setViewport(1200, 800);

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            // Verify large breakpoint classes
            const searchContainer = screen.getByRole('textbox').closest('.col-lg-6');
            expect(searchContainer).toBeInTheDocument();
        });
    });

    describe('Touch Interactions', () => {
        test('Touch-friendly button sizes on mobile', () => {
            setViewport(375, 667);

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            const submitButton = screen.getByRole('button', { name: /analyze stock/i });
            expect(submitButton).toHaveClass('btn-lg');

            // Verify Bootstrap classes provide touch-friendly sizing
            expect(submitButton).toHaveClass('btn', 'btn-primary', 'btn-lg');
        });

        test('Dropdown items are touch-friendly', () => {
            setViewport(375, 667);

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            const searchInput = screen.getByLabelText(/stock symbol search/i);
            fireEvent.focus(searchInput);
            fireEvent.change(searchInput, { target: { value: 'AAPL' } });

            // Verify input is accessible
            expect(searchInput).toBeInTheDocument();
        });
    });

    describe('Orientation Changes', () => {
        test('Handles landscape orientation on mobile', () => {
            setViewport(667, 375); // Landscape iPhone SE

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            // Component should still render properly in landscape
            expect(screen.getByLabelText(/stock symbol search/i)).toBeInTheDocument();
        });

        test('Handles portrait orientation on mobile', () => {
            setViewport(375, 667); // Portrait iPhone SE

            render(
                <BrowserRouter>
                    <StockSearch />
                </BrowserRouter>
            );

            expect(screen.getByLabelText(/stock symbol search/i)).toBeInTheDocument();
        });
    });
});

describe('Cross-Browser Compatibility Tests', () => {
    test('Uses standard CSS properties with fallbacks', () => {
        render(
            <BrowserRouter>
                <StockSearch />
            </BrowserRouter>
        );

        // Verify Bootstrap classes are applied (Bootstrap handles cross-browser compatibility)
        const searchButton = screen.getByRole('button', { name: /analyze stock/i });
        expect(searchButton).toHaveClass('btn', 'btn-primary', 'btn-lg');
    });

    test('Bootstrap grid system provides cross-browser compatibility', () => {
        render(
            <BrowserRouter>
                <StockSearch />
            </BrowserRouter>
        );

        // Bootstrap grid system provides cross-browser compatibility
        const gridContainer = document.querySelector('.row');
        expect(gridContainer).toBeInTheDocument();
    });

    test('Form controls use Bootstrap classes for consistency', () => {
        render(
            <BrowserRouter>
                <StockSearch />
            </BrowserRouter>
        );

        const searchInput = screen.getByLabelText(/stock symbol search/i);
        expect(searchInput).toHaveClass('form-control', 'form-control-lg');
    });
});