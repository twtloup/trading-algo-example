#!/usr/bin/env python3
"""
Helper utilities for Opening Range strategy
"""

from datetime import datetime, time as dt_time
from typing import Dict, List
import numpy as np


def format_time(dt: datetime) -> str:
    """Format datetime to HH:MM:SS string"""
    return dt.strftime("%H:%M:%S")


def calculate_pnl(entry: float, exit: float, direction: str) -> float:
    """
    Calculate P&L with transaction costs

    Args:
        entry: Entry price
        exit: Exit price
        direction: 'LONG' or 'SHORT'

    Returns:
        Net P&L in points
    """
    if direction == 'LONG':
        gross_pnl = exit - entry
    else:
        gross_pnl = entry - exit

    # Transaction costs: 0.5 slippage + 0.5 commission (round trip)
    return gross_pnl - 1.5


def validate_parameters(params: Dict) -> bool:
    """
    Quick parameter validation

    Args:
        params: Parameter dictionary

    Returns:
        True if valid
    """
    required = ['range_candles', 'entry_offset', 'stop_loss', 'risk_reward_ratio']
    return all(key in params for key in required)


def calculate_sharpe_ratio(returns: List[float], risk_free_rate: float = 0.0) -> float:
    """
    Calculate Sharpe ratio from returns

    Args:
        returns: List of trade returns
        risk_free_rate: Risk-free rate (default 0)

    Returns:
        Sharpe ratio (annualized assuming 252 trading days)
    """
    if not returns or len(returns) < 2:
        return 0.0

    returns_array = np.array(returns)
    mean_return = np.mean(returns_array)
    std_return = np.std(returns_array, ddof=1)

    if std_return == 0:
        return 0.0

    # Daily Sharpe
    sharpe = (mean_return - risk_free_rate) / std_return

    # Annualize (assuming ~252 trading days, but Opening Range is intraday)
    # Use sqrt(252) for daily strategy
    sharpe_annual = sharpe * np.sqrt(252)

    return sharpe_annual


def calculate_max_drawdown(equity_curve: List[float]) -> float:
    """
    Calculate maximum drawdown from equity curve

    Args:
        equity_curve: List of cumulative equity values

    Returns:
        Maximum drawdown as percentage
    """
    if not equity_curve:
        return 0.0

    equity_array = np.array(equity_curve)
    running_max = np.maximum.accumulate(equity_array)
    drawdown = (equity_array - running_max) / running_max
    max_dd = np.min(drawdown) * 100  # As percentage

    return abs(max_dd)
