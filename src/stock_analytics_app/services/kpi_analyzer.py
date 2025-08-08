"""KPI analysis and signal generation system."""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
import numpy as np

from .technical_indicators import TechnicalIndicatorEngine
from ..models.stock_data import StockData

logger = logging.getLogger(__name__)


class Signal(Enum):
    """Signal types for trading recommendations."""
    STRONG_BUY = "strong_buy"
    BUY = "buy"
    HOLD = "hold"
    SELL = "sell"
    STRONG_SELL = "strong_sell"


class TrendDirection(Enum):
    """Trend direction indicators."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class KPIAnalyzer:
    """KPI analysis and signal generation engine."""

    def __init__(self):
        """Initialize the KPI analyzer."""
        self.logger = logging.getLogger(__name__)
        self.indicator_engine = TechnicalIndicatorEngine()
        
        # Signal strength weights for different indicators
        self.indicator_weights = {
            'macd': 0.25,
            'rsi': 0.20,
            'bollinger_bands': 0.15,
            'sma_crossover': 0.20,
            'stochastic': 0.10,
            'williams_r': 0.05,
            'cci': 0.05
        }

    def analyze_macd_signal(self, macd_data: Dict[str, List[float]]) -> Tuple[Signal, float, str]:
        """
        Analyze MACD for trading signals.
        
        Args:
            macd_data: Dictionary with MACD line, signal line, and histogram
            
        Returns:
            Tuple of (signal, strength, interpretation)
        """
        try:
            macd_line = np.array(macd_data['macd_line'])
            signal_line = np.array(macd_data['signal_line'])
            histogram = np.array(macd_data['histogram'])
            
            # Get last few values for trend analysis
            recent_macd = macd_line[-5:]
            recent_signal = signal_line[-5:]
            recent_histogram = histogram[-5:]
            
            # Remove NaN values
            valid_indices = ~(np.isnan(recent_macd) | np.isnan(recent_signal) | np.isnan(recent_histogram))
            if not valid_indices.any():
                return Signal.HOLD, 0.0, "Insufficient MACD data"
            
            recent_macd = recent_macd[valid_indices]
            recent_signal = recent_signal[valid_indices]
            recent_histogram = recent_histogram[valid_indices]
            
            if len(recent_macd) < 2:
                return Signal.HOLD, 0.0, "Insufficient MACD data points"
            
            # Current values
            current_macd = recent_macd[-1]
            current_signal = recent_signal[-1]
            current_histogram = recent_histogram[-1]
            
            # Previous values
            prev_macd = recent_macd[-2]
            prev_signal = recent_signal[-2]
            prev_histogram = recent_histogram[-2]
            
            # Check for bullish crossover (MACD crosses above signal)
            if prev_macd <= prev_signal and current_macd > current_signal:
                if current_histogram > 0:
                    return Signal.BUY, 0.8, "Bullish MACD crossover with positive histogram"
                else:
                    return Signal.BUY, 0.6, "Bullish MACD crossover"
            
            # Check for bearish crossover (MACD crosses below signal)
            elif prev_macd >= prev_signal and current_macd < current_signal:
                if current_histogram < 0:
                    return Signal.SELL, 0.8, "Bearish MACD crossover with negative histogram"
                else:
                    return Signal.SELL, 0.6, "Bearish MACD crossover"
            
            # Check histogram trend
            elif len(recent_histogram) >= 3:
                histogram_trend = np.mean(np.diff(recent_histogram[-3:]))
                
                if current_macd > current_signal:
                    if histogram_trend > 0:
                        return Signal.BUY, 0.4, "MACD above signal with strengthening momentum"
                    else:
                        return Signal.HOLD, 0.2, "MACD above signal but weakening momentum"
                else:
                    if histogram_trend < 0:
                        return Signal.SELL, 0.4, "MACD below signal with weakening momentum"
                    else:
                        return Signal.HOLD, 0.2, "MACD below signal but strengthening momentum"
            
            return Signal.HOLD, 0.1, "MACD showing neutral signals"
            
        except Exception as e:
            self.logger.error(f"Error analyzing MACD signal: {str(e)}")
            return Signal.HOLD, 0.0, f"MACD analysis error: {str(e)}"

    def analyze_rsi_signal(self, rsi_values: List[float]) -> Tuple[Signal, float, str]:
        """
        Analyze RSI for trading signals.
        
        Args:
            rsi_values: List of RSI values
            
        Returns:
            Tuple of (signal, strength, interpretation)
        """
        try:
            rsi_array = np.array(rsi_values)
            valid_rsi = rsi_array[~np.isnan(rsi_array)]
            
            if len(valid_rsi) == 0:
                return Signal.HOLD, 0.0, "No valid RSI data"
            
            current_rsi = valid_rsi[-1]
            
            # RSI overbought/oversold levels
            if current_rsi >= 70:
                if current_rsi >= 80:
                    return Signal.STRONG_SELL, 0.9, f"RSI extremely overbought at {current_rsi:.1f}"
                else:
                    return Signal.SELL, 0.7, f"RSI overbought at {current_rsi:.1f}"
            
            elif current_rsi <= 30:
                if current_rsi <= 20:
                    return Signal.STRONG_BUY, 0.9, f"RSI extremely oversold at {current_rsi:.1f}"
                else:
                    return Signal.BUY, 0.7, f"RSI oversold at {current_rsi:.1f}"
            
            # Check for RSI divergence if we have enough data
            elif len(valid_rsi) >= 5:
                recent_rsi = valid_rsi[-5:]
                rsi_trend = np.polyfit(range(len(recent_rsi)), recent_rsi, 1)[0]
                
                if 50 <= current_rsi <= 60 and rsi_trend > 0:
                    return Signal.BUY, 0.3, f"RSI trending upward at {current_rsi:.1f}"
                elif 40 <= current_rsi <= 50 and rsi_trend < 0:
                    return Signal.SELL, 0.3, f"RSI trending downward at {current_rsi:.1f}"
                else:
                    return Signal.HOLD, 0.1, f"RSI neutral at {current_rsi:.1f}"
            
            else:
                return Signal.HOLD, 0.1, f"RSI neutral at {current_rsi:.1f}"
                
        except Exception as e:
            self.logger.error(f"Error analyzing RSI signal: {str(e)}")
            return Signal.HOLD, 0.0, f"RSI analysis error: {str(e)}"

    def analyze_bollinger_bands_signal(self, bb_data: Dict[str, List[float]], 
                                     current_price: float) -> Tuple[Signal, float, str]:
        """
        Analyze Bollinger Bands for trading signals.
        
        Args:
            bb_data: Dictionary with upper, middle, and lower bands
            current_price: Current stock price
            
        Returns:
            Tuple of (signal, strength, interpretation)
        """
        try:
            upper_band = np.array(bb_data['upper_band'])
            middle_band = np.array(bb_data['middle_band'])
            lower_band = np.array(bb_data['lower_band'])
            
            # Get latest valid values
            valid_indices = ~(np.isnan(upper_band) | np.isnan(middle_band) | np.isnan(lower_band))
            if not valid_indices.any():
                return Signal.HOLD, 0.0, "No valid Bollinger Bands data"
            
            current_upper = upper_band[valid_indices][-1]
            current_middle = middle_band[valid_indices][-1]
            current_lower = lower_band[valid_indices][-1]
            
            # Calculate %B (position within bands)
            band_width = current_upper - current_lower
            if band_width == 0:
                return Signal.HOLD, 0.0, "Bollinger Bands have zero width"
            
            percent_b = (current_price - current_lower) / band_width
            
            # Bollinger Band signals
            if percent_b >= 1.0:  # Price above upper band
                return Signal.SELL, 0.6, f"Price above upper Bollinger Band (%B: {percent_b:.2f})"
            
            elif percent_b <= 0.0:  # Price below lower band
                return Signal.BUY, 0.6, f"Price below lower Bollinger Band (%B: {percent_b:.2f})"
            
            elif percent_b >= 0.8:  # Near upper band
                return Signal.SELL, 0.3, f"Price near upper Bollinger Band (%B: {percent_b:.2f})"
            
            elif percent_b <= 0.2:  # Near lower band
                return Signal.BUY, 0.3, f"Price near lower Bollinger Band (%B: {percent_b:.2f})"
            
            else:  # Price within normal range
                if percent_b > 0.5:
                    return Signal.HOLD, 0.1, f"Price in upper half of Bollinger Bands (%B: {percent_b:.2f})"
                else:
                    return Signal.HOLD, 0.1, f"Price in lower half of Bollinger Bands (%B: {percent_b:.2f})"
                    
        except Exception as e:
            self.logger.error(f"Error analyzing Bollinger Bands signal: {str(e)}")
            return Signal.HOLD, 0.0, f"Bollinger Bands analysis error: {str(e)}"

    def analyze_sma_crossover_signal(self, sma_data: Dict[str, List[float]], 
                                   current_price: float) -> Tuple[Signal, float, str]:
        """
        Analyze SMA crossover signals.
        
        Args:
            sma_data: Dictionary with different SMA periods
            current_price: Current stock price
            
        Returns:
            Tuple of (signal, strength, interpretation)
        """
        try:
            # Look for common crossover pairs
            signals = []
            
            # 20/50 SMA crossover
            if 'sma_20' in sma_data and 'sma_50' in sma_data:
                sma_20 = np.array(sma_data['sma_20'])
                sma_50 = np.array(sma_data['sma_50'])
                
                valid_indices = ~(np.isnan(sma_20) | np.isnan(sma_50))
                if valid_indices.any() and np.sum(valid_indices) >= 2:
                    valid_20 = sma_20[valid_indices]
                    valid_50 = sma_50[valid_indices]
                    
                    if len(valid_20) >= 2:
                        current_20 = valid_20[-1]
                        current_50 = valid_50[-1]
                        prev_20 = valid_20[-2]
                        prev_50 = valid_50[-2]
                        
                        # Golden cross (20 SMA crosses above 50 SMA)
                        if prev_20 <= prev_50 and current_20 > current_50:
                            signals.append((Signal.BUY, 0.7, "Golden cross: 20 SMA crossed above 50 SMA"))
                        
                        # Death cross (20 SMA crosses below 50 SMA)
                        elif prev_20 >= prev_50 and current_20 < current_50:
                            signals.append((Signal.SELL, 0.7, "Death cross: 20 SMA crossed below 50 SMA"))
                        
                        # Price vs SMA analysis
                        elif current_price > current_20 > current_50:
                            signals.append((Signal.BUY, 0.4, "Price above both 20 and 50 SMA"))
                        
                        elif current_price < current_20 < current_50:
                            signals.append((Signal.SELL, 0.4, "Price below both 20 and 50 SMA"))
            
            # 50/200 SMA crossover (if available)
            if 'sma_50' in sma_data and 'sma_200' in sma_data:
                sma_50 = np.array(sma_data['sma_50'])
                sma_200 = np.array(sma_data['sma_200'])
                
                valid_indices = ~(np.isnan(sma_50) | np.isnan(sma_200))
                if valid_indices.any() and np.sum(valid_indices) >= 2:
                    valid_50 = sma_50[valid_indices]
                    valid_200 = sma_200[valid_indices]
                    
                    if len(valid_50) >= 2:
                        current_50 = valid_50[-1]
                        current_200 = valid_200[-1]
                        prev_50 = valid_50[-2]
                        prev_200 = valid_200[-2]
                        
                        # Major golden cross
                        if prev_50 <= prev_200 and current_50 > current_200:
                            signals.append((Signal.STRONG_BUY, 0.8, "Major golden cross: 50 SMA crossed above 200 SMA"))
                        
                        # Major death cross
                        elif prev_50 >= prev_200 and current_50 < current_200:
                            signals.append((Signal.STRONG_SELL, 0.8, "Major death cross: 50 SMA crossed below 200 SMA"))
            
            # Return the strongest signal
            if signals:
                # Sort by strength and return the strongest
                signals.sort(key=lambda x: x[1], reverse=True)
                return signals[0]
            
            return Signal.HOLD, 0.1, "No significant SMA crossover signals"
            
        except Exception as e:
            self.logger.error(f"Error analyzing SMA crossover signal: {str(e)}")
            return Signal.HOLD, 0.0, f"SMA crossover analysis error: {str(e)}"

    def analyze_stochastic_signal(self, stoch_data: Dict[str, List[float]]) -> Tuple[Signal, float, str]:
        """
        Analyze Stochastic Oscillator for trading signals.
        
        Args:
            stoch_data: Dictionary with %K and %D values
            
        Returns:
            Tuple of (signal, strength, interpretation)
        """
        try:
            k_percent = np.array(stoch_data['k_percent'])
            d_percent = np.array(stoch_data['d_percent'])
            
            valid_indices = ~(np.isnan(k_percent) | np.isnan(d_percent))
            if not valid_indices.any():
                return Signal.HOLD, 0.0, "No valid Stochastic data"
            
            valid_k = k_percent[valid_indices]
            valid_d = d_percent[valid_indices]
            
            if len(valid_k) < 2:
                return Signal.HOLD, 0.0, "Insufficient Stochastic data"
            
            current_k = valid_k[-1]
            current_d = valid_d[-1]
            prev_k = valid_k[-2]
            prev_d = valid_d[-2]
            
            # Stochastic crossover signals
            if prev_k < prev_d and current_k > current_d:
                if current_k < 20:  # Oversold crossover
                    return Signal.BUY, 0.6, f"Bullish Stochastic crossover in oversold region (%K: {current_k:.1f})"
                else:
                    return Signal.BUY, 0.3, f"Bullish Stochastic crossover (%K: {current_k:.1f})"
            
            elif prev_k > prev_d and current_k < current_d:
                if current_k > 80:  # Overbought crossover
                    return Signal.SELL, 0.6, f"Bearish Stochastic crossover in overbought region (%K: {current_k:.1f})"
                else:
                    return Signal.SELL, 0.3, f"Bearish Stochastic crossover (%K: {current_k:.1f})"
            
            # Overbought/oversold conditions
            elif current_k >= 80 and current_d >= 80:
                return Signal.SELL, 0.4, f"Stochastic overbought (%K: {current_k:.1f}, %D: {current_d:.1f})"
            
            elif current_k <= 20 and current_d <= 20:
                return Signal.BUY, 0.4, f"Stochastic oversold (%K: {current_k:.1f}, %D: {current_d:.1f})"
            
            else:
                return Signal.HOLD, 0.1, f"Stochastic neutral (%K: {current_k:.1f}, %D: {current_d:.1f})"
                
        except Exception as e:
            self.logger.error(f"Error analyzing Stochastic signal: {str(e)}")
            return Signal.HOLD, 0.0, f"Stochastic analysis error: {str(e)}"

    def calculate_confidence_score(self, signals: List[Tuple[Signal, float, str]]) -> float:
        """
        Calculate overall confidence score based on signal convergence.
        
        Args:
            signals: List of (signal, strength, interpretation) tuples
            
        Returns:
            Confidence score between 0 and 100
        """
        try:
            if not signals:
                return 0.0
            
            # Count signals by type
            signal_counts = {
                Signal.STRONG_BUY: 0,
                Signal.BUY: 0,
                Signal.HOLD: 0,
                Signal.SELL: 0,
                Signal.STRONG_SELL: 0
            }
            
            weighted_scores = {
                Signal.STRONG_BUY: 0.0,
                Signal.BUY: 0.0,
                Signal.HOLD: 0.0,
                Signal.SELL: 0.0,
                Signal.STRONG_SELL: 0.0
            }
            
            total_weight = 0.0
            
            for signal, strength, _ in signals:
                signal_counts[signal] += 1
                weighted_scores[signal] += strength
                total_weight += strength
            
            if total_weight == 0:
                return 0.0
            
            # Calculate signal convergence
            buy_signals = signal_counts[Signal.STRONG_BUY] + signal_counts[Signal.BUY]
            sell_signals = signal_counts[Signal.STRONG_SELL] + signal_counts[Signal.SELL]
            hold_signals = signal_counts[Signal.HOLD]
            total_signals = len(signals)
            
            # Calculate weighted signal strength
            buy_strength = weighted_scores[Signal.STRONG_BUY] + weighted_scores[Signal.BUY]
            sell_strength = weighted_scores[Signal.STRONG_SELL] + weighted_scores[Signal.SELL]
            hold_strength = weighted_scores[Signal.HOLD]
            
            # Convergence bonus: more signals pointing in same direction = higher confidence
            max_directional_signals = max(buy_signals, sell_signals, hold_signals)
            convergence_ratio = max_directional_signals / total_signals
            
            # Base confidence from signal strength
            max_strength = max(buy_strength, sell_strength, hold_strength)
            base_confidence = (max_strength / total_weight) * 100
            
            # Apply convergence bonus
            convergence_bonus = convergence_ratio * 20  # Up to 20% bonus for full convergence
            
            # Penalty for conflicting signals
            conflict_penalty = 0
            if buy_signals > 0 and sell_signals > 0:
                conflict_ratio = min(buy_signals, sell_signals) / total_signals
                conflict_penalty = conflict_ratio * 15  # Up to 15% penalty for conflicts
            
            final_confidence = base_confidence + convergence_bonus - conflict_penalty
            
            # Ensure confidence is between 0 and 100
            return max(0.0, min(100.0, final_confidence))
            
        except Exception as e:
            self.logger.error(f"Error calculating confidence score: {str(e)}")
            return 0.0

    def generate_overall_signal(self, signals: List[Tuple[Signal, float, str]]) -> Signal:
        """
        Generate overall trading signal from individual indicator signals.
        
        Args:
            signals: List of (signal, strength, interpretation) tuples
            
        Returns:
            Overall trading signal
        """
        try:
            if not signals:
                return Signal.HOLD
            
            # Calculate weighted signal scores
            signal_scores = {
                Signal.STRONG_BUY: 2,
                Signal.BUY: 1,
                Signal.HOLD: 0,
                Signal.SELL: -1,
                Signal.STRONG_SELL: -2
            }
            
            total_weighted_score = 0.0
            total_weight = 0.0
            
            for signal, strength, _ in signals:
                score = signal_scores[signal]
                weighted_score = score * strength
                total_weighted_score += weighted_score
                total_weight += strength
            
            if total_weight == 0:
                return Signal.HOLD
            
            average_score = total_weighted_score / total_weight
            
            # Convert average score back to signal
            if average_score >= 1.2:
                return Signal.STRONG_BUY
            elif average_score >= 0.3:
                return Signal.BUY
            elif average_score <= -1.2:
                return Signal.STRONG_SELL
            elif average_score <= -0.3:
                return Signal.SELL
            else:
                return Signal.HOLD
                
        except Exception as e:
            self.logger.error(f"Error generating overall signal: {str(e)}")
            return Signal.HOLD

    def generate_recommendations(self, overall_signal: Signal, confidence: float, 
                               signals: List[Tuple[Signal, float, str]]) -> List[str]:
        """
        Generate trading recommendations based on analysis.
        
        Args:
            overall_signal: Overall trading signal
            confidence: Confidence score
            signals: Individual indicator signals
            
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        try:
            # Signal-based recommendations
            if overall_signal == Signal.STRONG_BUY:
                recommendations.append("Strong buy signal detected - consider entering long position")
                if confidence >= 80:
                    recommendations.append("High confidence signal - consider larger position size")
                elif confidence < 60:
                    recommendations.append("Moderate confidence - consider smaller position or wait for confirmation")
            
            elif overall_signal == Signal.BUY:
                recommendations.append("Buy signal detected - consider entering long position")
                if confidence >= 70:
                    recommendations.append("Good confidence level - favorable entry opportunity")
                else:
                    recommendations.append("Lower confidence - consider waiting for additional confirmation")
            
            elif overall_signal == Signal.STRONG_SELL:
                recommendations.append("Strong sell signal detected - consider exiting long positions or entering short")
                if confidence >= 80:
                    recommendations.append("High confidence signal - consider immediate action")
                elif confidence < 60:
                    recommendations.append("Moderate confidence - consider partial position adjustment")
            
            elif overall_signal == Signal.SELL:
                recommendations.append("Sell signal detected - consider reducing long exposure")
                if confidence >= 70:
                    recommendations.append("Good confidence level - consider position adjustment")
                else:
                    recommendations.append("Lower confidence - monitor closely for confirmation")
            
            else:  # HOLD
                recommendations.append("Hold signal - maintain current position")
                if confidence < 40:
                    recommendations.append("Low confidence in current signals - wait for clearer direction")
            
            # Risk management recommendations
            recommendations.append("Always use proper risk management and position sizing")
            recommendations.append("Consider market conditions and overall trend before acting")
            
            # Specific indicator warnings
            for signal, strength, interpretation in signals:
                if "extremely" in interpretation.lower():
                    recommendations.append(f"Note: {interpretation}")
                elif "crossover" in interpretation.lower() and strength >= 0.6:
                    recommendations.append(f"Important: {interpretation}")
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {str(e)}")
            return ["Error generating recommendations - consult additional analysis"]

    def analyze_kpi(self, stock_data: StockData, 
                   custom_periods: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Perform complete KPI analysis with signal generation.
        
        Args:
            stock_data: Stock data for analysis
            custom_periods: Custom periods for technical indicators
            
        Returns:
            Complete KPI analysis report
        """
        try:
            self.logger.info(f"Starting KPI analysis for {stock_data.symbol}")
            
            # Calculate all technical indicators
            indicators = self.indicator_engine.calculate_all_indicators(stock_data, custom_periods)
            
            # Get current price
            if not stock_data.data:
                raise ValueError("No stock data available")
            
            current_price = stock_data.data[-1].close
            
            # Analyze individual indicators for signals
            signals = []
            
            # MACD analysis
            macd_data = indicators['indicators']['trend']['macd']
            macd_signal, macd_strength, macd_interpretation = self.analyze_macd_signal(macd_data)
            signals.append((macd_signal, macd_strength * self.indicator_weights['macd'], macd_interpretation))
            
            # RSI analysis
            rsi_data = indicators['indicators']['momentum']['rsi']['values']
            rsi_signal, rsi_strength, rsi_interpretation = self.analyze_rsi_signal(rsi_data)
            signals.append((rsi_signal, rsi_strength * self.indicator_weights['rsi'], rsi_interpretation))
            
            # Bollinger Bands analysis
            bb_data = indicators['indicators']['trend']['bollinger_bands']
            bb_signal, bb_strength, bb_interpretation = self.analyze_bollinger_bands_signal(bb_data, current_price)
            signals.append((bb_signal, bb_strength * self.indicator_weights['bollinger_bands'], bb_interpretation))
            
            # SMA crossover analysis
            sma_data = indicators['indicators']['trend']['sma']
            sma_signal, sma_strength, sma_interpretation = self.analyze_sma_crossover_signal(sma_data, current_price)
            signals.append((sma_signal, sma_strength * self.indicator_weights['sma_crossover'], sma_interpretation))
            
            # Stochastic analysis
            stoch_data = indicators['indicators']['momentum']['stochastic']
            stoch_signal, stoch_strength, stoch_interpretation = self.analyze_stochastic_signal(stoch_data)
            signals.append((stoch_signal, stoch_strength * self.indicator_weights['stochastic'], stoch_interpretation))
            
            # Generate overall analysis
            overall_signal = self.generate_overall_signal(signals)
            confidence_score = self.calculate_confidence_score(signals)
            recommendations = self.generate_recommendations(overall_signal, confidence_score, signals)
            
            # Build KPI report
            kpi_report = {
                'symbol': stock_data.symbol,
                'timestamp': datetime.utcnow(),
                'current_price': current_price,
                'indicators': {
                    'trend': {
                        'sma_20': self._get_latest_indicator_value(indicators, 'trend', 'sma', 'sma_20'),
                        'sma_50': self._get_latest_indicator_value(indicators, 'trend', 'sma', 'sma_50'),
                        'ema_12': self._get_latest_indicator_value(indicators, 'trend', 'ema', 'ema_12'),
                        'ema_26': self._get_latest_indicator_value(indicators, 'trend', 'ema', 'ema_26'),
                        'macd': {
                            'macd_line': self._get_latest_value(macd_data['macd_line']),
                            'signal_line': self._get_latest_value(macd_data['signal_line']),
                            'histogram': self._get_latest_value(macd_data['histogram']),
                            'signal': macd_signal.value,
                            'interpretation': macd_interpretation
                        },
                        'bollinger_bands': {
                            'upper': self._get_latest_value(bb_data['upper_band']),
                            'middle': self._get_latest_value(bb_data['middle_band']),
                            'lower': self._get_latest_value(bb_data['lower_band']),
                            'percent_b': (current_price - self._get_latest_value(bb_data['lower_band'])) / 
                                       (self._get_latest_value(bb_data['upper_band']) - self._get_latest_value(bb_data['lower_band'])) 
                                       if self._get_latest_value(bb_data['upper_band']) != self._get_latest_value(bb_data['lower_band']) else 0,
                            'signal': bb_signal.value,
                            'interpretation': bb_interpretation
                        }
                    },
                    'momentum': {
                        'rsi': {
                            'value': self._get_latest_value(rsi_data),
                            'signal': rsi_signal.value,
                            'interpretation': rsi_interpretation
                        },
                        'stochastic': {
                            'k_percent': self._get_latest_value(stoch_data['k_percent']),
                            'd_percent': self._get_latest_value(stoch_data['d_percent']),
                            'signal': stoch_signal.value,
                            'interpretation': stoch_interpretation
                        }
                    }
                },
                'overall_signal': overall_signal.value,
                'confidence_score': round(confidence_score, 1),
                'recommendations': recommendations,
                'signal_details': [
                    {
                        'indicator': 'MACD',
                        'signal': macd_signal.value,
                        'strength': round(macd_strength, 2),
                        'interpretation': macd_interpretation
                    },
                    {
                        'indicator': 'RSI',
                        'signal': rsi_signal.value,
                        'strength': round(rsi_strength, 2),
                        'interpretation': rsi_interpretation
                    },
                    {
                        'indicator': 'Bollinger Bands',
                        'signal': bb_signal.value,
                        'strength': round(bb_strength, 2),
                        'interpretation': bb_interpretation
                    },
                    {
                        'indicator': 'SMA Crossover',
                        'signal': sma_signal.value,
                        'strength': round(sma_strength, 2),
                        'interpretation': sma_interpretation
                    },
                    {
                        'indicator': 'Stochastic',
                        'signal': stoch_signal.value,
                        'strength': round(stoch_strength, 2),
                        'interpretation': stoch_interpretation
                    }
                ]
            }
            
            self.logger.info(f"KPI analysis completed for {stock_data.symbol}: {overall_signal.value} with {confidence_score:.1f}% confidence")
            return kpi_report
            
        except Exception as e:
            self.logger.error(f"Error in KPI analysis for {stock_data.symbol}: {str(e)}")
            raise

    def _get_latest_indicator_value(self, indicators: Dict[str, Any], 
                                  category: str, subcategory: str, indicator: str) -> Optional[float]:
        """Get latest value from nested indicator structure."""
        try:
            values = indicators['indicators'][category][subcategory][indicator]
            return self._get_latest_value(values)
        except (KeyError, IndexError, TypeError):
            return None

    def _get_latest_value(self, values: List[float]) -> Optional[float]:
        """Get latest non-NaN value from a list."""
        try:
            if not values:
                return None
            
            # Find the last non-NaN value
            for value in reversed(values):
                if not np.isnan(value):
                    return round(float(value), 4)
            
            return None
        except (TypeError, ValueError):
            return None