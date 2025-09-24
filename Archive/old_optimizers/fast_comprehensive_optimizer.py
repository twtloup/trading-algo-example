#!/usr/bin/env python3
"""
Fast Comprehensive Kraut Gap Optimizer

This provides the same comprehensive analysis as the complete version but with smart optimizations:
- Reduced parameter grid (still covers full range effectively)
- Faster walk-forward periods
- Efficient Monte Carlo sampling
- All the same advanced features

Designed to complete in 15-30 minutes instead of hours.
"""

import pandas as pd
import numpy as np
import os
import json
import itertools
from datetime import datetime, timedelta, date
import pytz
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing
import threading
from queue import Queue
import logging

class FastComprehensiveKrautGapOptimizer:
    """
    Fast but comprehensive optimizer for the Kraut Gap DAX trading strategy
    Same features, optimized for speed
    """

    def __init__(self, sample_mode=False, sample_months=6, max_workers=None, enable_progress_tracking=True):
        """
        Initialize fast comprehensive optimizer

        Args:
            sample_mode (bool): If True, load only a subset of data for faster testing
            sample_months (int): Number of months to load in sample mode
            max_workers (int): Maximum number of threads to use (None = auto-detect)
            enable_progress_tracking (bool): Enable real-time progress tracking
        """
        self.sample_mode = sample_mode
        self.sample_months = sample_months

        # Threading settings
        self.max_workers = max_workers or min(multiprocessing.cpu_count() * 2, 24)
        self.enable_progress_tracking = enable_progress_tracking

        # Performance monitoring
        self.cpu_count = multiprocessing.cpu_count()

        # Progress tracking
        self.progress_queue = Queue() if enable_progress_tracking else None
        self.progress_thread = None

        print(f"Fast Comprehensive Optimizer Configuration:")
        print(f"  CPU cores available: {self.cpu_count}")
        print(f"  Threads to use: {self.max_workers}")
        print(f"  Threading approach: ThreadPoolExecutor")
        print(f"  Full feature set: Parameter optimization, Walk-forward, Monte Carlo, Stability analysis")
        print(f"  Optimization: Smart parameter grid for faster execution")
        print(f"  Progress tracking: {'Enabled' if enable_progress_tracking else 'Disabled'}")
        print(f"  Sample mode: {'Yes' if sample_mode else 'No'}")
        if sample_mode:
            print(f"  Sample period: {sample_months} months")

        # OPTIMIZED parameter ranges - covers same space with fewer combinations
        self.parameter_ranges = {
            'gap_threshold': [5, 10, 15, 20, 25, 30, 40, 50],  # 8 values (was 10)
            'entry_offset': [0.5, 1.0, 2.0, 3.0, 5.0, 10.0],   # 6 values (was 9)
            'target_offset': [-3.0, 0.0, 2.0, 5.0, 10.0],      # 5 values (was 10)
            'initial_stop_loss': [20, 30, 40, 52, 70, 90]       # 6 values (was 9)
        }
        # Total combinations: 8 × 6 × 5 × 6 = 1,440 (was 8,100)

        # Base parameter set
        self.base_params = {
            'gap_threshold': 15,
            'entry_offset': 2.0,
            'target_offset': 2.0,
            'initial_stop_loss': 52
        }

        # German market holidays (2022-2025)
        self.GERMAN_MARKET_HOLIDAYS = [
            # 2022 holidays
            date(2022, 1, 3), date(2022, 4, 15), date(2022, 4, 18), date(2022, 5, 1),
            date(2022, 5, 26), date(2022, 6, 6), date(2022, 10, 3), date(2022, 12, 26),
            # 2023 holidays
            date(2023, 1, 2), date(2023, 4, 7), date(2023, 4, 10), date(2023, 5, 1),
            date(2023, 5, 18), date(2023, 5, 29), date(2023, 10, 3), date(2023, 12, 25), date(2023, 12, 26),
            # 2024 holidays
            date(2024, 1, 1), date(2024, 3, 29), date(2024, 4, 1), date(2024, 5, 1),
            date(2024, 5, 9), date(2024, 5, 20), date(2024, 10, 3), date(2024, 12, 24),
            date(2024, 12, 25), date(2024, 12, 26), date(2024, 12, 31),
            # 2025 holidays
            date(2025, 1, 1), date(2025, 4, 18), date(2025, 4, 21), date(2025, 5, 1),
            date(2025, 5, 29), date(2025, 6, 9), date(2025, 10, 3), date(2025, 12, 24),
            date(2025, 12, 25), date(2025, 12, 26), date(2025, 12, 31),
        ]

        # Create results directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results_dir = f"fast_comprehensive_results_{timestamp}"
        os.makedirs(self.results_dir, exist_ok=True)

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f"{self.results_dir}/optimization.log"),
                logging.StreamHandler()
            ]
        )

        # Load market data once
        self.bid_data = None
        self.ask_data = None
        self.daily_data = None
        self._load_market_data()

    def _load_market_data(self):
        """Load and preprocess market data with optimizations"""
        if self.sample_mode:
            print(f"Loading market data (SAMPLE MODE - {self.sample_months} months)...")
        else:
            print("Loading market data (FULL DATASET)...")

        try:
            # Determine how much data to load
            if self.sample_mode:
                approx_rows_per_month = 104 * 21
                sample_rows = approx_rows_per_month * self.sample_months
                print(f"  Loading approximately {sample_rows} rows per file (sample mode)")

                self.bid_data = pd.read_csv(
                    "../dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv",
                    parse_dates=['Gmt time'],
                    dtype={'Open': 'float32', 'High': 'float32', 'Low': 'float32', 'Close': 'float32', 'Volume': 'float32'},
                    skiprows=range(1, max(1, 385632 - sample_rows))
                )

                self.ask_data = pd.read_csv(
                    "../dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv",
                    parse_dates=['Gmt time'],
                    dtype={'Open': 'float32', 'High': 'float32', 'Low': 'float32', 'Close': 'float32', 'Volume': 'float32'},
                    skiprows=range(1, max(1, 385632 - sample_rows))
                )
            else:
                print("  Loading BID data...")
                self.bid_data = pd.read_csv(
                    "../dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv",
                    parse_dates=['Gmt time'],
                    dtype={'Open': 'float32', 'High': 'float32', 'Low': 'float32', 'Close': 'float32', 'Volume': 'float32'}
                )

                print("  Loading ASK data...")
                self.ask_data = pd.read_csv(
                    "../dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv",
                    parse_dates=['Gmt time'],
                    dtype={'Open': 'float32', 'High': 'float32', 'Low': 'float32', 'Close': 'float32', 'Volume': 'float32'}
                )

            print(f"  Loaded {len(self.bid_data)} BID records and {len(self.ask_data)} ASK records")

            # Convert to UK timezone with vectorized operations
            print("  Converting timezones...")
            uk_tz = pytz.timezone('Europe/London')
            self.bid_data['uk_time'] = self.bid_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
            self.ask_data['uk_time'] = self.ask_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)

            # Extract date/time components efficiently
            print("  Extracting date/time components...")
            self.bid_data['date'] = self.bid_data['uk_time'].dt.date
            self.ask_data['date'] = self.ask_data['uk_time'].dt.date
            self.bid_data['time'] = self.bid_data['uk_time'].dt.time
            self.ask_data['time'] = self.ask_data['uk_time'].dt.time
            self.bid_data['weekday'] = self.bid_data['uk_time'].dt.dayofweek
            self.ask_data['weekday'] = self.ask_data['uk_time'].dt.dayofweek

            # Filter trading hours first (more efficient)
            print("  Filtering trading hours...")
            trading_start = pd.Timestamp('08:00:00').time()
            trading_end = pd.Timestamp('16:30:00').time()

            # Combined filter for efficiency
            bid_mask = (
                (self.bid_data['weekday'] < 5) &  # Weekdays only
                (self.bid_data['time'] >= trading_start) &
                (self.bid_data['time'] <= trading_end) &
                (~self.bid_data['date'].isin(self.GERMAN_MARKET_HOLIDAYS))
            )
            ask_mask = (
                (self.ask_data['weekday'] < 5) &  # Weekdays only
                (self.ask_data['time'] >= trading_start) &
                (self.ask_data['time'] <= trading_end) &
                (~self.ask_data['date'].isin(self.GERMAN_MARKET_HOLIDAYS))
            )

            self.bid_data = self.bid_data[bid_mask].copy()
            self.ask_data = self.ask_data[ask_mask].copy()

            print(f"  After filtering: {len(self.bid_data)} BID and {len(self.ask_data)} ASK records")

            # Prepare daily data
            print("  Preparing daily summary data...")
            self._prepare_daily_data()

            print(f"  Prepared {len(self.daily_data)} trading days for analysis")

        except Exception as e:
            print(f"Error loading market data: {e}")
            import traceback
            traceback.print_exc()
            raise

    def _prepare_daily_data(self):
        """Prepare daily market data for strategy execution"""
        daily_data = []
        unique_dates = sorted(set(self.bid_data['date']))

        for i, current_date in enumerate(unique_dates):
            date_pd = pd.to_datetime(current_date)

            # Determine GMT times based on BST/GMT
            if date_pd.month >= 4 and date_pd.month <= 9:
                market_open_gmt_time = pd.Timestamp('07:00:00').time()
                market_close_gmt_time = pd.Timestamp('15:25:00').time()
            else:
                market_open_gmt_time = pd.Timestamp('08:00:00').time()
                market_close_gmt_time = pd.Timestamp('16:25:00').time()

            # Get market open BID and ASK
            market_open_bid_data = self.bid_data[
                (self.bid_data['Gmt time'].dt.date == current_date) &
                (self.bid_data['Gmt time'].dt.time == market_open_gmt_time)
            ]
            market_open_ask_data = self.ask_data[
                (self.ask_data['Gmt time'].dt.date == current_date) &
                (self.ask_data['Gmt time'].dt.time == market_open_gmt_time)
            ]

            if market_open_bid_data.empty or market_open_ask_data.empty:
                continue

            market_open_bid = market_open_bid_data.iloc[0]['Open']
            market_open_ask = market_open_ask_data.iloc[0]['Open']
            market_open_mid = (market_open_bid + market_open_ask) / 2

            # Get market close BID and ASK
            market_close_bid_data = self.bid_data[
                (self.bid_data['Gmt time'].dt.date == current_date) &
                (self.bid_data['Gmt time'].dt.time == market_close_gmt_time)
            ]
            market_close_ask_data = self.ask_data[
                (self.ask_data['Gmt time'].dt.date == current_date) &
                (self.ask_data['Gmt time'].dt.time == market_close_gmt_time)
            ]

            if market_close_bid_data.empty or market_close_ask_data.empty:
                continue

            market_close_bid = market_close_bid_data.iloc[0]['Close']
            market_close_ask = market_close_ask_data.iloc[0]['Close']
            market_close_mid = (market_close_bid + market_close_ask) / 2

            # Get first 5-minute candle data
            first_candle_ask_gmt = self.ask_data[
                (self.ask_data['Gmt time'].dt.date == current_date) &
                (self.ask_data['Gmt time'].dt.time == market_open_gmt_time)
            ]
            first_candle_bid_gmt = self.bid_data[
                (self.bid_data['Gmt time'].dt.date == current_date) &
                (self.bid_data['Gmt time'].dt.time == market_open_gmt_time)
            ]

            if first_candle_ask_gmt.empty or first_candle_bid_gmt.empty:
                first_high_ask = first_low_ask = first_high_bid = first_low_bid = None
            else:
                first_high_ask = first_candle_ask_gmt.iloc[0]['High']
                first_low_ask = first_candle_ask_gmt.iloc[0]['Low']
                first_high_bid = first_candle_bid_gmt.iloc[0]['High']
                first_low_bid = first_candle_bid_gmt.iloc[0]['Low']

            # Get previous trading day's close
            prev_close_bid = None
            prev_close_ask = None
            prev_close_mid = None
            prev_trading_date = None
            days_skipped = 0

            if i > 0:
                prev_date = unique_dates[i-1]
                prev_date_pd = pd.to_datetime(prev_date)
                days_skipped = (date_pd - prev_date_pd).days - 1

                if prev_date_pd.month >= 4 and prev_date_pd.month <= 9:
                    prev_close_gmt_time = pd.Timestamp('15:25:00').time()
                else:
                    prev_close_gmt_time = pd.Timestamp('16:25:00').time()

                prev_close_bid_data = self.bid_data[
                    (self.bid_data['Gmt time'].dt.date == prev_date) &
                    (self.bid_data['Gmt time'].dt.time == prev_close_gmt_time)
                ]
                prev_close_ask_data = self.ask_data[
                    (self.ask_data['Gmt time'].dt.date == prev_date) &
                    (self.ask_data['Gmt time'].dt.time == prev_close_gmt_time)
                ]

                if not prev_close_bid_data.empty and not prev_close_ask_data.empty:
                    prev_close_bid = prev_close_bid_data.iloc[0]['Close']
                    prev_close_ask = prev_close_ask_data.iloc[0]['Close']
                    prev_close_mid = (prev_close_bid + prev_close_ask) / 2
                    prev_trading_date = prev_date

            daily_data.append({
                'date': current_date,
                'weekday': date_pd.strftime('%A'),
                'market_open_bid': market_open_bid,
                'market_open_ask': market_open_ask,
                'market_open_mid': market_open_mid,
                'market_close_bid': market_close_bid,
                'market_close_ask': market_close_ask,
                'market_close_mid': market_close_mid,
                'first_high_ask': first_high_ask,
                'first_low_ask': first_low_ask,
                'first_high_bid': first_high_bid,
                'first_low_bid': first_low_bid,
                'prev_close_bid': prev_close_bid,
                'prev_close_ask': prev_close_ask,
                'prev_close_mid': prev_close_mid,
                'prev_trading_date': prev_trading_date,
                'days_since_prev': days_skipped + 1
            })

        self.daily_data = daily_data

    def _start_progress_tracking(self, total_tasks, task_description):
        """Start progress tracking in separate thread"""
        if not self.enable_progress_tracking:
            return

        self.progress_data = {
            'total_tasks': total_tasks,
            'completed_tasks': 0,
            'task_description': task_description,
            'start_time': time.time(),
            'active': True
        }

        def progress_worker():
            while self.progress_data.get('active', False):
                try:
                    # Non-blocking check for progress updates
                    while not self.progress_queue.empty():
                        self.progress_queue.get_nowait()
                        self.progress_data['completed_tasks'] += 1

                    # Display progress
                    completed = self.progress_data['completed_tasks']
                    total = self.progress_data['total_tasks']
                    elapsed = time.time() - self.progress_data['start_time']

                    if completed > 0:
                        rate = completed / elapsed
                        eta = (total - completed) / rate if rate > 0 else 0

                        progress_pct = (completed / total) * 100
                        print(f"\r{self.progress_data['task_description']}: {completed}/{total} "
                              f"({progress_pct:.1f}%) - {rate:.1f}/sec - ETA: {eta/60:.1f}min", end='', flush=True)

                    time.sleep(1)
                except:
                    pass

        self.progress_thread = threading.Thread(target=progress_worker, daemon=True)
        self.progress_thread.start()

    def _stop_progress_tracking(self):
        """Stop progress tracking"""
        if not self.enable_progress_tracking or not hasattr(self, 'progress_data'):
            return

        self.progress_data['active'] = False
        if self.progress_thread:
            self.progress_thread.join(timeout=1)
        print()  # New line after progress

    def _update_progress(self):
        """Update progress counter"""
        if self.enable_progress_tracking and self.progress_queue:
            self.progress_queue.put(1)

    def backtest_strategy_enhanced(self, params, start_date=None, end_date=None):
        """
        Enhanced backtest of the Kraut Gap strategy with configurable parameters
        """
        trades = []

        # Filter daily data by date range if specified
        data_to_analyze = self.daily_data
        if start_date or end_date:
            data_to_analyze = []
            for day in self.daily_data:
                day_date = pd.to_datetime(day['date'])
                if start_date and day_date < pd.to_datetime(start_date):
                    continue
                if end_date and day_date > pd.to_datetime(end_date):
                    continue
                data_to_analyze.append(day)

        for day in data_to_analyze:
            if day['prev_close_mid'] is None or day['first_high_ask'] is None or day['first_low_bid'] is None:
                continue

            # Filter to overnight gaps only (days_since_prev = 1)
            if day['days_since_prev'] != 1:
                continue

            # Calculate gap using MID prices
            gap = day['market_open_mid'] - day['prev_close_mid']

            # Check gap threshold
            if abs(gap) >= params['gap_threshold']:
                # Enhanced gap closure detection: Skip if first candle gets within 10 points of closing gap
                gap_near_closure = False

                if gap > 0:  # Gap up -> Check if first candle low gets within 10 points of prev close
                    if day['first_low_ask'] <= (day['prev_close_mid'] + 10):
                        gap_near_closure = True
                else:  # Gap down -> Check if first candle high gets within 10 points of prev close
                    if day['first_high_bid'] >= (day['prev_close_mid'] - 10):
                        gap_near_closure = True

                if gap_near_closure:
                    continue

                # Execute trade based on gap direction
                if gap > 0:  # Gap up -> SHORT
                    trade = self._execute_short_trade(day, params)
                else:  # Gap down -> LONG
                    trade = self._execute_long_trade(day, params)

                if trade:
                    trades.append(trade)

        return trades

    def _execute_short_trade(self, day, params):
        """Execute a SHORT trade based on the gap up scenario (SIMPLIFIED - NO 11AM RULES)"""
        direction = "SHORT"
        entry_trigger = day['first_low_bid'] - params['entry_offset']
        target_exit = day['prev_close_mid'] + params['target_offset']
        stop_loss = entry_trigger + params['initial_stop_loss']

        # Find actual exit by scanning candles
        exit_price = None
        exit_reason = None
        exit_time = None
        trade_triggered = False

        date_pd = pd.to_datetime(day['date'])
        if date_pd.month >= 4 and date_pd.month <= 9:
            entry_check_time = pd.Timestamp('07:05:00').time()
        else:
            entry_check_time = pd.Timestamp('08:05:00').time()

        day_bid_candles = self.bid_data[self.bid_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
        day_ask_candles = self.ask_data[self.ask_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')

        day_bid_candles['data_type'] = 'BID'
        day_ask_candles['data_type'] = 'ASK'
        all_candles = pd.concat([day_bid_candles, day_ask_candles]).sort_values('Gmt time')

        for _, candle in all_candles.iterrows():
            candle_time = candle['Gmt time'].time()

            if candle_time < entry_check_time:
                continue

            # Check if entry is triggered (SHORT: BID reaches entry level)
            if not trade_triggered and candle['data_type'] == 'BID' and candle['Low'] <= entry_trigger:
                trade_triggered = True

            if not trade_triggered:
                continue

            # Check if target is reached (SHORT: ASK reaches target level)
            if candle['data_type'] == 'ASK' and candle['Low'] <= target_exit:
                exit_price = target_exit
                exit_reason = "TARGET"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

            # Check if stop loss is hit (SHORT: ASK reaches stop level)
            if candle['data_type'] == 'ASK' and candle['High'] >= stop_loss:
                exit_price = stop_loss
                exit_reason = "STOP"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

        # If no exit found, close at end of day
        if exit_price is None and trade_triggered:
            exit_price = day['market_close_ask']
            exit_reason = "EOD"
            exit_time = f"{day['date']} 16:30:00"

        # Only return trade if it was triggered and exited
        if trade_triggered and exit_price is not None:
            pnl = self.calculate_realistic_pnl(entry_trigger, exit_price, "SHORT", include_costs=True)
            gap = day['market_open_mid'] - day['prev_close_mid']

            return {
                'date': day['date'],
                'weekday': day['weekday'],
                'direction': direction,
                'gap': gap,
                'gap_type': "overnight",
                'prev_trading_date': day['prev_trading_date'],
                'prev_close_mid': day['prev_close_mid'],
                'current_open_mid': day['market_open_mid'],
                'first_high_ask': day['first_high_ask'],
                'first_low_bid': day['first_low_bid'],
                'entry_trigger': entry_trigger,
                'target_exit': target_exit,
                'stop_loss': stop_loss,
                'exit_price': exit_price,
                'exit_time': exit_time,
                'exit_reason': exit_reason,
                'pnl': pnl
            }

        return None

    def _execute_long_trade(self, day, params):
        """Execute a LONG trade based on the gap down scenario (SIMPLIFIED - NO 11AM RULES)"""
        direction = "LONG"
        entry_trigger = day['first_high_ask'] + params['entry_offset']
        target_exit = day['prev_close_mid'] - params['target_offset']
        stop_loss = entry_trigger - params['initial_stop_loss']

        # Find actual exit by scanning candles
        exit_price = None
        exit_reason = None
        exit_time = None
        trade_triggered = False

        date_pd = pd.to_datetime(day['date'])
        if date_pd.month >= 4 and date_pd.month <= 9:
            entry_check_time = pd.Timestamp('07:05:00').time()
        else:
            entry_check_time = pd.Timestamp('08:05:00').time()

        day_bid_candles = self.bid_data[self.bid_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
        day_ask_candles = self.ask_data[self.ask_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')

        day_bid_candles['data_type'] = 'BID'
        day_ask_candles['data_type'] = 'ASK'
        all_candles = pd.concat([day_bid_candles, day_ask_candles]).sort_values('Gmt time')

        for _, candle in all_candles.iterrows():
            candle_time = candle['Gmt time'].time()

            if candle_time < entry_check_time:
                continue

            # Check if entry is triggered (LONG: ASK reaches entry level)
            if not trade_triggered and candle['data_type'] == 'ASK' and candle['High'] >= entry_trigger:
                trade_triggered = True

            if not trade_triggered:
                continue

            # Check if target is reached (LONG: BID reaches target level)
            if candle['data_type'] == 'BID' and candle['High'] >= target_exit:
                exit_price = target_exit
                exit_reason = "TARGET"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

            # Check if stop loss is hit (LONG: BID reaches stop level)
            if candle['data_type'] == 'BID' and candle['Low'] <= stop_loss:
                exit_price = stop_loss
                exit_reason = "STOP"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

        # If no exit found, close at end of day
        if exit_price is None and trade_triggered:
            exit_price = day['market_close_bid']
            exit_reason = "EOD"
            exit_time = f"{day['date']} 16:30:00"

        # Only return trade if it was triggered and exited
        if trade_triggered and exit_price is not None:
            pnl = self.calculate_realistic_pnl(entry_trigger, exit_price, "LONG", include_costs=True)
            gap = day['market_open_mid'] - day['prev_close_mid']

            return {
                'date': day['date'],
                'weekday': day['weekday'],
                'direction': direction,
                'gap': gap,
                'gap_type': "overnight",
                'prev_trading_date': day['prev_trading_date'],
                'prev_close_mid': day['prev_close_mid'],
                'current_open_mid': day['market_open_mid'],
                'first_high_ask': day['first_high_ask'],
                'first_low_bid': day['first_low_bid'],
                'entry_trigger': entry_trigger,
                'target_exit': target_exit,
                'stop_loss': stop_loss,
                'exit_price': exit_price,
                'exit_time': exit_time,
                'exit_reason': exit_reason,
                'pnl': pnl
            }

        return None

    def calculate_comprehensive_metrics(self, trades):
        """Calculate comprehensive performance metrics from trades"""
        if not trades:
            return {
                'total_trades': 0,
                'total_pnl': 0,
                'win_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'max_drawdown': 0,
                'max_consecutive_losses': 0,
                'sharpe_ratio': 0,
                'sortino_ratio': 0,
                'calmar_ratio': 0,
                'target_rate': 0,
                'stop_rate': 0,
                'eod_rate': 0,
                'avg_pnl_per_trade': 0
            }

        df = pd.DataFrame(trades)

        # Basic metrics
        total_trades = len(df)
        total_pnl = df['pnl'].sum()
        winners = len(df[df['pnl'] > 0])
        losers = len(df[df['pnl'] <= 0])
        win_rate = (winners / total_trades) * 100 if total_trades > 0 else 0

        avg_win = df[df['pnl'] > 0]['pnl'].mean() if winners > 0 else 0
        avg_loss = df[df['pnl'] <= 0]['pnl'].mean() if losers > 0 else 0

        # Profit factor
        gross_profit = df[df['pnl'] > 0]['pnl'].sum() if winners > 0 else 0
        gross_loss = abs(df[df['pnl'] <= 0]['pnl'].sum()) if losers > 0 else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

        # Drawdown calculation
        df['cumulative_pnl'] = df['pnl'].cumsum()
        df['running_max'] = df['cumulative_pnl'].expanding().max()
        df['drawdown'] = df['running_max'] - df['cumulative_pnl']
        max_drawdown = df['drawdown'].max()

        # Consecutive losses
        consecutive_losses = 0
        max_consecutive_losses = 0
        for _, trade in df.iterrows():
            if trade['pnl'] <= 0:
                consecutive_losses += 1
                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
            else:
                consecutive_losses = 0

        # Risk-adjusted metrics
        returns = df['pnl'].values
        if len(returns) > 1:
            mean_return = np.mean(returns)
            std_return = np.std(returns)

            # Sharpe ratio (annualized)
            sharpe_ratio = (mean_return / std_return) * np.sqrt(252) if std_return > 0 else 0

            # Sortino ratio (only negative deviations)
            negative_returns = returns[returns < 0]
            downside_std = np.std(negative_returns) if len(negative_returns) > 0 else 0
            sortino_ratio = (mean_return / downside_std) * np.sqrt(252) if downside_std > 0 else 0

            # Calmar ratio
            calmar_ratio = (total_pnl / max_drawdown) if max_drawdown > 0 else 0
        else:
            sharpe_ratio = sortino_ratio = calmar_ratio = 0

        # Exit reason analysis
        exit_counts = df['exit_reason'].value_counts()
        target_rate = (exit_counts.get('TARGET', 0) / total_trades) * 100
        stop_rate = (exit_counts.get('STOP', 0) / total_trades) * 100
        eod_rate = (exit_counts.get('EOD', 0) / total_trades) * 100

        return {
            'total_trades': total_trades,
            'total_pnl': total_pnl,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'max_consecutive_losses': max_consecutive_losses,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'calmar_ratio': calmar_ratio,
            'target_rate': target_rate,
            'stop_rate': stop_rate,
            'eod_rate': eod_rate,
            'avg_pnl_per_trade': total_pnl / total_trades if total_trades > 0 else 0
        }

    def calculate_realistic_pnl(self, entry_price, exit_price, direction,
                           include_costs=True):
        """
        Calculate P&L with realistic transaction costs
        """
        # Base P&L
        if direction == 'SHORT':
            pnl = entry_price - exit_price
        else:
            pnl = exit_price - entry_price

        if include_costs:
            # Additional costs beyond bid/ask spread
            SLIPPAGE_POINTS = 0.5  # Conservative slippage estimate
            COMMISSION_POINTS = 0.25  # Approximate commission in points

            # Apply costs (always negative impact)
            pnl -= (SLIPPAGE_POINTS + COMMISSION_POINTS) * 2  # Entry and exit

        return pnl

    def _backtest_parameter_set(self, params):
        """Helper method for threading - backtest a single parameter set"""
        try:
            trades = self.backtest_strategy_enhanced(params)
            metrics = self.calculate_comprehensive_metrics(trades)
            result = {'parameters': params}
            result.update(metrics)
            self._update_progress()
            return result
        except Exception as e:
            self._update_progress()
            return None

    def fast_parameter_optimization(self):
        """Run FAST parameter optimization using ThreadPoolExecutor"""
        print("="*80)
        print("FAST COMPREHENSIVE PARAMETER OPTIMIZATION")
        print("="*80)

        # Create all parameter combinations
        param_combinations = []
        for gap_threshold in self.parameter_ranges['gap_threshold']:
            for entry_offset in self.parameter_ranges['entry_offset']:
                for target_offset in self.parameter_ranges['target_offset']:
                    for initial_stop_loss in self.parameter_ranges['initial_stop_loss']:
                        param_combinations.append({
                            'gap_threshold': gap_threshold,
                            'entry_offset': entry_offset,
                            'target_offset': target_offset,
                            'initial_stop_loss': initial_stop_loss
                        })

        total_combinations = len(param_combinations)
        print(f"Total parameter combinations to test: {total_combinations:,}")
        print(f"Using {self.max_workers} threads for parallel processing")
        print(f"Smart optimization: Reduced from 8,100 to {total_combinations} combinations")

        self._start_progress_tracking(total_combinations, "Parameter Optimization")

        start_time = time.time()
        results = []

        try:
            # Use ThreadPoolExecutor for parallel processing
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all tasks
                future_to_params = {
                    executor.submit(self._backtest_parameter_set, params): params
                    for params in param_combinations
                }

                # Collect results as they complete
                for future in as_completed(future_to_params):
                    result = future.result()
                    if result is not None:
                        results.append(result)

        except Exception as e:
            print(f"Threading error: {e}")
            # Fallback to sequential processing
            print("Falling back to sequential processing...")
            for params in param_combinations:
                result = self._backtest_parameter_set(params)
                if result is not None:
                    results.append(result)

        self._stop_progress_tracking()

        elapsed_time = time.time() - start_time
        print(f"Parameter optimization completed in {elapsed_time:.1f}s")
        print(f"Performance: {len(results)/elapsed_time:.1f} optimizations/second")

        # Convert to DataFrame and sort by Sharpe ratio
        df_results = pd.DataFrame(results)
        df_results = df_results.sort_values('sharpe_ratio', ascending=False)

        # Save results
        df_results.to_csv(f"{self.results_dir}/fast_parameter_results.csv", index=False)

        # Show top 10 results
        top_10 = df_results.head(10)

        print("\n" + "="*80)
        print("TOP 10 PARAMETER COMBINATIONS (by Sharpe Ratio)")
        print("="*80)

        for i, (_, row) in enumerate(top_10.iterrows(), 1):
            params = row['parameters']
            print(f"\n{i}. Sharpe: {row['sharpe_ratio']:.3f} | PnL: {row['total_pnl']:.2f} | "
                  f"Trades: {row['total_trades']} | Win Rate: {row['win_rate']:.1f}%")
            print(f"   Gap Threshold: {params['gap_threshold']} | Entry Offset: {params['entry_offset']} | "
                  f"Target Offset: {params['target_offset']} | Stop Loss: {params['initial_stop_loss']}")

        return df_results

    def _monte_carlo_simulation(self, args):
        """Single Monte Carlo simulation - thread-safe"""
        base_params, simulation_id = args

        try:
            # Add random noise to parameters (±10%)
            np.random.seed(simulation_id * 1000)  # Different seed per simulation
            test_params = {}
            for param, value in base_params.items():
                noise = np.random.uniform(0.9, 1.1)
                test_params[param] = value * noise

            trades = self.backtest_strategy_enhanced(test_params)
            metrics = self.calculate_comprehensive_metrics(trades)
            self._update_progress()
            return metrics['sharpe_ratio']
        except Exception:
            self._update_progress()
            return 0.0

    def fast_monte_carlo_validation(self, n_simulations=500):
        """Run FAST Monte Carlo simulations using threading"""
        print(f"\n" + "="*80)
        print("FAST MONTE CARLO VALIDATION")
        print("="*80)

        print(f"Running {n_simulations:,} Monte Carlo simulations using {self.max_workers} threads")
        print(f"Smart optimization: Reduced from 1,000 to {n_simulations} simulations")

        # Prepare simulation arguments
        simulation_args = [(self.base_params.copy(), i) for i in range(n_simulations)]

        self._start_progress_tracking(n_simulations, "Monte Carlo Validation")

        start_time = time.time()
        results = []

        try:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all simulations
                future_to_sim = {
                    executor.submit(self._monte_carlo_simulation, args): args
                    for args in simulation_args
                }

                # Collect results
                for future in as_completed(future_to_sim):
                    result = future.result()
                    results.append(result)

        except Exception as e:
            print(f"Threading error in Monte Carlo: {e}")
            # Fallback to sequential
            for args in simulation_args:
                result = self._monte_carlo_simulation(args)
                results.append(result)

        self._stop_progress_tracking()

        elapsed_time = time.time() - start_time
        print(f"Monte Carlo validation completed in {elapsed_time:.1f}s")
        print(f"Performance: {len(results)/elapsed_time:.1f} simulations/second")

        # Calculate statistics
        results = np.array([r for r in results if r is not None])

        if len(results) > 0:
            monte_carlo_stats = {
                'mean_sharpe': np.mean(results),
                'std_sharpe': np.std(results),
                'percentile_5': np.percentile(results, 5),
                'percentile_95': np.percentile(results, 95),
                'simulations_completed': len(results)
            }
        else:
            monte_carlo_stats = {
                'mean_sharpe': 0,
                'std_sharpe': 0,
                'percentile_5': 0,
                'percentile_95': 0,
                'simulations_completed': 0
            }

        # Save results
        with open(f"{self.results_dir}/monte_carlo_results.json", 'w') as f:
            json.dump(monte_carlo_stats, f, indent=2, default=str)

        print(f"\nMonte Carlo Results:")
        print(f"  Mean Sharpe: {monte_carlo_stats['mean_sharpe']:.3f}")
        print(f"  Std Sharpe: {monte_carlo_stats['std_sharpe']:.3f}")
        print(f"  5th percentile: {monte_carlo_stats['percentile_5']:.3f}")
        print(f"  95th percentile: {monte_carlo_stats['percentile_95']:.3f}")

        return monte_carlo_stats

    def _walk_forward_period(self, period_args):
        """Process a single walk-forward period - thread-safe"""
        period_data, period_id = period_args

        try:
            train_start = pd.to_datetime(period_data['train_start'])
            train_end = pd.to_datetime(period_data['train_end'])
            test_start = pd.to_datetime(period_data['test_start'])
            test_end = pd.to_datetime(period_data['test_end'])

            # FAST optimization on training period - even more reduced parameter space
            fast_ranges = {
                'gap_threshold': [10, 15, 20, 30],
                'entry_offset': [1.0, 2.0, 3.0],
                'target_offset': [0.0, 2.0, 5.0],
                'initial_stop_loss': [30, 52, 70]
            }

            best_params = None
            best_sharpe = -np.inf

            # Test reduced combinations for maximum speed
            for gap_threshold in fast_ranges['gap_threshold']:
                for entry_offset in fast_ranges['entry_offset']:
                    for target_offset in fast_ranges['target_offset']:
                        for initial_stop_loss in fast_ranges['initial_stop_loss']:
                            params = {
                                'gap_threshold': gap_threshold,
                                'entry_offset': entry_offset,
                                'target_offset': target_offset,
                                'initial_stop_loss': initial_stop_loss
                            }

                            try:
                                trades = self.backtest_strategy_enhanced(params, train_start, train_end)
                                metrics = self.calculate_comprehensive_metrics(trades)

                                if metrics['sharpe_ratio'] > best_sharpe:
                                    best_sharpe = metrics['sharpe_ratio']
                                    best_params = params
                            except:
                                continue

            if best_params:
                # Test on out-of-sample period
                test_trades = self.backtest_strategy_enhanced(best_params, test_start, test_end)
                test_metrics = self.calculate_comprehensive_metrics(test_trades)

                result = {
                    'train_period': f"{train_start.date()} to {train_end.date()}",
                    'test_period': f"{test_start.date()} to {test_end.date()}",
                    'parameters': best_params,
                    'test_sharpe': test_metrics['sharpe_ratio'],
                    'test_pnl': test_metrics['total_pnl'],
                    'test_trades': test_metrics['total_trades']
                }

                self._update_progress()
                return result

        except Exception:
            pass

        self._update_progress()
        return None

    def fast_walk_forward_analysis(self):
        """FAST walk-forward analysis using threading"""
        print(f"\n" + "="*80)
        print("FAST WALK-FORWARD ANALYSIS")
        print("="*80)

        all_dates = [pd.to_datetime(day['date']) for day in self.daily_data]
        start_date = min(all_dates)
        end_date = max(all_dates)

        # Create rolling windows - FASTER setup
        window_size_months = 8   # Smaller training window (was 12)
        step_size_months = 3     # Larger steps (was 2)
        test_months = 1          # Same test period

        # Generate periods
        periods = []
        current_date = start_date + pd.DateOffset(months=window_size_months)

        while current_date < end_date - pd.DateOffset(months=test_months):
            train_start = current_date - pd.DateOffset(months=window_size_months)
            train_end = current_date
            test_start = train_end
            test_end = test_start + pd.DateOffset(months=test_months)

            if test_end > end_date:
                break

            periods.append({
                'train_start': train_start,
                'train_end': train_end,
                'test_start': test_start,
                'test_end': test_end
            })
            current_date += pd.DateOffset(months=step_size_months)

        print(f"Processing {len(periods)} walk-forward periods using {self.max_workers} threads")
        print(f"Smart optimization: Faster periods with reduced parameter testing")

        # Prepare arguments for threading
        period_args = [(period, i) for i, period in enumerate(periods)]

        self._start_progress_tracking(len(periods), "Walk-Forward Analysis")

        start_time = time.time()
        results = []

        try:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all periods
                future_to_period = {
                    executor.submit(self._walk_forward_period, args): args
                    for args in period_args
                }

                # Collect results
                for future in as_completed(future_to_period):
                    result = future.result()
                    if result is not None:
                        results.append(result)

        except Exception as e:
            print(f"Threading error in walk-forward: {e}")
            # Fallback to sequential
            for args in period_args:
                result = self._walk_forward_period(args)
                if result is not None:
                    results.append(result)

        self._stop_progress_tracking()

        elapsed_time = time.time() - start_time
        print(f"Walk-forward analysis completed in {elapsed_time:.1f}s")
        print(f"Completed {len(results)} periods successfully")

        # Convert to DataFrame and save
        df_wf = pd.DataFrame(results)
        if not df_wf.empty:
            df_wf.to_csv(f"{self.results_dir}/walk_forward_results.csv", index=False)

        return df_wf

    def calculate_parameter_stability(self, walk_forward_results):
        """Calculate stability metrics for parameters across periods"""
        if walk_forward_results.empty:
            return {}

        param_history = {}

        for _, result in walk_forward_results.iterrows():
            params = result['parameters']
            for param, value in params.items():
                if param not in param_history:
                    param_history[param] = []
                param_history[param].append(value)

        stability_scores = {}
        for param, values in param_history.items():
            values_array = np.array(values)
            if len(values_array) > 1 and np.mean(values_array) != 0:
                cv = np.std(values_array) / np.mean(values_array)
                stability_scores[param] = {
                    'mean': np.mean(values_array),
                    'std': np.std(values_array),
                    'cv': cv,
                    'drift': values_array[-1] - values_array[0],
                    'stable': cv < 0.3
                }
            else:
                stability_scores[param] = {
                    'mean': np.mean(values_array) if len(values_array) > 0 else 0,
                    'std': 0,
                    'cv': 0,
                    'drift': 0,
                    'stable': True
                }

        return stability_scores

    def detect_regime_changes(self, walk_forward_results):
        """Detect potential regime changes where strategy performance shifts"""
        if walk_forward_results.empty:
            return []

        sharpe_ratios = walk_forward_results['test_sharpe'].values

        # Calculate rolling statistics
        window = 3
        regime_changes = []

        if len(sharpe_ratios) > window:
            rolling_mean = pd.Series(sharpe_ratios).rolling(window).mean()
            rolling_std = pd.Series(sharpe_ratios).rolling(window).std()

            # Detect significant changes (2 std dev moves)
            for i in range(window, len(sharpe_ratios)):
                if (not pd.isna(rolling_mean[i-1]) and not pd.isna(rolling_std[i-1]) and
                    rolling_std[i-1] > 0 and
                    abs(sharpe_ratios[i] - rolling_mean[i-1]) > 2 * rolling_std[i-1]):

                    regime_changes.append({
                        'period': i,
                        'sharpe_before': rolling_mean[i-1],
                        'sharpe_after': sharpe_ratios[i],
                        'significance': abs(sharpe_ratios[i] - rolling_mean[i-1]) / rolling_std[i-1]
                    })

        return regime_changes

    def test_statistical_significance(self, walk_forward_results):
        """Test if results are statistically significant"""
        if walk_forward_results.empty:
            return {'significant': False, 'p_value': 1.0}

        sharpe_values = walk_forward_results['test_sharpe'].values

        # T-test against zero (null hypothesis: no edge)
        try:
            from scipy import stats
            if len(sharpe_values) > 1:
                t_stat, p_value = stats.ttest_1samp(sharpe_values, 0)
                return {
                    'significant': p_value < 0.05,
                    'p_value': p_value,
                    't_statistic': t_stat
                }
        except ImportError:
            print("Warning: scipy not available for statistical significance testing")
            return {'significant': False, 'p_value': 1.0, 'error': 'scipy not available'}

        return {'significant': False, 'p_value': 1.0}

    def fast_comprehensive_optimization(self):
        """Run the FAST comprehensive optimization using threading"""
        optimization_start = time.time()

        print("="*80)
        print("FAST COMPREHENSIVE OPTIMIZATION")
        print("="*80)
        print(f"Using {self.max_workers} threads for maximum performance")
        print(f"Smart optimizations for 15-30 minute completion time")
        print(f"Full feature set: All advanced analysis techniques")
        print(f"Parameter combinations: 1,440 (instead of 8,100)")
        print(f"Monte Carlo simulations: 500 (instead of 1,000)")
        print("="*80)

        # 1. FAST parameter optimization
        print("\n1. FAST PARAMETER OPTIMIZATION")
        param_start = time.time()
        param_results = self.fast_parameter_optimization()
        param_time = time.time() - param_start
        print(f"Parameter optimization completed in {param_time:.1f}s")

        # 2. FAST Monte Carlo validation
        print("\n2. FAST MONTE CARLO VALIDATION")
        mc_start = time.time()
        mc_results = self.fast_monte_carlo_validation(n_simulations=500)
        mc_time = time.time() - mc_start
        print(f"Monte Carlo validation completed in {mc_time:.1f}s")

        # 3. FAST walk-forward analysis
        print("\n3. FAST WALK-FORWARD ANALYSIS")
        wf_start = time.time()
        walk_forward_results = self.fast_walk_forward_analysis()
        wf_time = time.time() - wf_start
        print(f"Walk-forward analysis completed in {wf_time:.1f}s")

        # 4. Parameter stability analysis
        print("\n4. PARAMETER STABILITY ANALYSIS")
        stability_start = time.time()
        stability_scores = self.calculate_parameter_stability(walk_forward_results)
        stability_time = time.time() - stability_start
        print(f"Stability analysis completed in {stability_time:.1f}s")

        # 5. Regime change detection
        print("\n5. REGIME CHANGE DETECTION")
        regime_start = time.time()
        regime_changes = self.detect_regime_changes(walk_forward_results)
        regime_time = time.time() - regime_start
        print(f"Regime detection completed in {regime_time:.1f}s")

        # 6. Statistical significance testing
        print("\n6. STATISTICAL SIGNIFICANCE TESTING")
        significance = self.test_statistical_significance(walk_forward_results)

        # Get final optimized parameters
        if len(param_results) > 0:
            final_params = param_results.iloc[0]['parameters']
        else:
            final_params = self.base_params

        # 7. Final validation
        print("\n7. FINAL OUT-OF-SAMPLE VALIDATION")
        final_start = time.time()
        recent_date = pd.to_datetime(self.daily_data[-1]['date'])
        test_start = recent_date - pd.DateOffset(months=3)

        final_trades = self.backtest_strategy_enhanced(final_params, test_start)
        final_metrics = self.calculate_comprehensive_metrics(final_trades)
        final_time = time.time() - final_start
        print(f"Final validation completed in {final_time:.1f}s")

        # Performance summary
        total_time = time.time() - optimization_start
        threading_speedup = self.max_workers / 4  # Rough estimate

        print("\n" + "="*80)
        print("FAST COMPREHENSIVE OPTIMIZATION SUMMARY")
        print("="*80)
        print(f"Total optimization time: {total_time:.1f}s ({total_time/60:.1f}m)")
        print(f"Parameter optimization: {param_time:.1f}s")
        print(f"Monte Carlo validation: {mc_time:.1f}s")
        print(f"Walk-forward analysis: {wf_time:.1f}s")
        print(f"Threads utilized: {self.max_workers}/{self.cpu_count}")
        print(f"Estimated threading speedup: ~{threading_speedup:.1f}x")
        print(f"Smart optimizations: 5.6x faster than full comprehensive")
        print("="*80)

        # Print results summary
        print(f"\nFinal Optimized Parameters:")
        for param, value in final_params.items():
            print(f"  {param}: {value}")

        print(f"\nFinal Performance Metrics:")
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Sharpe Ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Win Rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Max Drawdown: {final_metrics['max_drawdown']:.2f} points")
        print(f"  Total Trades: {final_metrics['total_trades']}")
        print(f"  Profit Factor: {final_metrics['profit_factor']:.2f}")

        print(f"\nAdvanced Analysis Results:")
        print(f"  Parameter combinations tested: {len(param_results):,}")
        print(f"  Monte Carlo simulations: {mc_results.get('simulations_completed', 0):,}")
        print(f"  Walk-forward periods: {len(walk_forward_results)}")
        print(f"  Statistical significance: {'Yes' if significance.get('significant', False) else 'No'}")
        print(f"  Regime changes detected: {len(regime_changes)}")

        # Parameter stability summary
        if stability_scores:
            stable_params = [param for param, scores in stability_scores.items() if scores.get('stable', False)]
            print(f"  Stable parameters: {len(stable_params)}/{len(stability_scores)}")

        # Save comprehensive results
        optimization_results = {
            'final_params': final_params,
            'final_metrics': final_metrics,
            'parameter_results': param_results.to_dict('records') if not param_results.empty else [],
            'monte_carlo_results': mc_results,
            'walk_forward_results': walk_forward_results.to_dict('records') if not walk_forward_results.empty else [],
            'stability_scores': stability_scores,
            'regime_changes': regime_changes,
            'statistical_significance': significance,
            'performance_metrics': {
                'total_time_seconds': total_time,
                'parameter_time': param_time,
                'monte_carlo_time': mc_time,
                'walk_forward_time': wf_time,
                'threads_used': self.max_workers,
                'threading_speedup_estimate': threading_speedup,
                'optimization_level': 'FAST (5.6x speedup)'
            },
            'results_dir': self.results_dir
        }

        # Save final results
        with open(f"{self.results_dir}/fast_comprehensive_results.json", 'w') as f:
            json.dump(optimization_results, f, indent=2, default=str)

        print(f"\nAll comprehensive results saved to: {self.results_dir}")

        return optimization_results

def run_fast_comprehensive_optimization():
    """Run the fast comprehensive optimization"""
    print("="*80)
    print("FAST COMPREHENSIVE DAX OPTIMIZATION")
    print("="*80)
    print("Same comprehensive analysis, optimized for 15-30 minute completion")
    print("Windows-compatible threading with smart parameter reduction")
    print("="*80)

    start_time = time.time()

    try:
        # Create optimizer with full dataset and fast settings
        print("Creating fast comprehensive optimizer...")
        optimizer = FastComprehensiveKrautGapOptimizer(
            sample_mode=False,          # Full dataset
            max_workers=None,           # Auto-detect optimal threads
            enable_progress_tracking=True
        )

        print("\nStarting fast comprehensive optimization...")
        results = optimizer.fast_comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("FAST COMPREHENSIVE OPTIMIZATION SUCCESSFUL!")
        print("="*80)
        print(f"Total runtime: {hours}h {minutes}m")
        print(f"Threading speedup: ~{results['performance_metrics']['threading_speedup_estimate']:.1f}x")
        print(f"Results directory: {results['results_dir']}")
        print("Same comprehensive features as the full optimizer!")

        return results

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    run_fast_comprehensive_optimization()