import React, { useState, useEffect } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { Line } from 'react-chartjs-2';
import LoadingSpinner from './LoadingSpinner';
import ErrorMessage, { FullPageError } from './ErrorMessage';
import { OfflineNotification, useOnlineStatus } from '../utils/offlineDetection';
import { stockApi, classifyError } from '../utils/apiUtils';

const MACDAnalysis = () => {
    const { symbol } = useParams();
    const [searchParams] = useSearchParams();
    const [macdData, setMacdData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [refreshing, setRefreshing] = useState(false);
    const [retryCount, setRetryCount] = useState(0);
    const [parameters, setParameters] = useState({
        fastPeriod: 12,
        slowPeriod: 26,
        signalPeriod: 9
    });
    const [timeRange, setTimeRange] = useState('1y');
    const [displayedDateRange, setDisplayedDateRange] = useState('');
    const { isOnline } = useOnlineStatus();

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

    const fetchMACDData = async (forceUpdate = false) => {
        if (!isOnline) {
            setError(new Error('You are offline. Please check your connection and try again.'));
            setLoading(false);
            setRefreshing(false);
            return;
        }

        try {
            setError(null);
            
            // Try to get existing analysis first
            let response;
            try {
                response = await stockApi.getMACDAnalysis(symbol, parameters, {
                    includeDataPoints: true,
                    maxRetries: retryCount < 3 ? 3 - retryCount : 0
                });
            } catch (err) {
                // If no analysis exists or force update requested, calculate new one
                if (err.response?.status === 404 || forceUpdate) {
                    response = await stockApi.calculateMACD(symbol, parameters, {
                        forceRefresh: forceUpdate,
                        maxRetries: retryCount < 3 ? 3 - retryCount : 0
                    });
                } else {
                    throw err;
                }
            }
            
            setMacdData(response.data);
            setRetryCount(0);
        } catch (err) {
            console.error('Error fetching MACD data:', err);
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
            fetchMACDData();
        }
    }, [symbol, parameters]);

    const handleParameterChange = (param, value) => {
        const newParams = { ...parameters, [param]: parseInt(value) };
        
        // Validate parameters
        if (newParams.fastPeriod >= newParams.slowPeriod) {
            return; // Don't update if invalid
        }
        
        setParameters(newParams);
    };

    const handleRefresh = () => {
        setRefreshing(true);
        fetchMACDData(false);
    };

    const handleForceRefresh = () => {
        setRefreshing(true);
        fetchMACDData(true);
    };

    const getSignalColor = (signalType) => {
        switch (signalType?.toLowerCase()) {
            case 'bullish_crossover':
            case 'bullish_momentum':
                return '#28a745';
            case 'bearish_crossover':
            case 'bearish_momentum':
                return '#dc3545';
            case 'weakening_bullish':
                return '#ffc107';
            case 'weakening_bearish':
                return '#fd7e14';
            case 'neutral':
            default:
                return '#6c757d';
        }
    };

    const getSignalIcon = (signalType) => {
        switch (signalType?.toLowerCase()) {
            case 'bullish_crossover':
            case 'bullish_momentum':
                return '📈';
            case 'bearish_crossover':
            case 'bearish_momentum':
                return '📉';
            case 'weakening_bullish':
                return '⚠️';
            case 'weakening_bearish':
                return '⚠️';
            case 'neutral':
            default:
                return '➖';
        }
    };

    const prepareChartData = () => {
        if (!macdData?.data_points) return null;

        const labels = macdData.data_points
            .filter(point => point.diff !== null)
            .map(point => new Date(point.date).toLocaleDateString());

        const diffData = macdData.data_points
            .filter(point => point.diff !== null)
            .map(point => point.diff);

        const deaData = macdData.data_points
            .filter(point => point.dea !== null)
            .map(point => point.dea);

        const macdHistogram = macdData.data_points
            .filter(point => point.macd !== null)
            .map(point => point.macd);

        return {
            labels,
            datasets: [
                {
                    label: 'DIFF (MACD Line)',
                    data: diffData,
                    borderColor: '#007bff',
                    backgroundColor: 'rgba(0, 123, 255, 0.1)',
                    borderWidth: 2,
                    fill: false,
                    tension: 0.1
                },
                {
                    label: 'DEA (Signal Line)',
                    data: deaData,
                    borderColor: '#dc3545',
                    backgroundColor: 'rgba(220, 53, 69, 0.1)',
                    borderWidth: 2,
                    fill: false,
                    tension: 0.1
                },
                {
                    label: 'MACD (Histogram)',
                    data: macdHistogram,
                    type: 'bar',
                    backgroundColor: macdHistogram.map(value => 
                        value >= 0 ? 'rgba(40, 167, 69, 0.6)' : 'rgba(220, 53, 69, 0.6)'
                    ),
                    borderColor: macdHistogram.map(value => 
                        value >= 0 ? '#28a745' : '#dc3545'
                    ),
                    borderWidth: 1
                }
            ]
        };
    };

    const chartOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            title: {
                display: true,
                text: `MACD Analysis for ${symbol} (${parameters.fastPeriod}, ${parameters.slowPeriod}, ${parameters.signalPeriod})`
            },
            legend: {
                display: true,
                position: 'top'
            }
        },
        scales: {
            x: {
                display: true,
                title: {
                    display: true,
                    text: 'Date'
                }
            },
            y: {
                display: true,
                title: {
                    display: true,
                    text: 'Value'
                },
                grid: {
                    color: 'rgba(0, 0, 0, 0.1)'
                }
            }
        },
        interaction: {
            intersect: false,
            mode: 'index'
        }
    };

    if (loading) {
        return (
            <div className="container-fluid px-2 px-md-3">
                <div className="macd-analysis bg-white rounded shadow-sm">
                    <div className="p-5 text-center">
                        <LoadingSpinner size="large" showMessage={true} />
                        <p className="mt-3 text-muted">Loading MACD analysis...</p>
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="container-fluid px-2 px-md-3">
                <div className="macd-analysis bg-white rounded shadow-sm">
                    <OfflineNotification onRetry={handleRefresh} />
                    <FullPageError
                        error={error}
                        onRetry={handleRefresh}
                        title="Error Loading MACD Analysis"
                        className="p-5"
                    />
                </div>
            </div>
        );
    }

    return (
        <div className="container-fluid px-2 px-md-3">
            <div className="macd-analysis bg-white rounded shadow-sm">
                <div className="p-3 p-md-4">
                    {/* Header */}
                    <div className="row align-items-center mb-3 mb-md-4">
                        <div className="col-12 col-md-8 mb-2 mb-md-0">
                            <h2 className="h4 h3-md mb-2">
                                <span className="d-none d-sm-inline">MACD Analysis for </span>
                                <span className="fw-bold text-primary">{symbol}</span>
                            </h2>
                            <div className="d-flex flex-wrap gap-3 small text-muted">
                                <span>
                                    <strong>Price:</strong> ${macdData?.latest_price?.toFixed(2) || 'N/A'}
                                </span>
                                <span>
                                    <strong>Period:</strong> {displayedDateRange || timeRange.toUpperCase()}
                                </span>
                                <span>
                                    <strong>Updated:</strong> {macdData?.last_updated ? new Date(macdData.last_updated).toLocaleDateString() : 'N/A'}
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

                    {/* MACD Parameters */}
                    <div className="mb-4 p-3 bg-light rounded">
                        <h3 className="h5 mb-3">MACD Parameters</h3>
                        <div className="row g-3">
                            <div className="col-12 col-sm-4">
                                <label htmlFor="fast-period" className="form-label small">Fast Period (EMA)</label>
                                <input
                                    id="fast-period"
                                    type="number"
                                    min="1"
                                    max="50"
                                    value={parameters.fastPeriod}
                                    onChange={(e) => handleParameterChange('fastPeriod', e.target.value)}
                                    className="form-control form-control-sm"
                                />
                            </div>
                            <div className="col-12 col-sm-4">
                                <label htmlFor="slow-period" className="form-label small">Slow Period (EMA)</label>
                                <input
                                    id="slow-period"
                                    type="number"
                                    min="1"
                                    max="100"
                                    value={parameters.slowPeriod}
                                    onChange={(e) => handleParameterChange('slowPeriod', e.target.value)}
                                    className="form-control form-control-sm"
                                />
                            </div>
                            <div className="col-12 col-sm-4">
                                <label htmlFor="signal-period" className="form-label small">Signal Period (EMA)</label>
                                <input
                                    id="signal-period"
                                    type="number"
                                    min="1"
                                    max="50"
                                    value={parameters.signalPeriod}
                                    onChange={(e) => handleParameterChange('signalPeriod', e.target.value)}
                                    className="form-control form-control-sm"
                                />
                            </div>
                        </div>
                        <div className="form-text mt-2">
                            <small>Standard MACD uses (12, 26, 9). Fast period must be less than slow period.</small>
                        </div>
                    </div>

                    {/* Current MACD Values */}
                    <div className="row g-3 mb-4">
                        <div className="col-12 col-md-3">
                            <div className="bg-light p-3 rounded text-center">
                                <div className="small text-muted mb-1">DIFF (MACD Line)</div>
                                <div className="fw-bold h5 mb-0 text-primary">
                                    {macdData?.latest_diff?.toFixed(4) || 'N/A'}
                                </div>
                            </div>
                        </div>
                        <div className="col-12 col-md-3">
                            <div className="bg-light p-3 rounded text-center">
                                <div className="small text-muted mb-1">DEA (Signal Line)</div>
                                <div className="fw-bold h5 mb-0 text-info">
                                    {macdData?.latest_dea?.toFixed(4) || 'N/A'}
                                </div>
                            </div>
                        </div>
                        <div className="col-12 col-md-3">
                            <div className="bg-light p-3 rounded text-center">
                                <div className="small text-muted mb-1">MACD (Histogram)</div>
                                <div className={`fw-bold h5 mb-0 ${macdData?.latest_macd >= 0 ? 'text-success' : 'text-danger'}`}>
                                    {macdData?.latest_macd?.toFixed(4) || 'N/A'}
                                </div>
                            </div>
                        </div>
                        <div className="col-12 col-md-3">
                            <div className="bg-light p-3 rounded text-center">
                                <div className="small text-muted mb-1">Data Points</div>
                                <div className="fw-bold h5 mb-0">
                                    {macdData?.valid_macd_points || 0}/{macdData?.total_points || 0}
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Signal Analysis */}
                    <div className="row g-3 mb-4">
                        <div className="col-12 col-md-8">
                            <div className="bg-light p-3 p-md-4 rounded">
                                <h3 className="h5 mb-3">Signal Analysis</h3>
                                <div className="d-flex align-items-center mb-2">
                                    <span className="me-2" style={{ fontSize: '1.5rem' }}>
                                        {getSignalIcon(macdData?.signal_type)}
                                    </span>
                                    <div>
                                        <div 
                                            className="fw-bold"
                                            style={{ color: getSignalColor(macdData?.signal_type) }}
                                        >
                                            {macdData?.signal_type?.replace('_', ' ').toUpperCase() || 'UNKNOWN'}
                                        </div>
                                        <div className="small text-muted">
                                            Strength: {((macdData?.signal_strength || 0) * 100).toFixed(0)}%
                                        </div>
                                    </div>
                                </div>
                                <p className="mb-0 small">
                                    {macdData?.signal_description || 'No signal description available'}
                                </p>
                            </div>
                        </div>
                        <div className="col-12 col-md-4">
                            <div className="bg-light p-3 p-md-4 rounded text-center">
                                <h3 className="h5 mb-3">Signal Strength</h3>
                                <div className="position-relative" style={{width: '120px', height: '120px', margin: '0 auto'}}>
                                    <svg width="120" height="120" className="position-absolute">
                                        <circle
                                            cx="60"
                                            cy="60"
                                            r="50"
                                            fill="none"
                                            stroke="#e9ecef"
                                            strokeWidth="8"
                                        />
                                        <circle
                                            cx="60"
                                            cy="60"
                                            r="50"
                                            fill="none"
                                            stroke={getSignalColor(macdData?.signal_type)}
                                            strokeWidth="8"
                                            strokeDasharray={`${(macdData?.signal_strength || 0) * 314} 314`}
                                            strokeDashoffset="78.5"
                                            transform="rotate(-90 60 60)"
                                        />
                                    </svg>
                                    <div className="position-absolute top-50 start-50 translate-middle">
                                        <div className="fw-bold h4 mb-0">
                                            {((macdData?.signal_strength || 0) * 100).toFixed(0)}%
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* MACD Chart */}
                    <div className="mb-4">
                        <h3 className="h5 mb-3">MACD Chart</h3>
                        <div style={{ height: '400px' }}>
                            {prepareChartData() ? (
                                <Line data={prepareChartData()} options={chartOptions} />
                            ) : (
                                <div className="d-flex align-items-center justify-content-center h-100 bg-light rounded">
                                    <div className="text-center text-muted">
                                        <div className="mb-2">📊</div>
                                        <div>No chart data available</div>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>

                    {/* MACD Explanation */}
                    <div className="bg-light p-3 rounded">
                        <h3 className="h6 mb-2">MACD Calculation</h3>
                        <div className="small text-muted">
                            <div><strong>DIFF (MACD Line):</strong> EMA({parameters.fastPeriod}) - EMA({parameters.slowPeriod})</div>
                            <div><strong>DEA (Signal Line):</strong> EMA({parameters.signalPeriod}) of DIFF values</div>
                            <div><strong>MACD (Histogram):</strong> DIFF - DEA</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default MACDAnalysis;