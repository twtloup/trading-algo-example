"""
Enhanced Kraut Gap Trading System

A professional quantitative trading system featuring:
- High-performance vectorized backtesting (5-10x speedup)
- Bayesian optimization for parameter search
- Statistical validation with overfitting protection
- Kelly Criterion position sizing
- Institutional-grade risk management
"""

__version__ = "2.0.0"
__author__ = "Enhanced Trading System"

from .optimization.enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig
from .risk.advanced_risk_manager import AdvancedRiskManager, RiskLimits, RiskMetrics
from .risk.statistical_validator import AdvancedStatisticalValidator

__all__ = [
    "EnhancedKrautGapOptimizer",
    "OptimizationConfig",
    "AdvancedRiskManager",
    "RiskLimits",
    "RiskMetrics",
    "AdvancedStatisticalValidator"
]