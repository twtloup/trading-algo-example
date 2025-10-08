#!/usr/bin/env python3
"""
Opening Range Breakout Strategy Core Logic

Implements the core calculations for:
1. Range formation (first N candles)
2. Entry signal detection (break of range + offset)
3. Exit price calculation (target/stop/trailing/EOD)
"""

import numpy as np
from typing import Tuple, Optional, Dict


def calculate_range(
    mid_highs: np.ndarray,
    mid_lows: np.ndarray,
    range_candles: int
) -> Tuple[float, float, float]:
    """
    Calculate opening range from first N candles using MID prices

    Using mid prices for range formation avoids bias from the spread.
    Entry/exit monitoring still uses BID/ASK for realistic simulation.

    Args:
        mid_highs: MID high prices for range formation
        mid_lows: MID low prices for range formation
        range_candles: Number of candles to form range

    Returns:
        (range_high, range_low, range_size)
    """
    range_high = np.max(mid_highs[:range_candles])
    range_low = np.min(mid_lows[:range_candles])
    range_size = range_high - range_low

    return range_high, range_low, range_size


def check_entry_signal(
    ask_prices: np.ndarray,
    bid_prices: np.ndarray,
    range_high: float,
    range_low: float,
    entry_offset: float,
    range_candles: int
) -> Tuple[Optional[int], Optional[str], Optional[float]]:
    """
    Check for first breakout entry signal after range formation

    Entry price is filled at the trigger level (range boundary + offset),
    not at the candle extreme, because we use 5-minute candle data not tick data.
    This assumes if the candle crosses the trigger, the fill occurs at the trigger.

    Args:
        ask_prices: ASK high prices (for LONG entry check)
        bid_prices: BID low prices (for SHORT entry check)
        range_high: Range high boundary
        range_low: Range low boundary
        entry_offset: Points beyond range to trigger entry
        range_candles: Number of candles used for range (skip these)

    Returns:
        (entry_candle_idx, direction, entry_price) or (None, None, None)
    """
    long_trigger = range_high + entry_offset
    short_trigger = range_low - entry_offset

    # Check from first candle AFTER range formation
    for i in range(range_candles, len(ask_prices)):
        # Check LONG breakout (ASK price breaks range high)
        # Fill at trigger price, not candle extreme
        if ask_prices[i] >= long_trigger:
            return i, 'LONG', long_trigger

        # Check SHORT breakout (BID price breaks range low)
        # Fill at trigger price, not candle extreme
        if bid_prices[i] <= short_trigger:
            return i, 'SHORT', short_trigger

    return None, None, None


def calculate_pnl(
    entry_price: float,
    exit_price: float,
    direction: str
) -> float:
    """
    Calculate P&L for a trade

    Args:
        entry_price: Entry price
        exit_price: Exit price
        direction: 'LONG' or 'SHORT'

    Returns:
        P&L in points (after transaction costs)
    """
    if direction == 'LONG':
        pnl = exit_price - entry_price
    else:  # SHORT
        pnl = entry_price - exit_price

    # Subtract transaction costs (slippage + commission)
    # 0.5 points slippage + 0.25 points commission per side
    transaction_costs = 1.5  # Total for round trip

    return pnl - transaction_costs
