"""
Opening Range Core Module

Contains core strategy logic and data processing.
"""

from .data_processor import OpeningRangeDataProcessor, PreprocessedDayData
from .trailing_stop_manager import TrailingStopManager, TrailingStopConfig
from .strategy_logic import calculate_range, check_entry_signal, calculate_pnl

__all__ = [
    'OpeningRangeDataProcessor',
    'PreprocessedDayData',
    'TrailingStopManager',
    'TrailingStopConfig',
    'calculate_range',
    'check_entry_signal',
    'calculate_pnl',
]
