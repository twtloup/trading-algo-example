"""
Opening Range Breakout Strategy Package

This package implements an intraday Opening Range Breakout strategy for DAX trading.

Key Features:
- Multiple range formation periods (2-5 candles)
- Comprehensive trailing stop mechanisms (fixed distance, percentage, none)
- Gap filter validation
- Multi-phase optimization approach
- Statistical validation and walk-forward analysis
- Realistic BID/ASK price simulation

Strategy Logic:
1. Range Formation: First N 5-minute candles (08:00 UK time) form the trading range
2. Entry Signal: First break of the range after formation completes
3. Exit Logic: Fixed targets, trailing stops, or end-of-day exit
4. Gap Filter: Optional filter to align trades with gap direction

Author: Trading Optimization Framework
Version: 1.0.0
"""

__version__ = "1.0.0"
__author__ = "Trading Optimization Framework"

# Package-level imports for convenience
from .core.data_processor import OpeningRangeDataProcessor
from .core.trailing_stop_manager import TrailingStopManager
from .optimization.opening_range_optimizer import OpeningRangeOptimizer
from .optimization.constraints import validate_opening_range_constraints

__all__ = [
    'OpeningRangeDataProcessor',
    'TrailingStopManager',
    'OpeningRangeOptimizer',
    'validate_opening_range_constraints',
]
