#!/usr/bin/env python3
"""
Advanced Risk Management Module for Trading Strategies

This module implements institutional-grade risk management techniques:
- Kelly Criterion for optimal position sizing
- Value at Risk (VaR) and Conditional Value at Risk (CVaR) calculations
- Dynamic risk controls and position sizing
- Drawdown-based risk scaling
- Correlation-based risk adjustments
- Real-time risk monitoring and alerting

Based on modern portfolio theory and institutional risk management practices.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional, Union, Any, Callable
import warnings
from scipy import stats, optimize
from dataclasses import dataclass
import logging
from datetime import datetime, timedelta
import json

try:
    from scipy.stats import norm, t as t_dist
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    warnings.warn("SciPy not available. Some risk metrics will be disabled.")

try:
    import numba
    from numba import jit
    NUMBA_AVAILABLE = True
except ImportError:
    NUMBA_AVAILABLE = False


@dataclass
class RiskMetrics:
    """Container for risk calculation results"""
    timestamp: datetime

    # Position sizing
    kelly_fraction: float
    optimal_position_size: float
    max_position_size: float

    # Risk measures
    var_95: float  # 5% Value at Risk
    var_99: float  # 1% Value at Risk
    cvar_95: float  # 5% Conditional Value at Risk
    cvar_99: float  # 1% Conditional Value at Risk
    expected_shortfall: float

    # Drawdown measures
    current_drawdown: float
    max_drawdown: float
    drawdown_duration: int  # Days in drawdown

    # Volatility measures
    realized_volatility: float
    risk_adjusted_position: float
    risk_budget_used: float  # Percentage of risk budget used

    # Additional metrics
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float

    # Optional volatility measures (must be at end with defaults)
    garch_volatility: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'kelly_fraction': float(self.kelly_fraction),
            'optimal_position_size': float(self.optimal_position_size),
            'max_position_size': float(self.max_position_size),
            'var_95': float(self.var_95),
            'var_99': float(self.var_99),
            'cvar_95': float(self.cvar_95),
            'cvar_99': float(self.cvar_99),
            'expected_shortfall': float(self.expected_shortfall),
            'current_drawdown': float(self.current_drawdown),
            'max_drawdown': float(self.max_drawdown),
            'drawdown_duration': int(self.drawdown_duration),
            'realized_volatility': float(self.realized_volatility),
            'garch_volatility': float(self.garch_volatility) if self.garch_volatility else None,
            'risk_adjusted_position': float(self.risk_adjusted_position),
            'risk_budget_used': float(self.risk_budget_used),
            'sharpe_ratio': float(self.sharpe_ratio),
            'sortino_ratio': float(self.sortino_ratio),
            'calmar_ratio': float(self.calmar_ratio)
        }


@dataclass
class RiskLimits:
    """Risk limits configuration"""
    max_position_size: float = 1.0  # Maximum position as fraction of capital
    max_kelly_fraction: float = 0.25  # Maximum Kelly fraction (quarter-Kelly)
    max_drawdown: float = 0.15  # Maximum allowed drawdown (15%)
    max_var_95: float = 0.05  # Maximum daily VaR at 95% confidence
    max_correlation: float = 0.7  # Maximum correlation with market
    min_sharpe_ratio: float = 0.5  # Minimum acceptable Sharpe ratio
    risk_budget: float = 0.10  # Total risk budget (10% of capital)

    # Dynamic scaling parameters
    drawdown_scale_threshold: float = 0.05  # Scale down after 5% drawdown
    volatility_scale_factor: float = 2.0  # Scale down if vol increases 2x

    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary"""
        return {
            'max_position_size': self.max_position_size,
            'max_kelly_fraction': self.max_kelly_fraction,
            'max_drawdown': self.max_drawdown,
            'max_var_95': self.max_var_95,
            'max_correlation': self.max_correlation,
            'min_sharpe_ratio': self.min_sharpe_ratio,
            'risk_budget': self.risk_budget,
            'drawdown_scale_threshold': self.drawdown_scale_threshold,
            'volatility_scale_factor': self.volatility_scale_factor
        }


