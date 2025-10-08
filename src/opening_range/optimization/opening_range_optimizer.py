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
        Phase 2A: Optimize core parameters WITHOUT trailing stops

        Parameters tested:
        - range_candles: [2, 3, 4, 5]
        - entry_offset: [1, 1.5, 2, 2.5, 3, 4, 5]
        - stop_loss: [25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]
        - risk_reward_ratio: [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]

        Total combinations: 4 × 7 × 11 × 7 = 2,156

        Returns:
            (best_params, results_df)
        """
        logging.info("="*80)
        logging.info("PHASE 2A: CORE PARAMETER OPTIMIZATION")
        logging.info("="*80)

        # Define parameter ranges
        range_candles_values = [2, 3, 4, 5]
        entry_offset_values = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
        stop_loss_values = [25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]
        risk_reward_values = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]

        # Generate all combinations
        param_combinations = list(itertools.product(
            range_candles_values,
            entry_offset_values,
            stop_loss_values,
            risk_reward_values
        ))

        logging.info(f"Testing {len(param_combinations):,} parameter combinations")

        # Test each combination
        results = []
        for range_candles, entry_offset, stop_loss, risk_reward in tqdm(
            param_combinations,
            desc="Phase 2A",
            disable=not self.config.enable_progress_bars
        ):
            params = {
                'range_candles': range_candles,
                'entry_offset': entry_offset,
                'stop_loss': stop_loss,
                'risk_reward_ratio': risk_reward,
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

        best_params = results_df.iloc[0].to_dict()
        logging.info(f"\nBest Phase 2A parameters:")
        logging.info(f"  Sharpe: {best_params['sharpe_ratio']:.3f}")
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

        # Start with best core params
        base_params = {
            'range_candles': best_core_params['range_candles'],
            'entry_offset': best_core_params['entry_offset'],
            'stop_loss': best_core_params['stop_loss'],
            'risk_reward_ratio': best_core_params['risk_reward_ratio'],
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

        best_params = results_df.iloc[0].to_dict()
        logging.info(f"\nBest Phase 2B parameters:")
        logging.info(f"  Sharpe: {best_params['sharpe_ratio']:.3f}")
        logging.info(f"  Trailing Type: {best_params['trailing_type']}")
        if best_params['trailing_type'] != 'none':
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

        # Check minimum candles
        if len(day_data.mid_high) < range_candles + 1:
            return None

        # Calculate range using MID prices
        range_high, range_low, range_size = calculate_range(
            day_data.mid_high,
            day_data.mid_low,
            range_candles
        )

        # Check for entry signal (uses BID/ASK for realistic entry prices)
        entry_idx, direction, entry_price = check_entry_signal(
            day_data.ask_high,  # LONG entries monitored on ASK
            day_data.bid_low,   # SHORT entries monitored on BID
            range_high,
            range_low,
            entry_offset,
            range_candles
        )

        if entry_idx is None:
            return None  # No breakout today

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

        # Create trade record
        trade = {
            'date': day_data.date,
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
        Calculate performance metrics from trades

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

        # Extract P&L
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

        # Sharpe ratio
        if len(pnls) > 1 and np.std(pnl_array, ddof=1) > 0:
            sharpe_ratio = (avg_pnl / np.std(pnl_array, ddof=1)) * np.sqrt(252)
        else:
            sharpe_ratio = 0

        # Max drawdown
        cumulative = np.cumsum(pnl_array)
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
