#!/usr/bin/env python3
"""
Opening Range Breakout Optimizer

Implements 2-phase optimization approach to isolate the impact of:
- Phase 2A: Core parameters (range, entry, stop, RR ratio)
- Phase 2B: Trailing stop mechanisms

Gap information (size and direction) is recorded for all trades but NOT used
for filtering. Strategy takes FIRST breakout (LONG or SHORT) regardless of gap.

This modular approach reveals which components add value vs complexity.
"""

import pandas as pd
import numpy as np
import itertools
from datetime import datetime, time as dt_time
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import json
import logging
from pathlib import Path
from tqdm import tqdm
import multiprocessing
from functools import partial

# Import core modules
from ..core.data_processor import OpeningRangeDataProcessor, PreprocessedDayData
from ..core.strategy_logic import calculate_range, check_entry_signal, calculate_pnl
from ..core.trailing_stop_manager import TrailingStopManager, TrailingStopConfig
from .constraints import validate_opening_range_constraints


@dataclass
class OptimizationConfig:
    """Configuration for optimization"""
    sample_mode: bool = False
    sample_months: int = 6
    max_workers: Optional[int] = None
    enable_progress_bars: bool = True
    results_dir: Optional[str] = None
    use_ensemble: bool = False
    ensemble_size: int = 10
    min_trades_per_month: float = 10.0


