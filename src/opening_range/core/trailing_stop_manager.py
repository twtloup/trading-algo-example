#!/usr/bin/env python3
"""
Trailing Stop Manager for Opening Range Breakout Strategy

Implements comprehensive trailing stop mechanisms:
1. Fixed Distance: Trail by N points from highest high / lowest low
2. Percentage: Trail by X% of current price
3. None: Fixed target/stop only

Key Innovation: Allows testing which trailing mechanism works best for
intraday breakout strategies with different market conditions.
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple, Optional, Dict
from enum import Enum


class TrailingType(Enum):
    """Trailing stop types"""
    NONE = "none"
    FIXED_DISTANCE = "fixed_distance"
    PERCENTAGE = "percentage"


class ExitReason(Enum):
    """Exit reason codes"""
    TARGET = "TARGET"
    STOP_LOSS = "STOP_LOSS"
    TRAILING_STOP = "TRAILING_STOP"
    END_OF_DAY = "END_OF_DAY"


@dataclass
class TrailingStopConfig:
    """Configuration for trailing stop mechanism"""
    trailing_type: str = "none"
    trailing_activation: float = 1.0  # Multiplier of stop_loss
    trailing_distance: float = 25.0   # Points (for fixed_distance)
    trailing_percentage: float = 1.0  # Percentage (for percentage type)

    def __post_init__(self):
        """Validate configuration"""
        if self.trailing_type not in ['none', 'fixed_distance', 'percentage']:
            raise ValueError(f"Invalid trailing_type: {self.trailing_type}")


@dataclass
class TrailingStopState:
    """State tracking for trailing stop during trade execution"""
    is_active: bool = False
    activation_price: Optional[float] = None
    current_stop: float = 0.0
    highest_high: Optional[float] = None  # For LONG trades
    lowest_low: Optional[float] = None    # For SHORT trades
    initial_stop: float = 0.0


class TrailingStopManager:
    """
    Manages trailing stop logic for both LONG and SHORT trades

    Trailing Stop Logic:
    1. Monitor profit until activation threshold reached
    2. Once activated, trail stop based on:
       - Fixed Distance: Stop = extreme_price ± trailing_distance
       - Percentage: Stop = extreme_price ± (extreme_price × trailing_pct)
    3. Update stop only when new extreme is reached (not every candle)
    4. Exit immediately if trailing stop is hit
    """

    def __init__(self, config: TrailingStopConfig):
        """
        Initialize trailing stop manager

        Args:
            config: TrailingStopConfig object with trailing parameters
        """
        self.config = config

    def calculate_exit(
        self,
        candle_data_bid: np.ndarray,
        candle_data_ask: np.ndarray,
        entry_price: float,
        target_price: float,
        initial_stop_price: float,
        direction: int,  # 1 for LONG, -1 for SHORT
        entry_candle_idx: int
    ) -> Tuple[float, str, Dict]:
        """
        Calculate exit price considering target, stop, and trailing stop

        Args:
            candle_data_bid: BID price array (n_candles, 4) [open, high, low, close]
            candle_data_ask: ASK price array (n_candles, 4) [open, high, low, close]
            entry_price: Entry price (ASK for LONG, BID for SHORT)
            target_price: Fixed target price
            initial_stop_price: Initial stop loss price
            direction: 1 for LONG, -1 for SHORT
            entry_candle_idx: Index of entry candle

        Returns:
            (exit_price, exit_reason, trailing_analytics)
        """

        # Initialize trailing stop state
        state = TrailingStopState(
            current_stop=initial_stop_price,
            initial_stop=initial_stop_price,
            highest_high=entry_price if direction > 0 else None,
            lowest_low=entry_price if direction < 0 else None
        )

        # Calculate activation threshold
        if self.config.trailing_type == 'none':
            activation_profit = float('inf')  # Never activate
        elif isinstance(self.config.trailing_activation, str) and self.config.trailing_activation == 'immediate':
            activation_profit = 0.0  # Activate immediately
        else:
            # Activation is multiplier of stop loss distance
            stop_distance = abs(entry_price - initial_stop_price)
            activation_profit = self.config.trailing_activation * stop_distance

        # Analytics tracking
        analytics = {
            'trailing_activated': False,
            'activation_candle': None,
            'highest_high_reached': None,
            'lowest_low_reached': None,
            'trailing_stop_moves': 0,
            'final_trailing_stop': None,
            'exit_candle_idx': None
        }

        # Process each candle after entry
        n_candles = len(candle_data_bid)

        for i in range(entry_candle_idx + 1, n_candles):
            # Get current candle prices
            # LONG: Monitor BID for exits (we sell at BID)
            # SHORT: Monitor ASK for exits (we cover at ASK)
            if direction > 0:  # LONG trade
                candle_high = candle_data_bid[i, 1]
                candle_low = candle_data_bid[i, 2]
                candle_close = candle_data_bid[i, 3]
            else:  # SHORT trade
                candle_high = candle_data_ask[i, 1]
                candle_low = candle_data_ask[i, 2]
                candle_close = candle_data_ask[i, 3]

            # Update extremes
            if direction > 0:  # LONG
                if state.highest_high is None or candle_high > state.highest_high:
                    state.highest_high = candle_high
                    analytics['highest_high_reached'] = candle_high
            else:  # SHORT
                if state.lowest_low is None or candle_low < state.lowest_low:
                    state.lowest_low = candle_low
                    analytics['lowest_low_reached'] = candle_low

            # Calculate current profit
            if direction > 0:  # LONG
                current_profit = state.highest_high - entry_price
            else:  # SHORT
                current_profit = entry_price - state.lowest_low

            # Check if trailing stop should activate
            if not state.is_active and current_profit >= activation_profit:
                state.is_active = True
                state.activation_price = state.highest_high if direction > 0 else state.lowest_low
                analytics['trailing_activated'] = True
                analytics['activation_candle'] = i

                # Set initial trailing stop
                self._update_trailing_stop(state, direction)

            # Update trailing stop if active
            if state.is_active:
                old_stop = state.current_stop
                self._update_trailing_stop(state, direction)

                # Track if stop moved
                if state.current_stop != old_stop:
                    analytics['trailing_stop_moves'] += 1

            # Check exit conditions (order matters!)

            # 1. Check TARGET first (highest priority)
            if direction > 0:  # LONG
                if candle_high >= target_price:
                    analytics['final_trailing_stop'] = state.current_stop if state.is_active else None
                    analytics['exit_candle_idx'] = i
                    return target_price, ExitReason.TARGET.value, analytics
            else:  # SHORT
                if candle_low <= target_price:
                    analytics['final_trailing_stop'] = state.current_stop if state.is_active else None
                    analytics['exit_candle_idx'] = i
                    return target_price, ExitReason.TARGET.value, analytics

            # 2. Check TRAILING STOP (if active)
            if state.is_active:
                if direction > 0:  # LONG
                    if candle_low <= state.current_stop:
                        analytics['final_trailing_stop'] = state.current_stop
                        analytics['exit_candle_idx'] = i
                        return state.current_stop, ExitReason.TRAILING_STOP.value, analytics
                else:  # SHORT
                    if candle_high >= state.current_stop:
                        analytics['final_trailing_stop'] = state.current_stop
                        analytics['exit_candle_idx'] = i
                        return state.current_stop, ExitReason.TRAILING_STOP.value, analytics

            # 3. Check INITIAL STOP LOSS (if trailing not active)
            if not state.is_active:
                if direction > 0:  # LONG
                    if candle_low <= initial_stop_price:
                        analytics['final_trailing_stop'] = None
                        analytics['exit_candle_idx'] = i
                        return initial_stop_price, ExitReason.STOP_LOSS.value, analytics
                else:  # SHORT
                    if candle_high >= initial_stop_price:
                        analytics['final_trailing_stop'] = None
                        analytics['exit_candle_idx'] = i
                        return initial_stop_price, ExitReason.STOP_LOSS.value, analytics

        # 4. END OF DAY exit (close at last candle close price)
        final_price = candle_data_bid[-1, 3] if direction > 0 else candle_data_ask[-1, 3]
        analytics['final_trailing_stop'] = state.current_stop if state.is_active else None
        analytics['exit_candle_idx'] = n_candles - 1
        return final_price, ExitReason.END_OF_DAY.value, analytics

    def _update_trailing_stop(self, state: TrailingStopState, direction: int):
        """
        Update trailing stop based on current extreme price

        Args:
            state: Current trailing stop state
            direction: 1 for LONG, -1 for SHORT
        """
        if self.config.trailing_type == 'fixed_distance':
            # Fixed distance trailing
            if direction > 0:  # LONG
                new_stop = state.highest_high - self.config.trailing_distance
                # Only move stop up, never down
                state.current_stop = max(state.current_stop, new_stop)
            else:  # SHORT
                new_stop = state.lowest_low + self.config.trailing_distance
                # Only move stop down, never up
                state.current_stop = min(state.current_stop, new_stop)

        elif self.config.trailing_type == 'percentage':
            # Percentage trailing
            if direction > 0:  # LONG
                trail_amount = state.highest_high * (self.config.trailing_percentage / 100)
                new_stop = state.highest_high - trail_amount
                # Only move stop up, never down
                state.current_stop = max(state.current_stop, new_stop)
            else:  # SHORT
                trail_amount = state.lowest_low * (self.config.trailing_percentage / 100)
                new_stop = state.lowest_low + trail_amount
                # Only move stop down, never up
                state.current_stop = min(state.current_stop, new_stop)

    def get_trailing_effectiveness(self, analytics: Dict) -> Dict[str, any]:
        """
        Analyze trailing stop effectiveness

        Args:
            analytics: Analytics dictionary from calculate_exit

        Returns:
            Dictionary with effectiveness metrics
        """
        return {
            'was_trailing_used': analytics.get('trailing_activated', False),
            'activation_candle': analytics.get('activation_candle'),
            'stop_moves': analytics.get('trailing_stop_moves', 0),
            'extreme_reached': (
                analytics.get('highest_high_reached')
                or analytics.get('lowest_low_reached')
            ),
            'final_stop': analytics.get('final_trailing_stop')
        }


if __name__ == "__main__":
    """Test trailing stop manager"""

    print("TESTING TRAILING STOP MANAGER")
    print("="*80)

    # Create sample candle data (BID and ASK)
    # Simulating a price move from 18000 to 18100 then back to 18030
    n_candles = 20
    bid_candles = np.array([
        [18000 + i*5, 18000 + i*5 + 3, 18000 + i*5 - 2, 18000 + i*5 + 1]
        if i < 10 else
        [18050 - (i-10)*2, 18050 - (i-10)*2 + 2, 18050 - (i-10)*2 - 3, 18050 - (i-10)*2 - 1]
        for i in range(n_candles)
    ], dtype=np.float32)

    ask_candles = bid_candles + 1.0  # 1 point spread

    # Test 1: Fixed Distance Trailing (LONG trade)
    print("\nTest 1: Fixed Distance Trailing - LONG Trade")
    print("-" * 80)

    config = TrailingStopConfig(
        trailing_type='fixed_distance',
        trailing_activation=1.0,  # Activate at 50 points profit
        trailing_distance=25.0
    )

    manager = TrailingStopManager(config)

    entry_price = 18005.0  # Enter LONG at ASK
    target_price = 18155.0  # 150 points target
    initial_stop = 17955.0  # 50 points stop

    exit_price, exit_reason, analytics = manager.calculate_exit(
        candle_data_bid=bid_candles,
        candle_data_ask=ask_candles,
        entry_price=entry_price,
        target_price=target_price,
        initial_stop_price=initial_stop,
        direction=1,  # LONG
        entry_candle_idx=0
    )

    print(f"Entry: {entry_price:.2f}")
    print(f"Target: {target_price:.2f}")
    print(f"Initial Stop: {initial_stop:.2f}")
    print(f"\nExit Price: {exit_price:.2f}")
    print(f"Exit Reason: {exit_reason}")
    print(f"Trailing Activated: {analytics['trailing_activated']}")
    print(f"Highest High: {analytics['highest_high_reached']:.2f}" if analytics['highest_high_reached'] else "N/A")
    print(f"Stop Moves: {analytics['trailing_stop_moves']}")
    print(f"Final Trailing Stop: {analytics['final_trailing_stop']:.2f}" if analytics['final_trailing_stop'] else "N/A")

    pnl = exit_price - entry_price
    print(f"\nP&L: {pnl:.2f} points")

    # Test 2: No Trailing (Fixed Target/Stop only)
    print("\n" + "="*80)
    print("Test 2: No Trailing - Fixed Target/Stop Only")
    print("-" * 80)

    config_no_trailing = TrailingStopConfig(trailing_type='none')
    manager_no_trailing = TrailingStopManager(config_no_trailing)

    exit_price_no_trail, exit_reason_no_trail, analytics_no_trail = manager_no_trailing.calculate_exit(
        candle_data_bid=bid_candles,
        candle_data_ask=ask_candles,
        entry_price=entry_price,
        target_price=target_price,
        initial_stop_price=initial_stop,
        direction=1,
        entry_candle_idx=0
    )

    print(f"Exit Price: {exit_price_no_trail:.2f}")
    print(f"Exit Reason: {exit_reason_no_trail}")
    print(f"Trailing Activated: {analytics_no_trail['trailing_activated']}")

    pnl_no_trail = exit_price_no_trail - entry_price
    print(f"\nP&L: {pnl_no_trail:.2f} points")

    # Compare results
    print("\n" + "="*80)
    print("COMPARISON: Trailing vs No Trailing")
    print("-" * 80)
    print(f"With Trailing: {pnl:.2f} points ({exit_reason})")
    print(f"Without Trailing: {pnl_no_trail:.2f} points ({exit_reason_no_trail})")
    print(f"Difference: {pnl - pnl_no_trail:+.2f} points")

    if pnl > pnl_no_trail:
        print("\n✓ Trailing stop IMPROVED the result (locked in profit)")
    elif pnl < pnl_no_trail:
        print("\n✗ Trailing stop WORSENED the result (stopped out too early)")
    else:
        print("\n= Trailing stop had NO IMPACT")

    print("="*80)
