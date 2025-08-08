import React, { useState, useEffect } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, PointElement, LineElement } from 'chart.js';
import { Doughnut } from 'react-chartjs-2';
import LoadingSpinner, { KPICardSkeleton } from './LoadingSpinner';
import ErrorMessage, { FullPageError } from './ErrorMessage';
import { OfflineNotification, useOnlineStatus } from '../utils/offlineDetection';
import { stockApi, classifyError } from '../utils/apiUtils';

// Register Chart.js components
ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, PointElement, LineElement);

const KPIAnalysis = () => {
    const { symbol } = useParams();
    const [searchParams] = useSearchParams();
    const [kpiData, setKpiData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [selectedIndicators, setSelectedIndicators] = useState(['macd', 'rsi', 'sma', 'bollinger']);
    const [refreshing, setRefreshing] = useState(false);
    const [retryCount, setRetryCount] = useState(0);
    const [timeRange, setTimeRange] = useState('1y');
    const [displayedDateRange, setDisplayedDateRange] = useState('');
    const { isOnline } = useOnlineStatus();

    // Available indicators for multi-select
    const availableIndicators = [
        { value: 'macd', label: 'MACD', category: 'trend' },
        { value: 'rsi', label: 'RSI', category: 'momentum' },
        { value: 'sma', label: 'Simple Moving Average', category: 'trend' },
        { value: 'ema', label: 'Exponential Moving Average', category: 'trend' },
        { value: 'bollinger', label: 'Bollinger Bands', category: 'trend' },
        { value: 'stochastic', label: 'Stochastic Oscillator', category: 'momentum' },
        { value: 'williams_r', label: 'Williams %R', category: 'momentum' },
        { value: 'cci', label: 'Commodity Channel Index', category: 'momentum' }
    ];

    // Parse URL parameters
    useEffect(() => {
        const urlPeriod = searchParams.get('period');
        const urlStartDate = searchParams.get('startDate');
        const urlEndDate = searchParams.get('endDate');

        if (urlPeriod === 'custom' && urlStartDate && urlEndDate) {
            setTimeRange('custom');
            setDisplayedDateRange(`${urlStartDate} to ${urlEndDate}`);
        } else if (urlPeriod && urlPeriod !== 'custom') {
            setTimeRange(urlPeriod);
            setDisplayedDateRange('');
        }
    }, [searchParams]);

    const fetchKPIData = async (indicators = selectedIndicators) => {
        if (!isOnline) {
            setError(new Error('You are offline. Please check your connection and try again.'));
            setLoading(false);
            setRefreshing(false);
            return;
        }

        try {
            setError(null);
            const response = await stockApi.getKPIAnalysis(symbol, indicators, {
                maxRetries: retryCount < 3 ? 3 - retryCount : 0
            });
            setKpiData(response.data);
            setRetryCount(0);
        } catch (err) {
            console.error('Error fetching KPI data:', err);
            setError(err);
            setRetryCount(prev => prev + 1);
        } finally {
            setLoading(false);
            setRefreshing(false);
        }
    };

    useEffect(() => {
        if (symbol) {
            setLoading(true);
            fetchKPIData();
        }
    }, [symbol]);

    const handleIndicatorChange = (indicatorValue) => {
        const newSelection = selectedIndicators.includes(indicatorValue)
            ? selectedIndicators.filter(ind => ind !== indicatorValue)
            : [...selectedIndicators, indicatorValue];

        setSelectedIndicators(newSelection);

        // Refetch data with new selection
        if (newSelection.length > 0) {
            setLoading(true);
            fetchKPIData(newSelection);
        }
    };

    const handleRefresh = () => {
        setRefreshing(true);
        fetchKPIData();
    };

    const handleForceRefresh = async () => {
        if (!isOnline) {
            setError(new Error('You are offline. Please check your connection and try again.'));
            return;
        }

        setRefreshing(true);
        setError(null);

        try {
            const response = await stockApi.getKPIAnalysis(symbol, selectedIndicators, {
                maxRetries: 3,
                forceRefresh: true
            });
            setKpiData(response.data);
            setRetryCount(0);
        } catch (err) {
            console.error('Error force refreshing KPI data:', err);
            setError(err);
        } finally {
            setRefreshing(false);
        }
    };

    const getSignalColor = (signal) => {
        switch (signal?.toLowerCase()) {
            case 'strong_buy':
            case 'buy':
            case 'bullish':
            case 'bullish_crossover':
                return '#28a745';
            case 'strong_sell':
            case 'sell':
            case 'bearish':
            case 'bearish_crossover':
                return '#dc3545';
            case 'overbought':
                return '#fd7e14';
            case 'oversold':
                return '#20c997';
            case 'hold':
            case 'neutral':
            default:
                return '#6c757d';
        }
    };

    const getConfidenceGaugeData = (score) => {
        const percentage = Math.round(score);
        return {
            datasets: [{
                data: [percentage, 100 - percentage],
                backgroundColor: [
                    percentage >= 70 ? '#28a745' : percentage >= 40 ? '#ffc107' : '#dc3545',
                    '#e9ecef'
                ],
                borderWidth: 0,
                cutout: '70%'
            }]
        };
    };

    const renderGaugeChart = (value, max = 100, label, signal) => {
        const percentage = Math.round((value / max) * 100);
        const data = {
            datasets: [{
                data: [percentage, 100 - percentage],
                backgroundColor: [getSignalColor(signal), '#e9ecef'],
                borderWidth: 0,
                cutout: '70%'
            }]
        };

        const options = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: { enabled: false }
            }
        };

        return (
            <div className="gauge-container">
                <div className="gauge-chart">
                    <Doughnut data={data} options={options} />
                    <div className="gauge-center">
                        <div className="gauge-value">{typeof value === 'number' ? value.toFixed(2) : value}</div>
                        <div className="gauge-label">{label}</div>
                    </div>
                </div>
            </div>
        );
    };

    const renderTrendIndicator = (current, previous, label) => {
        const isUp = current > previous;
        return (
            <div className="trend-indicator">
                <span className="trend-label">{label}</span>
                <span className={`trend-arrow ${isUp ? 'up' : 'down'}`}>
                    {isUp ? '↗' : '↘'}
                </span>
                <span className="trend-value">{current?.toFixed(2)}</span>
            </div>
        );
    };

    const renderIndicatorCard = (indicator, data, category) => {
        if (!data) return null;

        return (
            <div className="card h-100 shadow-sm">
                <div className="card-header d-flex justify-content-between align-items-center py-2">
                    <h4 className="card-title h6 mb-0">
                        {availableIndicators.find(ind => ind.value === indicator)?.label || indicator.toUpperCase()}
                    </h4>
                    <span className={`badge signal-badge ${data.signal?.toLowerCase()}`}>
                        {data.signal || 'N/A'}
                    </span>
                </div>

                <div className="card-body p-3">
                    {/* Render different visualizations based on indicator type */}
                    {indicator === 'rsi' && (
                        <div className="rsi-display">
                            {renderGaugeChart(data.value, 100, 'RSI', data.signal)}
                            <div className="rsi-zones">
                                <div className="zone overbought">Overbought (70+)</div>
                                <div className="zone neutral">Neutral (30-70)</div>
                                <div className="zone oversold">Oversold (0-30)</div>
                            </div>
                        </div>
                    )}

                    {indicator === 'macd' && data.macd_line !== undefined && (
                        <div className="macd-display">
                            <div className="macd-values">
                                <div className="macd-line">MACD: {data.macd_line?.toFixed(4)}</div>
                                <div className="signal-line">Signal: {data.signal_line?.toFixed(4)}</div>
                                <div className="histogram">Histogram: {data.histogram?.toFixed(4)}</div>
                            </div>
                            <div className="macd-chart-placeholder">
                                <div className={`macd-bar ${data.histogram > 0 ? 'positive' : 'negative'}`}
                                    style={{ height: `${Math.abs(data.histogram) * 1000}px`, maxHeight: '50px' }}>
                                </div>
                            </div>
                        </div>
                    )}

                    {(indicator === 'sma' || indicator === 'ema') && (
                        <div className="ma-display">
                            {Object.entries(data).map(([period, value]) => (
                                <div key={period} className="ma-item">
                                    <span className="ma-period">{period.replace('_', ' ').toUpperCase()}</span>
                                    <span className="ma-value">{value?.value?.toFixed(2) || value?.toFixed(2)}</span>
                                </div>
                            ))}
                        </div>
                    )}

                    {(indicator === 'bollinger' || indicator === 'bollinger_bands') && data.upper && (
                        <div className="bollinger-display">
                            <div className="bollinger-bands">
                                <div className="band upper">Upper: {data.upper?.toFixed(2)}</div>
                                <div className="band middle">Middle: {data.middle?.toFixed(2)}</div>
                                <div className="band lower">Lower: {data.lower?.toFixed(2)}</div>
                            </div>
                            <div className="bollinger-metrics">
                                <div>Bandwidth: {data.bandwidth?.toFixed(4)}</div>
                                <div>%B: {data.percent_b?.toFixed(2)}</div>
                            </div>
                        </div>
                    )}

                    {indicator === 'stochastic' && data.k_percent !== undefined && (
                        <div className="stochastic-display">
                            {renderGaugeChart(data.k_percent, 100, '%K', data.signal)}
                            <div className="stochastic-values">
                                <div>%K: {data.k_percent?.toFixed(2)}</div>
                                <div>%D: {data.d_percent?.toFixed(2)}</div>
                            </div>
                        </div>
                    )}

                    {indicator === 'williams_r' && data.value !== undefined && (
                        <div className="williams-r-display">
                            {renderGaugeChart(Math.abs(data.value), 100, 'Williams %R', data.signal)}
                            <div className="williams-r-zones">
                                <div className="zone overbought">Overbought (-20 to 0)</div>
                                <div className="zone neutral">Neutral (-80 to -20)</div>
                                <div className="zone oversold">Oversold (-100 to -80)</div>
                            </div>
                        </div>
                    )}

                    {indicator === 'cci' && data.value !== undefined && (
                        <div className="cci-display">
                            <div className="cci-value">
                                <span className="cci-number">{data.value?.toFixed(2)}</span>
                            </div>
                            <div className="cci-zones">
                                <div className="zone overbought">Overbought (+100)</div>
                                <div className="zone neutral">Neutral (-100 to +100)</div>
                                <div className="zone oversold">Oversold (-100)</div>
                            </div>
                        </div>
                    )}

                    <div className="mt-3 p-2 bg-light rounded">
                        <small className="text-muted">
                            {data.interpretation || 'No interpretation available'}
                        </small>
                    </div>
                </div>
            </div>
        );
    };

    if (loading) {
        return (
            <div className="container-fluid px-2 px-md-3">
                <div className="kpi-analysis bg-white rounded shadow-sm">
                    <div className="p-3 p-md-4">
                        <div className="row align-items-center mb-3 mb-md-4">
                            <div className="col-12 col-md-8 mb-2 mb-md-0">
                                <h2 className="h4 h3-md mb-2">
                                    <span className="d-none d-sm-inline">KPI Analysis for </span>
                                    <span className="fw-bold text-primary">{symbol}</span>
                                </h2>
                            </div>
                        </div>

                        <div className="d-flex flex-column align-items-center justify-content-center p-3 mb-4">
                            <LoadingSpinner 
                                size="large" 
                                message={`Loading KPI analysis for ${symbol}...`}
                                className="mb-3"
                            />
                        </div>

                        {/* Skeleton loaders for KPI cards */}
                        <div className="row g-3">
                            {Array.from({ length: 6 }).map((_, index) => (
                                <div key={index} className="col-12 col-lg-6 col-xl-4">
                                    <KPICardSkeleton />
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="container-fluid px-2 px-md-3">
                <div className="kpi-analysis bg-white rounded shadow-sm">
                    <OfflineNotification onRetry={() => {
                        setLoading(true);
                        setError(null);
                        fetchKPIData();
                    }} />
                    <FullPageError
                        error={error}
                        onRetry={() => {
                            setLoading(true);
                            setError(null);
                            fetchKPIData();
                        }}
                        title="Error Loading KPI Analysis"
                        className="p-5"
                    />
                </div>
            </div>
        );
    }

    return (
        <div className="container-fluid px-2 px-md-3">
            <div className="kpi-analysis bg-white rounded shadow-sm">
                <div className="p-3 p-md-4">
                    {/* Header with responsive layout */}
                    <div className="row align-items-center mb-3 mb-md-4">
                        <div className="col-12 col-md-8 mb-2 mb-md-0">
                            <h2 className="h4 h3-md mb-2">
                                <span className="d-none d-sm-inline">KPI Analysis for </span>
                                <span className="fw-bold text-primary">{symbol}</span>
                            </h2>
                            <div className="d-flex flex-wrap gap-3 small text-muted">
                                <span>
                                    <strong>Price:</strong> ${kpiData?.current_price?.toFixed(2) || 'N/A'}
                                </span>
                                <span>
                                    <strong>Period:</strong> {displayedDateRange || timeRange.toUpperCase()}
                                </span>
                                <span>
                                    <strong>Updated:</strong> {kpiData?.timestamp ? new Date(kpiData.timestamp).toLocaleDateString() : 'N/A'}
                                </span>
                            </div>
                        </div>

                        <div className="col-12 col-md-4 text-md-end">
                            <div className="d-flex gap-2 justify-content-md-end">
                                <button
                                    className="btn btn-outline-primary btn-sm"
                                    onClick={handleRefresh}
                                    disabled={refreshing}
                                    title="Refresh data (may use cached data)"
                                >
                                    {refreshing ? (
                                        <>
                                            <LoadingSpinner size="small" showMessage={false} inline />
                                            <span className="ms-1 d-none d-lg-inline">Loading...</span>
                                        </>
                                    ) : (
                                        <>
                                            <i className="bi bi-arrow-clockwise me-1"></i>
                                            <span className="d-none d-lg-inline">Refresh</span>
                                            <span className="d-lg-none">↻</span>
                                        </>
                                    )}
                                </button>
                                <button
                                    className="btn btn-success btn-sm"
                                    onClick={handleForceRefresh}
                                    disabled={refreshing}
                                    title="Force refresh data from source (bypasses cache)"
                                >
                                    {refreshing ? (
                                        <>
                                            <LoadingSpinner size="small" showMessage={false} inline />
                                            <span className="ms-1 d-none d-lg-inline">Loading...</span>
                                        </>
                                    ) : (
                                        <>
                                            <i className="bi bi-cloud-download me-1"></i>
                                            <span className="d-none d-lg-inline">Force Refresh</span>
                                            <span className="d-lg-none">⟳</span>
                                        </>
                                    )}
                                </button>
                            </div>
                        </div>
                    </div>

                    {/* Indicator Selection */}
                    <div className="mb-4 p-3 bg-light rounded">
                        <h3 className="h5 mb-3">Select Technical Indicators</h3>
                        <div className="row g-2">
                            {availableIndicators.map(indicator => (
                                <div key={indicator.value} className="col-12 col-sm-6 col-lg-4 col-xl-3">
                                    <div className="form-check">
                                        <input
                                            className="form-check-input"
                                            type="checkbox"
                                            id={`indicator-${indicator.value}`}
                                            checked={selectedIndicators.includes(indicator.value)}
                                            onChange={() => handleIndicatorChange(indicator.value)}
                                        />
                                        <label className="form-check-label small" htmlFor={`indicator-${indicator.value}`}>
                                            <span className="fw-medium">{indicator.label}</span>
                                            <span className="text-muted ms-1">({indicator.category})</span>
                                        </label>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Overall Signal and Confidence */}
                    <div className="row g-3 mb-4">
                        <div className="col-12 col-md-6">
                            <div className="bg-light p-3 p-md-4 rounded text-center">
                                <h3 className="h5 mb-3">Overall Signal</h3>
                                <div className={`signal-display p-3 rounded fw-bold text-white ${kpiData?.overall_signal?.toLowerCase()}`}>
                                    {kpiData?.overall_signal?.replace('_', ' ').toUpperCase() || 'N/A'}
                                </div>
                            </div>
                        </div>

                        <div className="col-12 col-md-6">
                            <div className="bg-light p-3 p-md-4 rounded text-center">
                                <h3 className="h5 mb-3">Confidence Score</h3>
                                <div className="d-flex justify-content-center">
                                    <div className="position-relative" style={{width: '150px', height: '150px'}}>
                                        <Doughnut
                                            data={getConfidenceGaugeData(kpiData?.confidence_score || 0)}
                                            options={{
                                                responsive: true,
                                                maintainAspectRatio: false,
                                                plugins: {
                                                    legend: { display: false },
                                                    tooltip: { enabled: false }
                                                }
                                            }}
                                        />
                                        <div className="position-absolute top-50 start-50 translate-middle text-center">
                                            <div className="h4 mb-0">{Math.round(kpiData?.confidence_score || 0)}%</div>
                                            <div className="small text-muted">Confidence</div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Recommendations */}
                    {kpiData?.recommendations && kpiData.recommendations.length > 0 && (
                        <div className="alert alert-info mb-4">
                            <h3 className="h5 mb-3">
                                <i className="bi bi-lightbulb me-2"></i>
                                Recommendations
                            </h3>
                            <ul className="list-unstyled mb-0">
                                {kpiData.recommendations.map((rec, index) => (
                                    <li key={index} className="mb-2 small">
                                        <i className="bi bi-check-circle text-success me-2"></i>
                                        {rec}
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}

                    {/* Technical Indicators */}
                    <div className="indicators-grid">
                        {/* Trend Indicators */}
                        {kpiData?.indicators?.trend && (
                            <div className="mb-4">
                                <h3 className="h5 mb-3 pb-2 border-bottom">
                                    <i className="bi bi-graph-up me-2"></i>
                                    Trend Indicators
                                </h3>
                                <div className="row g-3">
                                    {Object.entries(kpiData.indicators.trend).map(([indicator, data]) => (
                                        <div key={indicator} className="col-12 col-lg-6 col-xl-4">
                                            {renderIndicatorCard(indicator, data, 'trend')}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Momentum Indicators */}
                        {kpiData?.indicators?.momentum && (
                            <div className="mb-4">
                                <h3 className="h5 mb-3 pb-2 border-bottom">
                                    <i className="bi bi-speedometer2 me-2"></i>
                                    Momentum Indicators
                                </h3>
                                <div className="row g-3">
                                    {Object.entries(kpiData.indicators.momentum).map(([indicator, data]) => (
                                        <div key={indicator} className="col-12 col-lg-6 col-xl-4">
                                            {renderIndicatorCard(indicator, data, 'momentum')}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Volume Indicators */}
                        {kpiData?.indicators?.volume && (
                            <div className="mb-4">
                                <h3 className="h5 mb-3 pb-2 border-bottom">
                                    <i className="bi bi-bar-chart me-2"></i>
                                    Volume Indicators
                                </h3>
                                <div className="row g-3">
                                    {Object.entries(kpiData.indicators.volume).map(([indicator, data]) => (
                                        <div key={indicator} className="col-12 col-lg-6 col-xl-4">
                                            {renderIndicatorCard(indicator, data, 'volume')}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default KPIAnalysis;