class OpeningRangeOptimizer:
    """
    2-Phase Opening Range Breakout Optimizer

    Phase 2A: Core parameters WITHOUT trailing stops
    Phase 2B: Trailing stop parameters (using best core params)

    Gap information is recorded but NOT used for filtering.
    Strategy takes FIRST breakout (LONG or SHORT) regardless of gap direction.
    """

    def __init__(self, data_processor: OpeningRangeDataProcessor, config: OptimizationConfig = None):
        """
        Initialize optimizer

        Args:
            data_processor: Data processor with loaded market data
            config: Optimization configuration
        """
        self.data_processor = data_processor
        self.preprocessed_data = data_processor.preprocessed_data
        self.config = config or OptimizationConfig()

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        # Create results directory
        if self.config.results_dir is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.config.results_dir = f"results/opening_range/opening_range_results_{timestamp}"

        self.results_dir = Path(self.config.results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (self.results_dir / "individual_params").mkdir(exist_ok=True)
        (self.results_dir / "multi_phase").mkdir(exist_ok=True)
        (self.results_dir / "trades").mkdir(exist_ok=True)

        logging.info("Opening Range Optimizer initialized")
        logging.info(f"  Trading days: {len(self.preprocessed_data)}")
        logging.info(f"  Results directory: {self.results_dir}")

    # =============================================================================
    # PHASE 2A: CORE PARAMETERS (NO TRAILING)
    # =============================================================================

    def phase_2a_core_params(self) -> Tuple[Dict, pd.DataFrame]:
        """
        Phase 2A: Optimize core parameters WITH intelligent filters (no trailing stops)

        Core parameters:
        - range_candles: [2, 3, 4, 5]
        - entry_offset: [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
        - stop_loss: [25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]
        - risk_reward_ratio: [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]

        Intelligent filters:
        - volatility_filter: ['none', 'medium'] - ATR regime filtering
        - volume_threshold: [1.0, 1.1, 1.2, 1.3] - Volume confirmation (1.0=disabled, others=% above avg)
        - trend_filter: [False, True] - Trend alignment filter
        - trend_period: 50 (fixed when trend_filter=True)

        Time filter: 09:00-17:30 Berlin time (hard-coded in backtest logic)

        Total combinations: 4 × 7 × 11 × 7 × 2 × 4 × 2 = 34,496
        (Core: 2,156 × Filters: 16 = 34,496)

        Returns:
            (best_params, results_df)
        """
        logging.info("="*80)
        logging.info("PHASE 2A: CORE PARAMETER + INTELLIGENT FILTER OPTIMIZATION")
        logging.info("="*80)

        # Define parameter ranges
        range_candles_values = [2, 3, 4, 5]
        entry_offset_values = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
        stop_loss_values = [25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]
        risk_reward_values = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]

        # NEW: Intelligent filter parameters
        volatility_filter_values = ['none', 'medium']  # No filter vs goldilocks regime
        volume_threshold_values = [1.0, 1.1, 1.2, 1.3]  # Disabled, 10%, 20%, 30% above average
        trend_filter_values = [False, True]  # Disabled vs enabled

        # Generate all combinations
        param_combinations = list(itertools.product(
            range_candles_values,
            entry_offset_values,
            stop_loss_values,
            risk_reward_values,
            volatility_filter_values,
            volume_threshold_values,
            trend_filter_values
        ))

        logging.info(f"Testing {len(param_combinations):,} parameter combinations")
        logging.info(f"  Core parameters: {4 * 7 * 11 * 7:,} combinations")
        logging.info(f"  Filter combinations: {2 * 4 * 2} (volatility × volume × trend)")
        logging.info(f"  Total: {len(param_combinations):,} combinations")

        # Test each combination
        results = []
        for range_candles, entry_offset, stop_loss, risk_reward, vol_filter, vol_threshold, trend_enabled in tqdm(
            param_combinations,
            desc="Phase 2A",
            disable=not self.config.enable_progress_bars
        ):
            params = {
                'range_candles': range_candles,
                'entry_offset': entry_offset,
                'stop_loss': stop_loss,
                'risk_reward_ratio': risk_reward,
                'volatility_filter': vol_filter,
                'atr_period': 14,  # Fixed ATR period
                'volume_threshold': vol_threshold,
                'trend_filter': trend_enabled,
                'trend_period': 50,  # Fixed trend period
                'trailing_type': 'none',  # No trailing in Phase 2A
                'gap_threshold': 0,  # No gap filter in Phase 2A
                'gap_enforcement': 'track_only'
            }

            # Validate constraints
            is_valid, reason = validate_opening_range_constraints(params)
            if not is_valid:
                continue

            # Backtest
            trades = self.backtest_strategy(params)
            metrics = self.calculate_metrics(trades)

            # Store results
            result = {**params, **metrics}
            results.append(result)

        # Convert to DataFrame and sort by Sharpe ratio
        results_df = pd.DataFrame(results)
        results_df = results_df.sort_values('sharpe_ratio', ascending=False)

        # Save results
        results_df.to_csv(self.results_dir / "multi_phase" / "phase_2a_core_params.csv", index=False)

        # Get best parameters (single or ensemble)
        training_days = len(self.preprocessed_data)
        best_params = self._get_ensemble_parameters(results_df, training_days)

        # Need to backtest ensemble params to get metrics
        if self.config.use_ensemble:
            logging.info("\nBacktesting ensemble parameters...")
            ensemble_trades = self.backtest_strategy(best_params)
            ensemble_metrics = self.calculate_metrics(ensemble_trades)
            best_params.update(ensemble_metrics)

        logging.info(f"\nBest Phase 2A parameters:")
        logging.info(f"  Sharpe: {best_params.get('sharpe_ratio', 0):.3f}")
        logging.info(f"  Range Candles: {best_params['range_candles']}")
        logging.info(f"  Entry Offset: {best_params['entry_offset']}")
        logging.info(f"  Stop Loss: {best_params['stop_loss']}")
        logging.info(f"  Risk/Reward: {best_params['risk_reward_ratio']}")

        return best_params, results_df

    # =============================================================================
    # PHASE 2B: TRAILING STOP PARAMETERS
    # =============================================================================

    def phase_2b_trailing_params(self, best_core_params: Dict) -> Tuple[Dict, pd.DataFrame]:
        """
        Phase 2B: Optimize trailing stop parameters using best core params

        Parameters tested:
        - trailing_type: ['none', 'fixed_distance', 'percentage']
        - trailing_activation: [0.5, 1.0, 1.5, 'immediate']
        - trailing_distance: [15, 20, 25, 30, 35, 40] (if fixed_distance)
        - trailing_percentage: [0.5, 0.75, 1.0, 1.25, 1.5] (if percentage)

        Returns:
            (best_params, results_df)
        """
        logging.info("="*80)
        logging.info("PHASE 2B: TRAILING STOP OPTIMIZATION")
        logging.info("="*80)

        # Start with best core params (including intelligent filters)
        base_params = {
            'range_candles': best_core_params['range_candles'],
            'entry_offset': best_core_params['entry_offset'],
            'stop_loss': best_core_params['stop_loss'],
            'risk_reward_ratio': best_core_params['risk_reward_ratio'],
            'volatility_filter': best_core_params.get('volatility_filter', 'none'),
            'atr_period': best_core_params.get('atr_period', 14),
            'volume_threshold': best_core_params.get('volume_threshold', 1.0),
            'trend_filter': best_core_params.get('trend_filter', False),
            'trend_period': best_core_params.get('trend_period', 50),
            'gap_threshold': 0,
            'gap_enforcement': 'track_only'
        }

        results = []

        # Test 1: No trailing (baseline)
        params = {**base_params, 'trailing_type': 'none'}
        trades = self.backtest_strategy(params)
        metrics = self.calculate_metrics(trades)
        results.append({**params, **metrics})

        # Test 2: Fixed distance trailing
        for activation in [0.5, 1.0, 1.5]:
            for distance in [15, 20, 25, 30, 35, 40]:
                params = {
                    **base_params,
                    'trailing_type': 'fixed_distance',
                    'trailing_activation': activation,
                    'trailing_distance': distance
                }

                is_valid, _ = validate_opening_range_constraints(params)
                if not is_valid:
                    continue

                trades = self.backtest_strategy(params)
                metrics = self.calculate_metrics(trades)
                results.append({**params, **metrics})

        # Test 3: Percentage trailing
        for activation in [0.5, 1.0, 1.5]:
            for percentage in [0.5, 0.75, 1.0, 1.25, 1.5]:
                params = {
                    **base_params,
                    'trailing_type': 'percentage',
                    'trailing_activation': activation,
                    'trailing_percentage': percentage
                }

                is_valid, _ = validate_opening_range_constraints(params)
                if not is_valid:
                    continue

                trades = self.backtest_strategy(params)
                metrics = self.calculate_metrics(trades)
                results.append({**params, **metrics})

        # Convert to DataFrame and sort
        results_df = pd.DataFrame(results)
        results_df = results_df.sort_values('sharpe_ratio', ascending=False)

        # Save results
        results_df.to_csv(self.results_dir / "multi_phase" / "phase_2b_trailing_params.csv", index=False)

        # Get best parameters (single or ensemble)
        training_days = len(self.preprocessed_data)
        best_params = self._get_ensemble_parameters(results_df, training_days)

        # Need to backtest ensemble params to get metrics
        if self.config.use_ensemble:
            logging.info("\nBacktesting ensemble parameters...")
            ensemble_trades = self.backtest_strategy(best_params)
            ensemble_metrics = self.calculate_metrics(ensemble_trades)
            best_params.update(ensemble_metrics)

        logging.info(f"\nBest Phase 2B parameters:")
        logging.info(f"  Sharpe: {best_params.get('sharpe_ratio', 0):.3f}")
        logging.info(f"  Trailing Type: {best_params.get('trailing_type', 'none')}")
        if best_params.get('trailing_type') != 'none':
            logging.info(f"  Trailing Activation: {best_params.get('trailing_activation', 'N/A')}")

        return best_params, results_df

    # =============================================================================
    # CORE BACKTESTING LOGIC
    # =============================================================================

    def backtest_strategy(self, params: Dict) -> List[Dict]:
        """
        Backtest strategy across all trading days

        Args:
            params: Strategy parameters

        Returns:
            List of trade dictionaries
        """
        trades = []

        for day_data in self.preprocessed_data:
            trade = self.backtest_single_day(day_data, params)
            if trade is not None:
                trades.append(trade)

        return trades

    def backtest_single_day(self, day_data: PreprocessedDayData, params: Dict) -> Optional[Dict]:
        """
        Backtest strategy on a single trading day

        Args:
            day_data: Preprocessed day data
            params: Strategy parameters

        Returns:
            Trade dictionary or None if no trade
        """
        # Extract parameters
        range_candles = int(params['range_candles'])
        entry_offset = params['entry_offset']
        stop_loss = params['stop_loss']
        risk_reward_ratio = params['risk_reward_ratio']
        gap_threshold = params.get('gap_threshold', 0)
        gap_enforcement = params.get('gap_enforcement', 'track_only')
        volatility_filter = params.get('volatility_filter', 'none')
        atr_period = params.get('atr_period', 14)

        # NEW: Extract intelligent filter parameters
        volume_threshold = params.get('volume_threshold', 1.0)  # 1.0 = disabled
        trend_filter_enabled = params.get('trend_filter', False)
        trend_period = params.get('trend_period', 50)

        # NEW: Skip if no ATR data available (first ~80 days)
        if not self._has_valid_atr(day_data, atr_period):
            return None

        # NEW: Volatility filter check
        if not self._passes_volatility_filter(day_data, volatility_filter, atr_period):
            return None

        # Check minimum candles
        if len(day_data.mid_high) < range_candles + 1:
            return None

        # DEFENSIVE: Verify first candle is at or after 09:00 Berlin time
        # This catches any data loading issues that include pre-market auction data
        first_ts = pd.Timestamp(day_data.timestamps[0])
        if first_ts.hour < 9:
            logging.warning(f"Day {day_data.date}: First candle at {first_ts.strftime('%H:%M')} "
                          f"(before 09:00 Berlin) - skipping to avoid look-ahead bias")
            return None

        # Calculate range using MID prices
        # After timezone fix, first N candles are 09:00-09:XX Berlin time
        range_high, range_low, range_size = calculate_range(
            day_data.mid_high,
            day_data.mid_low,
            range_candles
        )

        # NEW: Check for entry signal WITH time filter
        entry_idx, direction, entry_price = self._check_entry_signal_with_filters(
            day_data,
            range_high,
            range_low,
            entry_offset,
            range_candles
        )

        if entry_idx is None:
            return None  # No breakout today

        # NEW: Volume confirmation filter
        if not self._has_volume_confirmation(day_data, entry_idx, volume_threshold):
            return None  # Insufficient volume

        # NEW: Trend alignment filter
        if trend_filter_enabled:
            trend = self._get_trend_direction(day_data, entry_idx, trend_period)
            if trend is not None:  # Has enough history for trend detection
                # Reject counter-trend trades
                if direction == 'LONG' and trend == 'DOWN':
                    return None  # Counter-trend LONG rejected
                if direction == 'SHORT' and trend == 'UP':
                    return None  # Counter-trend SHORT rejected
                # Allow with-trend and FLAT-trend trades

        # Gap information is recorded in trade data for analysis purposes only
        # NO filtering by gap size or direction - take ALL breakouts (LONG or SHORT)
        # This allows strategy to trade in both directions regardless of gap

        # Calculate target and initial stop
        if direction == 'LONG':
            initial_stop_price = entry_price - stop_loss
            target_price = entry_price + (stop_loss * risk_reward_ratio)
        else:  # SHORT
            initial_stop_price = entry_price + stop_loss
            target_price = entry_price - (stop_loss * risk_reward_ratio)

        # Setup trailing stop manager
        trailing_config = TrailingStopConfig(
            trailing_type=params.get('trailing_type', 'none'),
            trailing_activation=params.get('trailing_activation', 1.0),
            trailing_distance=params.get('trailing_distance', 25.0),
            trailing_percentage=params.get('trailing_percentage', 1.0)
        )
        trailing_manager = TrailingStopManager(trailing_config)

        # Calculate exit
        direction_int = 1 if direction == 'LONG' else -1
        exit_price, exit_reason, trailing_analytics = trailing_manager.calculate_exit(
            candle_data_bid=np.column_stack([
                day_data.bid_open, day_data.bid_high,
                day_data.bid_low, day_data.bid_close
            ]),
            candle_data_ask=np.column_stack([
                day_data.ask_open, day_data.ask_high,
                day_data.ask_low, day_data.ask_close
            ]),
            entry_price=entry_price,
            target_price=target_price,
            initial_stop_price=initial_stop_price,
            direction=direction_int,
            entry_candle_idx=entry_idx
        )

        # Calculate P&L
        pnl = calculate_pnl(entry_price, exit_price, direction)

        # Extract timing information
        exit_candle_idx = trailing_analytics.get('exit_candle_idx')
        entry_time = pd.Timestamp(day_data.timestamps[entry_idx])
        exit_time = pd.Timestamp(day_data.timestamps[exit_candle_idx]) if exit_candle_idx is not None else None

        # Calculate trade duration in minutes
        trade_duration_minutes = None
        if exit_time is not None and entry_time is not None:
            duration = exit_time - entry_time
            trade_duration_minutes = duration.total_seconds() / 60.0

        # Create trade record
        trade = {
            'date': day_data.date,
            'entry_time': entry_time,
            'exit_time': exit_time,
            'trade_duration_minutes': trade_duration_minutes,
            'entry_candle_idx': entry_idx,
            'exit_candle_idx': exit_candle_idx,
            'weekday': day_data.weekday,
            'direction': direction,
            'prev_day_close': day_data.prev_day_close_mid,
            'current_day_open': day_data.current_day_open_mid,
            'range_candles': range_candles,
            'entry_offset': entry_offset,
            'range_high': range_high,
            'range_low': range_low,
            'range_size': range_size,
            'gap_size': day_data.gap_size,
            'gap_direction': day_data.gap_direction,
            'entry_price': entry_price,
            'stop_price': initial_stop_price,
            'target_price': target_price,
            'exit_price': exit_price,
            'exit_reason': exit_reason,
            'pnl': pnl,
            'trailing_activated': trailing_analytics['trailing_activated'],
            'highest_high_reached': trailing_analytics.get('highest_high_reached'),
            'lowest_low_reached': trailing_analytics.get('lowest_low_reached'),
        }

        return trade

    def calculate_metrics(self, trades: List[Dict]) -> Dict:
        """
        Calculate performance metrics from trades using DAILY returns

        Sharpe ratio is calculated on daily P&L basis (industry standard):
        - Aggregate trades by trading day
        - Days with no trades have P&L = 0
        - Sharpe = (mean_daily_pnl / std_daily_pnl) * sqrt(252)

        This is the correct approach vs per-trade Sharpe which incorrectly
        assumes you trade every day.

        Args:
            trades: List of trade dictionaries

        Returns:
            Dictionary of metrics
        """
        if not trades:
            return {
                'total_trades': 0,
                'total_pnl': 0,
                'sharpe_ratio': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'max_drawdown': 0,
                'avg_pnl': 0
            }

        # Extract per-trade P&L for trade-level metrics
        pnls = [t['pnl'] for t in trades]
        pnl_array = np.array(pnls)

        # Basic metrics
        total_pnl = np.sum(pnl_array)
        avg_pnl = np.mean(pnl_array)

        # Win rate
        wins = np.sum(pnl_array > 0)
        win_rate = wins / len(pnls) * 100

        # Profit factor
        gross_profit = np.sum(pnl_array[pnl_array > 0])
        gross_loss = np.abs(np.sum(pnl_array[pnl_array < 0]))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

        # Sharpe ratio - CORRECTED to use DAILY returns
        # Aggregate trades by date to get daily P&L
        daily_pnl = {}
        for trade in trades:
            date = trade['date']
            if date not in daily_pnl:
                daily_pnl[date] = 0
            daily_pnl[date] += trade['pnl']

        # Get all trading days in the dataset (including days with no trades)
        all_dates = [day_data.date for day_data in self.preprocessed_data]
        daily_returns = np.array([daily_pnl.get(date, 0) for date in all_dates])

        # Calculate Sharpe on daily returns (standard practice)
        if len(daily_returns) > 1 and np.std(daily_returns, ddof=1) > 0:
            sharpe_ratio = (np.mean(daily_returns) / np.std(daily_returns, ddof=1)) * np.sqrt(252)
        else:
            sharpe_ratio = 0

        # Max drawdown - calculate from daily cumulative P&L
        cumulative = np.cumsum(daily_returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = cumulative - running_max
        max_drawdown = np.min(drawdown) if len(drawdown) > 0 else 0

        return {
            'total_trades': len(trades),
            'total_pnl': total_pnl,
            'sharpe_ratio': sharpe_ratio,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'avg_pnl': avg_pnl
        }

    def save_trades_to_csv(self, trades: List[Dict], file_path: Path):
        """
        Save list of trades to CSV file with proper formatting

        Args:
            trades: List of trade dictionaries
            file_path: Path object for output CSV file
        """
        if not trades:
            logging.warning(f"No trades to save to {file_path}")
            # Create empty CSV with headers
            empty_df = pd.DataFrame(columns=[
                'date', 'entry_time', 'exit_time', 'trade_duration_minutes',
                'entry_candle_idx', 'exit_candle_idx', 'weekday', 'direction',
                'entry_price', 'exit_price', 'pnl', 'stop_price', 'target_price',
                'exit_reason', 'range_candles', 'entry_offset', 'range_high',
                'range_low', 'range_size', 'gap_size', 'gap_direction',
                'trailing_activated', 'highest_high_reached', 'lowest_low_reached'
            ])
            empty_df.to_csv(file_path, index=False)
            return

        # Convert to DataFrame
        trades_df = pd.DataFrame(trades)

        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Save to CSV
        trades_df.to_csv(file_path, index=False)
        logging.info(f"Saved {len(trades)} trades to {file_path}")

    def _get_ensemble_parameters(self, results_df: pd.DataFrame, training_days: int) -> Dict:
        """
        Get ensemble average of top-N parameter sets

        Filters by minimum trade frequency, then returns weighted average
        of top parameter sets by Sharpe ratio.

        Args:
            results_df: DataFrame of results sorted by Sharpe ratio (descending)
            training_days: Number of trading days in training period

        Returns:
            Dictionary of ensemble-averaged parameters
        """
        if not self.config.use_ensemble:
            # Return single best parameter set
            return results_df.iloc[0].to_dict()

        logging.info(f"Applying ensemble averaging (top {self.config.ensemble_size} parameter sets)")

        # Calculate trades per month for each result
        # Assuming ~21 trading days per month
        months = training_days / 21
        results_df = results_df.copy()
        results_df['trades_per_month'] = results_df['total_trades'] / months

        # Filter by minimum frequency
        min_trades = self.config.min_trades_per_month
        filtered_df = results_df[results_df['trades_per_month'] >= min_trades]

        if len(filtered_df) == 0:
            logging.warning(f"NO parameter sets meet min trades requirement ({min_trades}/month)")
            logging.warning(f"Falling back to single best parameter set")
            return results_df.iloc[0].to_dict()

        if len(filtered_df) < self.config.ensemble_size:
            logging.warning(f"Only {len(filtered_df)} parameter sets meet min trades requirement")
            logging.warning(f"Using all {len(filtered_df)} sets for ensemble (requested {self.config.ensemble_size})")

        # Get top-N by Sharpe ratio
        n_sets = min(self.config.ensemble_size, len(filtered_df))
        top_n = filtered_df.nlargest(n_sets, 'sharpe_ratio')

        logging.info(f"Ensemble using {len(top_n)} parameter sets:")
        logging.info(f"  Sharpe range: {top_n['sharpe_ratio'].min():.3f} to {top_n['sharpe_ratio'].max():.3f}")
        logging.info(f"  Trade frequency range: {top_n['trades_per_month'].min():.1f} to {top_n['trades_per_month'].max():.1f} trades/month")

        # Weighted average by Sharpe ratio
        # Use absolute Sharpe values to avoid negative weights
        weights = np.abs(top_n['sharpe_ratio'])
        if weights.sum() > 0:
            weights = weights / weights.sum()
        else:
            # If all Sharpes are 0, use equal weights
            weights = np.ones(len(top_n)) / len(top_n)

        # Ensemble parameters - weighted average for continuous, rounded for discrete
        ensemble = {
            'range_candles': int(round(np.average(top_n['range_candles'], weights=weights))),
            'entry_offset': float(np.average(top_n['entry_offset'], weights=weights)),
            'stop_loss': int(round(np.average(top_n['stop_loss'], weights=weights))),
            'risk_reward_ratio': float(np.average(top_n['risk_reward_ratio'], weights=weights)),
        }

        # Handle filter parameters if present
        if 'volatility_filter' in top_n.columns:
            # Use mode (most common) for categorical parameter
            ensemble['volatility_filter'] = top_n['volatility_filter'].mode()[0]
        if 'atr_period' in top_n.columns:
            # Use weighted average for ATR period, rounded to nearest valid value [10, 14, 20]
            avg_atr = np.average(top_n['atr_period'], weights=weights)
            # Round to nearest valid period
            valid_periods = [10, 14, 20]
            ensemble['atr_period'] = min(valid_periods, key=lambda x: abs(x - avg_atr))

        # NEW: Handle intelligent filter parameters
        if 'volume_threshold' in top_n.columns:
            # Weighted average for volume threshold
            ensemble['volume_threshold'] = float(np.average(top_n['volume_threshold'], weights=weights))
        if 'trend_filter' in top_n.columns:
            # Use mode (most common) for boolean parameter
            ensemble['trend_filter'] = bool(top_n['trend_filter'].mode()[0])
        if 'trend_period' in top_n.columns:
            # Use weighted average, rounded to integer
            ensemble['trend_period'] = int(round(np.average(top_n['trend_period'], weights=weights)))

        # Copy metadata from best set
        best_row = top_n.iloc[0]
        ensemble['trailing_type'] = best_row.get('trailing_type', 'none')
        ensemble['gap_threshold'] = best_row.get('gap_threshold', 0)
        ensemble['gap_enforcement'] = best_row.get('gap_enforcement', 'track_only')

        # Add trailing parameters if present
        if 'trailing_activation' in best_row:
            ensemble['trailing_activation'] = best_row['trailing_activation']
        if 'trailing_distance' in best_row:
            ensemble['trailing_distance'] = best_row['trailing_distance']
        if 'trailing_percentage' in best_row:
            ensemble['trailing_percentage'] = best_row['trailing_percentage']

        logging.info(f"Ensemble parameters:")
        logging.info(f"  Range Candles: {ensemble['range_candles']} (avg of top {n_sets})")
        logging.info(f"  Entry Offset: {ensemble['entry_offset']:.2f}")
        logging.info(f"  Stop Loss: {ensemble['stop_loss']}")
        logging.info(f"  Risk/Reward: {ensemble['risk_reward_ratio']:.2f}")

        return ensemble

    # =============================================================================
    # FILTER HELPER METHODS
    # =============================================================================

    def _has_valid_atr(self, day_data: PreprocessedDayData, atr_period: int) -> bool:
        """
        Check if day has valid ATR percentile data

        Days without sufficient history (first ~80 days) will return False
        and be skipped in trading.

        Args:
            day_data: Day data to check
            atr_period: ATR period (10, 14, or 20)

        Returns:
            True if day has valid ATR percentile
        """
        if atr_period == 10:
            return day_data.atr_percentile_10 is not None
        elif atr_period == 14:
            return day_data.atr_percentile_14 is not None
        elif atr_period == 20:
            return day_data.atr_percentile_20 is not None
        return False

    def _passes_volatility_filter(self, day_data: PreprocessedDayData,
                                   filter_type: str, atr_period: int) -> bool:
        """
        Check if day passes volatility regime filter

        Filter types:
        - 'none': No filter (always passes)
        - 'low': ATR percentile < 40 (low volatility regime)
        - 'medium': ATR percentile 40-80 (goldilocks regime)
        - 'high': ATR percentile > 80 (high volatility regime)

        Args:
            day_data: Day data to check
            filter_type: Filter type ('none', 'low', 'medium', 'high')
            atr_period: ATR period to use (10, 14, or 20)

        Returns:
            True if day passes the filter
        """
        if filter_type == 'none':
            return True

        # Get appropriate percentile based on ATR period
        if atr_period == 10:
            percentile = day_data.atr_percentile_10
        elif atr_period == 14:
            percentile = day_data.atr_percentile_14
        elif atr_period == 20:
            percentile = day_data.atr_percentile_20
        else:
            return True

        if percentile is None:
            return False

        # Check regime
        if filter_type == 'low':
            return percentile < 40
        elif filter_type == 'medium':
            return 40 <= percentile <= 80
        elif filter_type == 'high':
            return percentile > 80

        return True

    def _has_volume_confirmation(self, day_data: PreprocessedDayData,
                                  entry_idx: int, volume_threshold: float) -> bool:
        """
        Check if breakout candle has sufficient volume confirmation

        Requires breakout candle volume to be >= average volume × threshold.
        Uses 20-candle rolling average for comparison.

        Args:
            day_data: Day data
            entry_idx: Candle index of breakout
            volume_threshold: Multiplier for average volume (e.g., 1.2 = 20% above average)

        Returns:
            True if volume confirmation met (or threshold is 1.0 = disabled)
        """
        # If threshold is 1.0, filter is disabled
        if volume_threshold <= 1.0:
            return True

        # Get entry candle volume and average
        entry_volume = day_data.bid_volume[entry_idx]
        avg_volume = day_data.avg_volume[entry_idx]

        # Avoid division by zero
        if avg_volume <= 0:
            return False

        # Check if entry volume meets threshold
        return entry_volume >= (avg_volume * volume_threshold)

    def _get_trend_direction(self, day_data: PreprocessedDayData,
                             entry_idx: int, trend_period: int = 50) -> Optional[str]:
        """
        Determine trend direction using SMA of mid prices

        Compares current price to Simple Moving Average to determine trend.

        Args:
            day_data: Day data
            entry_idx: Current candle index
            trend_period: Number of candles for SMA calculation

        Returns:
            'UP' if price > SMA, 'DOWN' if price < SMA, None if insufficient history
        """
        # Need enough history for trend calculation
        if entry_idx < trend_period:
            return None

        # Calculate SMA of mid close prices
        sma = np.mean(day_data.mid_close[entry_idx - trend_period:entry_idx])
        current_price = day_data.mid_close[entry_idx]

        # Determine trend direction
        if current_price > sma:
            return 'UP'
        elif current_price < sma:
            return 'DOWN'
        else:
            return 'FLAT'

    def _is_valid_trading_time(self, timestamp) -> bool:
        """
        Hard-coded time filter: 09:00-17:30 Berlin time (CET/CEST)

        Ensures entries only occur during DAX regular market hours.
        Pre-market auction (before 09:00) and post-close (after 17:30) excluded.

        Args:
            timestamp: Timestamp to check (numpy.datetime64 or pd.Timestamp, in Berlin time)

        Returns:
            True if within trading hours
        """
        # Convert numpy.datetime64 to pandas Timestamp to access hour/minute
        if isinstance(timestamp, np.datetime64):
            timestamp = pd.Timestamp(timestamp)

        hour = timestamp.hour
        minute = timestamp.minute

        # Before 09:00 Berlin time (pre-market auction)
        if hour < 9:
            return False

        # After 17:30 Berlin time (post-close)
        if hour > 17:
            return False
        if hour == 17 and minute > 30:
            return False

        return True

    def _check_entry_signal_with_filters(self, day_data: PreprocessedDayData,
                                         range_high: float, range_low: float,
                                         entry_offset: float, range_candles: int):
        """
        Check for entry signal with time-of-day filter

        Only allows entries during 09:00-17:30 Berlin time (DAX market hours).
        Entry price is filled at trigger level (range + offset), not candle extreme.

        Args:
            day_data: Day data (timestamps in Berlin time)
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
        for i in range(range_candles, len(day_data.timestamps)):
            timestamp = day_data.timestamps[i]

            # NEW: Time filter (hard-coded)
            if not self._is_valid_trading_time(timestamp):
                continue

            # Check LONG breakout (ASK price breaks range high)
            if day_data.ask_high[i] >= long_trigger:
                return i, 'LONG', long_trigger

            # Check SHORT breakout (BID price breaks range low)
            if day_data.bid_low[i] <= short_trigger:
                return i, 'SHORT', short_trigger

        return None, None, None

    # =============================================================================
    # MAIN OPTIMIZATION RUNNER
    # =============================================================================

    def run_all_phases(self) -> Dict:
        """
        Run all 2 optimization phases

        Phase 2A: Core parameters (range, entry, stop, RR ratio)
        Phase 2B: Trailing stop mechanisms

        Gap information is recorded for analysis but NOT used for filtering.

        Returns:
            Dictionary with final best parameters
        """
        logging.info("="*80)
        logging.info("STARTING 2-PHASE OPENING RANGE OPTIMIZATION")
        logging.info("="*80)

        # Phase 2A: Core parameters
        best_core, phase_2a_df = self.phase_2a_core_params()

        # Phase 2B: Trailing stops (FINAL PHASE)
        final_best, phase_2b_df = self.phase_2b_trailing_params(best_core)

        # Set gap parameters to track-only mode (no filtering)
        final_best['gap_threshold'] = 0
        final_best['gap_enforcement'] = 'track_only'

        # Save final results
        final_params_file = self.results_dir / "multi_phase" / "final_optimized_params.json"
        with open(final_params_file, 'w') as f:
            json.dump(final_best, f, indent=2, default=str)

        # Generate final trades with best parameters
        final_trades = self.backtest_strategy(final_best)
        trades_df = pd.DataFrame(final_trades)
        trades_df.to_csv(self.results_dir / "trades" / "final_optimized_trades.csv", index=False)

        # Final metrics
        final_metrics = self.calculate_metrics(final_trades)
        metrics_df = pd.DataFrame([final_metrics])
        metrics_df.to_csv(self.results_dir / "trades" / "final_performance_metrics.csv", index=False)

        logging.info("="*80)
        logging.info("OPTIMIZATION COMPLETE")
        logging.info(f"Results saved to: {self.results_dir}")
        logging.info("="*80)

        return final_best


if __name__ == "__main__":
    """Test the optimizer with sample data"""
    # Load data
    processor = OpeningRangeDataProcessor()
    data = processor.load_and_preprocess(sample_months=6)

    # Run optimization
    config = OptimizationConfig(sample_mode=True, sample_months=6)
    optimizer = OpeningRangeOptimizer(processor, config)
    best_params = optimizer.run_all_phases()

    print(f"\nFinal best parameters:")
    for key, value in best_params.items():
        print(f"  {key}: {value}")