# Numba-accelerated functions for performance
if NUMBA_AVAILABLE:
    @jit(nopython=True, cache=True)
    def calculate_drawdowns_numba(cumulative_returns: np.ndarray) -> Tuple[np.ndarray, float, int]:
        """Fast drawdown calculation using Numba"""
        n = len(cumulative_returns)
        drawdowns = np.empty(n)
        running_max = cumulative_returns[0]
        max_drawdown = 0.0
        max_dd_duration = 0
        current_dd_duration = 0

        for i in range(n):
            if cumulative_returns[i] > running_max:
                running_max = cumulative_returns[i]
                current_dd_duration = 0
            else:
                current_dd_duration += 1

            drawdown = (running_max - cumulative_returns[i]) / running_max
            drawdowns[i] = drawdown

            if drawdown > max_drawdown:
                max_drawdown = drawdown
            if current_dd_duration > max_dd_duration:
                max_dd_duration = current_dd_duration

        return drawdowns, max_drawdown, max_dd_duration

    @jit(nopython=True, cache=True)
    def calculate_var_cvar_numba(returns: np.ndarray, confidence_levels: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Fast VaR and CVaR calculation using Numba"""
        sorted_returns = np.sort(returns)
        n = len(returns)

        vars = np.empty(len(confidence_levels))
        cvars = np.empty(len(confidence_levels))

        for i, conf in enumerate(confidence_levels):
            alpha = 1 - conf
            var_idx = int(np.ceil(alpha * n)) - 1
            var_idx = max(0, min(var_idx, n-1))

            vars[i] = -sorted_returns[var_idx]  # VaR is positive (loss)

            # CVaR is mean of returns worse than VaR
            if var_idx > 0:
                cvars[i] = -np.mean(sorted_returns[:var_idx+1])
            else:
                cvars[i] = vars[i]

        return vars, cvars
else:
    # Fallback implementations without Numba
    def calculate_drawdowns_numba(cumulative_returns: np.ndarray) -> Tuple[np.ndarray, float, int]:
        """Fallback drawdown calculation without Numba"""
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdowns = (running_max - cumulative_returns) / running_max
        max_drawdown = np.max(drawdowns)

        # Calculate drawdown duration
        in_drawdown = drawdowns > 0
        dd_durations = []
        current_duration = 0

        for is_dd in in_drawdown:
            if is_dd:
                current_duration += 1
            else:
                if current_duration > 0:
                    dd_durations.append(current_duration)
                current_duration = 0

        if current_duration > 0:
            dd_durations.append(current_duration)

        max_dd_duration = max(dd_durations) if dd_durations else 0

        return drawdowns, max_drawdown, max_dd_duration

    def calculate_var_cvar_numba(returns: np.ndarray, confidence_levels: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Fallback VaR and CVaR calculation without Numba"""
        vars = []
        cvars = []

        for conf in confidence_levels:
            alpha = 1 - conf
            var = -np.percentile(returns, alpha * 100)
            vars.append(var)

            # CVaR
            var_threshold = np.percentile(returns, alpha * 100)
            tail_returns = returns[returns <= var_threshold]
            cvar = -np.mean(tail_returns) if len(tail_returns) > 0 else var
            cvars.append(cvar)

        return np.array(vars), np.array(cvars)


class AdvancedRiskManager:
    """
    Comprehensive risk management system for trading strategies

    Implements modern portfolio theory, Kelly Criterion, tail risk measures,
    and dynamic risk controls for institutional-grade risk management.
    """

    def __init__(self, initial_capital: float = 100000, risk_limits: RiskLimits = None):
        """
        Initialize the risk manager

        Args:
            initial_capital: Starting capital amount
            risk_limits: Risk limits configuration
        """
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.risk_limits = risk_limits or RiskLimits()

        # Historical data storage
        self.returns_history: List[float] = []
        self.position_history: List[float] = []
        self.capital_history: List[float] = []
        self.risk_metrics_history: List[RiskMetrics] = []

        # Risk state tracking
        self.current_position_size = 0.0
        self.last_volatility_estimate = 0.15  # Default 15% annual vol
        self.risk_scaling_factor = 1.0

        # Logger
        self.logger = logging.getLogger(__name__)

    def calculate_kelly_criterion(self, returns: np.ndarray,
                                 risk_free_rate: float = 0.02) -> Tuple[float, Dict[str, float]]:
        """
        Calculate optimal position size using Kelly Criterion

        Args:
            returns: Historical returns array
            risk_free_rate: Risk-free rate (annual)

        Returns:
            Tuple of (kelly_fraction, additional_stats)
        """
        if len(returns) < 10:
            self.logger.warning("Insufficient data for Kelly calculation")
            return 0.0, {'warning': 'insufficient_data'}

        # Convert to excess returns
        daily_rf_rate = (1 + risk_free_rate) ** (1/252) - 1
        excess_returns = returns - daily_rf_rate

        # Basic Kelly formula: f = μ/σ² where μ is expected excess return, σ² is variance
        mean_excess = np.mean(excess_returns)
        variance = np.var(excess_returns, ddof=1)

        if variance <= 0:
            return 0.0, {'warning': 'zero_variance'}

        # Basic Kelly fraction
        kelly_fraction = mean_excess / variance

        # Calculate additional statistics for assessment
        win_rate = np.mean(returns > 0)
        avg_win = np.mean(returns[returns > 0]) if np.any(returns > 0) else 0
        avg_loss = np.mean(returns[returns < 0]) if np.any(returns < 0) else 0

        # Alternative Kelly using win/loss approach
        if avg_loss != 0:
            kelly_alt = win_rate - (1 - win_rate) / abs(avg_loss / avg_win) if avg_win != 0 else 0
        else:
            kelly_alt = kelly_fraction

        # Conservative adjustment (quarter-Kelly or half-Kelly)
        conservative_kelly = kelly_fraction * 0.25  # Quarter Kelly for safety

        # Apply maximum Kelly limit
        final_kelly = min(conservative_kelly, self.risk_limits.max_kelly_fraction)
        final_kelly = max(final_kelly, 0)  # No negative positions

        stats = {
            'raw_kelly': float(kelly_fraction),
            'conservative_kelly': float(conservative_kelly),
            'final_kelly': float(final_kelly),
            'win_rate': float(win_rate),
            'avg_win': float(avg_win),
            'avg_loss': float(avg_loss),
            'kelly_alternative': float(kelly_alt),
            'mean_return': float(np.mean(returns)),
            'volatility': float(np.std(returns, ddof=1)),
            'sharpe_ratio': float(mean_excess / np.std(excess_returns, ddof=1)) if np.std(excess_returns, ddof=1) > 0 else 0
        }

        return final_kelly, stats

    def calculate_var_cvar(self, returns: np.ndarray,
                          confidence_levels: List[float] = [0.95, 0.99]) -> Dict[str, float]:
        """
        Calculate Value at Risk and Conditional Value at Risk

        Args:
            returns: Historical returns
            confidence_levels: Confidence levels for VaR calculation

        Returns:
            Dictionary with VaR and CVaR values
        """
        if len(returns) < 30:
            self.logger.warning("Insufficient data for reliable VaR calculation")
            return {f'var_{int(cl*100)}': 0.0 for cl in confidence_levels} | \
                   {f'cvar_{int(cl*100)}': 0.0 for cl in confidence_levels}

        confidence_array = np.array(confidence_levels)
        vars, cvars = calculate_var_cvar_numba(returns, confidence_array)

        result = {}
        for i, cl in enumerate(confidence_levels):
            result[f'var_{int(cl*100)}'] = float(vars[i])
            result[f'cvar_{int(cl*100)}'] = float(cvars[i])

        # Expected Shortfall (same as CVaR at 95%)
        result['expected_shortfall'] = result['cvar_95']

        return result

    def calculate_dynamic_volatility(self, returns: np.ndarray,
                                   method: str = 'ewm') -> float:
        """
        Calculate dynamic volatility estimate

        Args:
            returns: Historical returns
            method: Volatility estimation method ('ewm', 'rolling', 'garch')

        Returns:
            Volatility estimate (annualized)
        """
        if len(returns) < 10:
            return self.last_volatility_estimate

        if method == 'ewm':
            # Exponentially weighted moving average
            returns_series = pd.Series(returns)
            ewm_vol = returns_series.ewm(span=60).std().iloc[-1]  # 60-day span
            annualized_vol = ewm_vol * np.sqrt(252)

        elif method == 'rolling':
            # Simple rolling window
            window = min(60, len(returns))
            rolling_vol = np.std(returns[-window:], ddof=1)
            annualized_vol = rolling_vol * np.sqrt(252)

        elif method == 'garch':
            # Simple GARCH(1,1) approximation
            if len(returns) >= 100:
                annualized_vol = self._simple_garch_volatility(returns)
            else:
                annualized_vol = np.std(returns, ddof=1) * np.sqrt(252)
        else:
            annualized_vol = np.std(returns, ddof=1) * np.sqrt(252)

        # Update last estimate
        self.last_volatility_estimate = annualized_vol
        return annualized_vol

    def _simple_garch_volatility(self, returns: np.ndarray) -> float:
        """Simple GARCH(1,1) volatility estimation"""
        try:
            # GARCH(1,1): σ²(t+1) = ω + α*ε²(t) + β*σ²(t)
            # Simplified estimation using long-run variance

            long_run_var = np.var(returns, ddof=1)
            recent_var = np.var(returns[-30:], ddof=1)  # Last 30 days

            # Simple adaptive weighting
            alpha = 0.1  # Weight on recent shock
            beta = 0.85   # Weight on previous volatility
            omega = long_run_var * (1 - alpha - beta)

            # Current volatility estimate
            current_vol_sq = omega + alpha * (returns[-1] ** 2) + beta * recent_var
            annualized_vol = np.sqrt(current_vol_sq * 252)

            return annualized_vol

        except Exception as e:
            self.logger.warning(f"GARCH calculation failed: {e}")
            return np.std(returns, ddof=1) * np.sqrt(252)

    def calculate_comprehensive_risk_metrics(self, returns: np.ndarray,
                                           current_position: float = 0.0) -> RiskMetrics:
        """
        Calculate comprehensive risk metrics for current strategy state

        Args:
            returns: Historical returns
            current_position: Current position size

        Returns:
            RiskMetrics object with all calculated metrics
        """
        if len(returns) == 0:
            # Return default metrics if no data
            return RiskMetrics(
                timestamp=datetime.now(),
                kelly_fraction=0.0, optimal_position_size=0.0, max_position_size=self.risk_limits.max_position_size,
                var_95=0.0, var_99=0.0, cvar_95=0.0, cvar_99=0.0, expected_shortfall=0.0,
                current_drawdown=0.0, max_drawdown=0.0, drawdown_duration=0,
                realized_volatility=0.0, risk_adjusted_position=0.0, risk_budget_used=0.0,
                sharpe_ratio=0.0, sortino_ratio=0.0, calmar_ratio=0.0
            )

        # Kelly Criterion calculation
        kelly_fraction, kelly_stats = self.calculate_kelly_criterion(returns)

        # VaR and CVaR
        var_cvar = self.calculate_var_cvar(returns)

        # Drawdown analysis
        if len(returns) > 1:
            cumulative_returns = np.cumprod(1 + returns)
            drawdowns, max_drawdown, dd_duration = calculate_drawdowns_numba(cumulative_returns)
            current_drawdown = drawdowns[-1]
        else:
            current_drawdown = max_drawdown = 0.0
            dd_duration = 0

        # Volatility
        realized_vol = self.calculate_dynamic_volatility(returns)

        # Risk-adjusted position sizing
        volatility_adjustment = min(1.0, 0.15 / realized_vol)  # Scale down if vol > 15%
        drawdown_adjustment = max(0.5, 1.0 - current_drawdown / self.risk_limits.drawdown_scale_threshold)

        risk_adjusted_position = kelly_fraction * volatility_adjustment * drawdown_adjustment
        risk_adjusted_position = min(risk_adjusted_position, self.risk_limits.max_position_size)

        # Risk budget utilization
        current_var = var_cvar.get('var_95', 0.0)
        risk_budget_used = current_var / self.risk_limits.max_var_95 if self.risk_limits.max_var_95 > 0 else 0.0

        # Risk-adjusted ratios
        mean_return = np.mean(returns)
        std_return = np.std(returns, ddof=1)

        sharpe_ratio = mean_return / std_return * np.sqrt(252) if std_return > 0 else 0.0

        # Sortino ratio (downside deviation)
        negative_returns = returns[returns < 0]
        downside_std = np.std(negative_returns, ddof=1) if len(negative_returns) > 0 else std_return
        sortino_ratio = mean_return / downside_std * np.sqrt(252) if downside_std > 0 else 0.0

        # Calmar ratio
        calmar_ratio = (mean_return * 252) / max_drawdown if max_drawdown > 0 else 0.0

        return RiskMetrics(
            timestamp=datetime.now(),
            kelly_fraction=kelly_fraction,
            optimal_position_size=risk_adjusted_position,
            max_position_size=self.risk_limits.max_position_size,
            var_95=var_cvar.get('var_95', 0.0),
            var_99=var_cvar.get('var_99', 0.0),
            cvar_95=var_cvar.get('cvar_95', 0.0),
            cvar_99=var_cvar.get('cvar_99', 0.0),
            expected_shortfall=var_cvar.get('expected_shortfall', 0.0),
            current_drawdown=current_drawdown,
            max_drawdown=max_drawdown,
            drawdown_duration=dd_duration,
            realized_volatility=realized_vol,
            garch_volatility=None,  # Could implement full GARCH if needed
            risk_adjusted_position=risk_adjusted_position,
            risk_budget_used=risk_budget_used,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio
        )

    def check_risk_limits(self, risk_metrics: RiskMetrics) -> List[str]:
        """
        Check if current risk metrics violate risk limits

        Args:
            risk_metrics: Current risk metrics

        Returns:
            List of risk limit violations (empty if all limits satisfied)
        """
        violations = []

        if risk_metrics.current_drawdown > self.risk_limits.max_drawdown:
            violations.append(f"Drawdown ({risk_metrics.current_drawdown:.2%}) exceeds limit ({self.risk_limits.max_drawdown:.2%})")

        if risk_metrics.var_95 > self.risk_limits.max_var_95:
            violations.append(f"VaR 95% ({risk_metrics.var_95:.2%}) exceeds limit ({self.risk_limits.max_var_95:.2%})")

        if risk_metrics.optimal_position_size > self.risk_limits.max_position_size:
            violations.append(f"Position size ({risk_metrics.optimal_position_size:.2%}) exceeds limit ({self.risk_limits.max_position_size:.2%})")

        if risk_metrics.sharpe_ratio < self.risk_limits.min_sharpe_ratio:
            violations.append(f"Sharpe ratio ({risk_metrics.sharpe_ratio:.2f}) below minimum ({self.risk_limits.min_sharpe_ratio:.2f})")

        if risk_metrics.risk_budget_used > 1.0:
            violations.append(f"Risk budget utilization ({risk_metrics.risk_budget_used:.1%}) exceeds 100%")

        return violations

    def get_position_size_recommendation(self, signal_strength: float = 1.0,
                                       returns: np.ndarray = None) -> Dict[str, Any]:
        """
        Get position size recommendation based on current risk assessment

        Args:
            signal_strength: Signal confidence (0-1 scale)
            returns: Recent returns for risk calculation

        Returns:
            Dictionary with position sizing recommendation and rationale
        """
        if returns is not None and len(returns) > 0:
            risk_metrics = self.calculate_comprehensive_risk_metrics(returns)
            violations = self.check_risk_limits(risk_metrics)
        else:
            risk_metrics = None
            violations = []

        # Base position size
        if risk_metrics:
            base_position = risk_metrics.optimal_position_size
            kelly_fraction = risk_metrics.kelly_fraction
        else:
            base_position = 0.01  # 1% default if no data
            kelly_fraction = 0.01

        # Adjust for signal strength
        signal_adjusted_position = base_position * signal_strength

        # Apply risk limit constraints
        if violations:
            # Reduce position size if violations exist
            violation_penalty = 0.5 ** len(violations)  # Exponential penalty
            final_position = signal_adjusted_position * violation_penalty
        else:
            final_position = signal_adjusted_position

        # Ensure within absolute limits
        final_position = min(final_position, self.risk_limits.max_position_size)
        final_position = max(final_position, 0)  # No short positions

        recommendation = {
            'recommended_position_size': final_position,
            'base_kelly_position': kelly_fraction,
            'risk_adjusted_position': base_position,
            'signal_adjusted_position': signal_adjusted_position,
            'signal_strength': signal_strength,
            'risk_violations': violations,
            'risk_metrics': risk_metrics.to_dict() if risk_metrics else None,
            'position_rationale': self._generate_position_rationale(
                final_position, base_position, signal_strength, violations
            )
        }

        return recommendation

    def _generate_position_rationale(self, final_position: float, base_position: float,
                                   signal_strength: float, violations: List[str]) -> str:
        """Generate human-readable rationale for position sizing decision"""
        rationale_parts = []

        if final_position == 0:
            return "No position recommended due to insufficient data or severe risk violations."

        rationale_parts.append(f"Base Kelly position: {base_position:.2%}")

        if signal_strength < 1.0:
            rationale_parts.append(f"Adjusted for signal strength ({signal_strength:.1%})")

        if violations:
            rationale_parts.append(f"Reduced due to {len(violations)} risk limit violation(s)")

        if final_position < base_position * 0.8:
            rationale_parts.append("Conservative sizing due to elevated risk")
        elif final_position > base_position * 1.2:
            rationale_parts.append("Increased sizing due to favorable risk profile")

        final_recommendation = f"Final recommendation: {final_position:.2%} of capital"

        return f"{final_recommendation}. " + ". ".join(rationale_parts)

    def update_performance(self, new_return: float, new_position: float):
        """Update performance tracking with new return data"""
        self.returns_history.append(new_return)
        self.position_history.append(new_position)

        # Update capital
        self.current_capital *= (1 + new_return * new_position)
        self.capital_history.append(self.current_capital)

        # Limit history length for performance
        max_history = 2000  # ~8 years of daily data
        if len(self.returns_history) > max_history:
            self.returns_history = self.returns_history[-max_history:]
            self.position_history = self.position_history[-max_history:]
            self.capital_history = self.capital_history[-max_history:]

    def export_risk_report(self) -> Dict[str, Any]:
        """Export comprehensive risk report"""
        if not self.returns_history:
            return {'error': 'No performance data available'}

        returns = np.array(self.returns_history)
        current_metrics = self.calculate_comprehensive_risk_metrics(returns)
        violations = self.check_risk_limits(current_metrics)

        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_return': (self.current_capital / self.initial_capital - 1) * 100,
                'sharpe_ratio': current_metrics.sharpe_ratio,
                'max_drawdown': current_metrics.max_drawdown * 100,
                'current_position': self.current_position_size,
                'risk_violations': len(violations)
            },
            'risk_metrics': current_metrics.to_dict(),
            'risk_limits': self.risk_limits.to_dict(),
            'violations': violations,
            'performance_history': {
                'returns': self.returns_history[-250:] if len(self.returns_history) > 250 else self.returns_history,  # Last year
                'positions': self.position_history[-250:] if len(self.position_history) > 250 else self.position_history,
                'capital': self.capital_history[-250:] if len(self.capital_history) > 250 else self.capital_history
            }
        }

        return report