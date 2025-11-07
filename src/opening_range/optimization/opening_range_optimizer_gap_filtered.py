#!/usr/bin/env python3
"""
Opening Range Breakout Optimizer with Gap Filtering

Extends base optimizer with STRICT gap-based directional filtering:
- LONG trades: Only after UP or FLAT gaps
- SHORT trades: Only after FLAT gaps

Also tests extended range periods (30min, 60min) and comprehensive trailing stop comparison.

Based on analysis showing:
- LONG after DOWN gaps: -1,424 pts (catastrophic)
- SHORT after FLAT gaps: +1,008 pts (+26.54 avg) - excellent
- SHORT after UP/DOWN gaps: weak/marginal performance
"""

import pandas as pd
import numpy as np
import itertools
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import json
import logging
from pathlib import Path
from tqdm import tqdm

# Import base optimizer and core modules
from .opening_range_optimizer import OpeningRangeOptimizer, OptimizationConfig
from ..core.data_processor import OpeningRangeDataProcessor, PreprocessedDayData
from ..core.strategy_logic import calculate_range, check_entry_signal, calculate_pnl
from ..core.trailing_stop_manager import TrailingStopManager, TrailingStopConfig
from .constraints import validate_opening_range_constraints


class GapFilteredOptimizer(OpeningRangeOptimizer):
    """
    Gap-filtered Opening Range Optimizer

    Implements STRICT conditional gap filtering:
    - LONG: Only UP or FLAT gaps (excludes DOWN)
    - SHORT: Only FLAT gaps (excludes UP and DOWN)

    Extended features:
    - Tests 30-minute (6 candles) and 60-minute (12 candles) ranges
    - Compares filtered vs unfiltered performance
    - Comprehensive trailing stop evaluation (none vs percentage vs fixed)
    """

    def __init__(self, data_processor: OpeningRangeDataProcessor, config: OptimizationConfig = None):
        """
        Initialize gap-filtered optimizer

        Args:
            data_processor: Data processor with loaded market data
            config: Optimization configuration
        """
        super().__init__(data_processor, config)

        # Update results directory naming
        if self.config.results_dir is None or 'opening_range_results_' in str(self.config.results_dir):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.config.results_dir = f"results/opening_range/gap_filtered_results_{timestamp}"
            self.results_dir = Path(self.config.results_dir)
            self.results_dir.mkdir(parents=True, exist_ok=True)

            # Create subdirectories
            (self.results_dir / "individual_params").mkdir(exist_ok=True)
            (self.results_dir / "multi_phase").mkdir(exist_ok=True)
            (self.results_dir / "trades").mkdir(exist_ok=True)

        logging.info("Gap-Filtered Optimizer initialized")
        logging.info("  STRICT filtering: LONG (UP/FLAT), SHORT (FLAT only)")

    # =============================================================================
    # OVERRIDE: PHASE 2A WITH GAP FILTERING
    # =============================================================================

    def phase_2a_core_params(self) -> Tuple[Dict, pd.DataFrame]:
        """
        Phase 2A: Optimize core parameters with gap filtering comparison

        Parameters tested:
        - range_candles: [2, 3, 4, 5, 6, 12] (NEW: 6=30min, 12=60min)
        - entry_offset: [1, 1.5, 2, 2.5, 3, 4, 5]
        - stop_loss: [25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]
        - risk_reward_ratio: [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
        - gap_filter_enabled: [False, True] (compare both)

        Total combinations: 6 × 7 × 11 × 7 × 2 = 6,468

        Returns:
            (best_params, results_df)
        """
        logging.info("="*80)
        logging.info("PHASE 2A: CORE PARAMETER OPTIMIZATION WITH GAP FILTERING")
        logging.info("="*80)

        # Define parameter ranges (EXTENDED)
        range_candles_values = [2, 3, 4, 5, 6, 12]  # Up to 60 minutes
        entry_offset_values = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
        stop_loss_values = [25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]
        risk_reward_values = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
        gap_filter_modes = [False, True]  # Test both filtered and unfiltered

        # Generate all combinations
        param_combinations = list(itertools.product(
            range_candles_values,
            entry_offset_values,
            stop_loss_values,
            risk_reward_values,
            gap_filter_modes
        ))

        logging.info(f"Testing {len(param_combinations):,} parameter combinations")
        logging.info(f"  Range periods: 10-60 minutes (2-12 candles)")
        logging.info(f"  Gap filtering: Comparing filtered vs unfiltered")

        # Test each combination
        results = []
        for range_candles, entry_offset, stop_loss, risk_reward, gap_filter in tqdm(
            param_combinations,
            desc="Phase 2A (Gap Filtered)",
            disable=not self.config.enable_progress_bars
        ):
            params = {
                'range_candles': range_candles,
                'entry_offset': entry_offset,
                'stop_loss': stop_loss,
                'risk_reward_ratio': risk_reward,
                'trailing_type': 'none',  # No trailing in Phase 2A
                'gap_filter_enabled': gap_filter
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

        # Save all results
        results_df.to_csv(self.results_dir / "multi_phase" / "phase_2a_core_params.csv", index=False)

        # Create gap filter comparison
        self._create_gap_filter_comparison(results_df)

        # Get best parameters overall
        best_params = results_df.iloc[0].to_dict()
        logging.info(f"\nBest Phase 2A parameters:")
        logging.info(f"  Sharpe: {best_params['sharpe_ratio']:.3f}")
        logging.info(f"  Range Candles: {int(best_params['range_candles'])} ({int(best_params['range_candles'])*5} min)")
        logging.info(f"  Entry Offset: {best_params['entry_offset']}")
        logging.info(f"  Stop Loss: {best_params['stop_loss']}")
        logging.info(f"  Risk/Reward: {best_params['risk_reward_ratio']}")
        logging.info(f"  Gap Filter: {'ENABLED' if best_params['gap_filter_enabled'] else 'DISABLED'}")

        return best_params, results_df

    def _create_gap_filter_comparison(self, results_df: pd.DataFrame):
        """Create side-by-side comparison of filtered vs unfiltered"""
        # Group by gap filter status
        filtered = results_df[results_df['gap_filter_enabled'] == True].nlargest(1, 'sharpe_ratio')
        unfiltered = results_df[results_df['gap_filter_enabled'] == False].nlargest(1, 'sharpe_ratio')

        comparison = pd.DataFrame({
            'Mode': ['Unfiltered (Baseline)', 'Filtered (STRICT)'],
            'Gap Filter': [False, True],
            'Sharpe Ratio': [
                unfiltered.iloc[0]['sharpe_ratio'] if len(unfiltered) > 0 else 0,
                filtered.iloc[0]['sharpe_ratio'] if len(filtered) > 0 else 0
            ],
            'Total Trades': [
                int(unfiltered.iloc[0]['total_trades']) if len(unfiltered) > 0 else 0,
                int(filtered.iloc[0]['total_trades']) if len(filtered) > 0 else 0
            ],
            'Total P&L': [
                unfiltered.iloc[0]['total_pnl'] if len(unfiltered) > 0 else 0,
                filtered.iloc[0]['total_pnl'] if len(filtered) > 0 else 0
            ],
            'Win Rate': [
                unfiltered.iloc[0]['win_rate'] if len(unfiltered) > 0 else 0,
                filtered.iloc[0]['win_rate'] if len(filtered) > 0 else 0
            ],
            'Range Candles': [
                int(unfiltered.iloc[0]['range_candles']) if len(unfiltered) > 0 else 0,
                int(filtered.iloc[0]['range_candles']) if len(filtered) > 0 else 0
            ]
        })

        comparison.to_csv(self.results_dir / "multi_phase" / "gap_filter_comparison.csv", index=False)

        logging.info(f"\nGap Filter Comparison:")
        logging.info(f"  Unfiltered: {comparison.iloc[0]['Total Trades']} trades, "
                    f"{comparison.iloc[0]['Total P&L']:.2f} pts, "
                    f"Sharpe {comparison.iloc[0]['Sharpe Ratio']:.3f}")
        logging.info(f"  Filtered:   {comparison.iloc[1]['Total Trades']} trades, "
                    f"{comparison.iloc[1]['Total P&L']:.2f} pts, "
                    f"Sharpe {comparison.iloc[1]['Sharpe Ratio']:.3f}")

        if comparison.iloc[1]['Total Trades'] > 0:
            trade_reduction = (1 - comparison.iloc[1]['Total Trades'] / comparison.iloc[0]['Total Trades']) * 100
            pnl_change = comparison.iloc[1]['Total P&L'] - comparison.iloc[0]['Total P&L']
            logging.info(f"  Impact: {trade_reduction:.1f}% fewer trades, {pnl_change:+.2f} pts P&L change")

    # =============================================================================
    # OVERRIDE: BACKTEST WITH GAP FILTERING
    # =============================================================================

    def backtest_single_day(self, day_data: PreprocessedDayData, params: Dict) -> Optional[Dict]:
        """
        Backtest strategy on a single trading day with optional gap filtering

        Args:
            day_data: Preprocessed day data
            params: Strategy parameters (must include gap_filter_enabled)

        Returns:
            Trade dictionary or None if no trade or filtered out
        """
        # Extract parameters
        range_candles = int(params['range_candles'])
        entry_offset = params['entry_offset']
        stop_loss = params['stop_loss']
        risk_reward_ratio = params['risk_reward_ratio']
        gap_filter_enabled = params.get('gap_filter_enabled', True)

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

        # ===================================================================
        # NEW: Apply STRICT gap filtering based on direction
        # ===================================================================
        if gap_filter_enabled and day_data.gap_direction is not None:
            # LONG trades: Only UP or FLAT gaps (reject DOWN)
            if direction == 'LONG':
                if day_data.gap_direction == 'DOWN':
                    return None  # Reject LONG after DOWN gap

            # SHORT trades: Only FLAT gaps (reject UP and DOWN)
            elif direction == 'SHORT':
                if day_data.gap_direction != 'FLAT':
                    return None  # Reject SHORT unless FLAT gap
        # ===================================================================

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
            'gap_filter_enabled': gap_filter_enabled,  # Track filtering status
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

    # =============================================================================
    # MAIN OPTIMIZATION RUNNER
    # =============================================================================

    def run_all_phases(self) -> Dict:
        """
        Run all 2 optimization phases with gap filtering

        Phase 2A: Core parameters + gap filter comparison
        Phase 2B: Trailing stop mechanisms (comprehensive)

        Returns:
            Dictionary with final best parameters
        """
        logging.info("="*80)
        logging.info("STARTING GAP-FILTERED OPENING RANGE OPTIMIZATION")
        logging.info("  LONG trades: UP or FLAT gaps only")
        logging.info("  SHORT trades: FLAT gaps only")
        logging.info("="*80)

        # Phase 2A: Core parameters with gap filtering
        best_core, phase_2a_df = self.phase_2a_core_params()

        # Phase 2B: Trailing stops (FINAL PHASE)
        final_best, phase_2b_df = self.phase_2b_trailing_params(best_core)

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

        # Analyze gap filter impact
        self._analyze_gap_filter_impact(trades_df)

        logging.info("="*80)
        logging.info("GAP-FILTERED OPTIMIZATION COMPLETE")
        logging.info(f"Results saved to: {self.results_dir}")
        logging.info("="*80)

        return final_best

    def _analyze_gap_filter_impact(self, trades_df: pd.DataFrame):
        """Analyze what trades were filtered out and opportunity cost"""
        if trades_df.empty:
            return

        # Direction and gap breakdown
        analysis = trades_df.groupby(['direction', 'gap_direction']).agg({
            'pnl': ['sum', 'mean', 'count']
        }).round(2)

        analysis.to_csv(self.results_dir / "trades" / "gap_filter_impact_analysis.csv")

        logging.info(f"\nGap Filter Impact Analysis:")
        logging.info(f"  Trades by Direction & Gap:")
        for (direction, gap_dir), row in analysis.iterrows():
            logging.info(f"    {direction:5s} + {gap_dir:5s}: {int(row['pnl']['count']):3d} trades, "
                        f"{row['pnl']['sum']:8.2f} pts total, {row['pnl']['mean']:6.2f} pts avg")


if __name__ == "__main__":
    """Test the gap-filtered optimizer with sample data"""
    # Load data
    from ..core.data_processor import OpeningRangeDataProcessor

    processor = OpeningRangeDataProcessor()
    data = processor.load_and_preprocess(sample_months=6)

    # Run optimization
    config = OptimizationConfig(sample_mode=True, sample_months=6)
    optimizer = GapFilteredOptimizer(processor, config)
    best_params = optimizer.run_all_phases()

    print(f"\nFinal best parameters:")
    for key, value in best_params.items():
        print(f"  {key}: {value}")
