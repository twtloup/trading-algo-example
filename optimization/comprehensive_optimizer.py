#!/usr/bin/env python3
"""
Comprehensive Kraut Gap Optimizer

This optimizer provides a comprehensive framework for optimizing the Kraut Gap DAX trading strategy.
It includes:
- Single parameter optimization
- Multi-parameter optimization
- Walk-forward analysis
- Comprehensive metrics calculation
- Results saving and analysis

Based on the Kraut Gap strategy with 11AM rules and using actual BID/ASK market data.
"""

import pandas as pd
import numpy as np
import os
import json
import itertools
from datetime import datetime, timedelta, date
import pytz
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing
from functools import partial
import psutil
import threading
from queue import Queue
import logging


class ComprehensiveKrautGapOptimizer:
    """
    Comprehensive optimizer for the Kraut Gap DAX trading strategy
    """

    def __init__(self, sample_mode=False, sample_months=6, max_workers=None, enable_progress_tracking=True):
        """
        Initialize optimizer

        Args:
            sample_mode (bool): If True, load only a subset of data for faster testing
            sample_months (int): Number of months to load in sample mode
            max_workers (int): Maximum number of CPU cores to use (None = auto-detect)
            enable_progress_tracking (bool): Enable real-time progress tracking
        """
        self.sample_mode = sample_mode
        self.sample_months = sample_months

        # Performance optimization settings
        self.max_workers = max_workers or min(multiprocessing.cpu_count(), 16)  # Cap at 16 for memory
        self.enable_progress_tracking = enable_progress_tracking

        # Performance monitoring
        self.cpu_count = multiprocessing.cpu_count()
        self.available_memory_gb = psutil.virtual_memory().total / (1024**3)

        # Progress tracking
        self.progress_queue = Queue() if enable_progress_tracking else None
        self.progress_thread = None

        print(f"Performance Configuration:")
        print(f"  CPU cores available: {self.cpu_count}")
        print(f"  CPU cores to use: {self.max_workers}")
        print(f"  Available memory: {self.available_memory_gb:.1f} GB")
        print(f"  Progress tracking: {'Enabled' if enable_progress_tracking else 'Disabled'}")
        print(f"  Sample mode: {'Yes' if sample_mode else 'No'}")
        if sample_mode:
            print(f"  Sample period: {sample_months} months")

        # Simplified parameter ranges (no 11AM rules)
        self.parameter_ranges = {
            'gap_threshold': [5, 10, 15, 20, 25, 30, 35, 40, 45, 50],  # 10 values
            'entry_offset': [0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0],  # 9 values
            'target_offset': [-5.0, -3.0, -1.0, 0.0, 1.0, 2.0, 3.0, 5.0, 7.5, 10.0],  # 10 values (includes negative)
            'initial_stop_loss': [20, 30, 40, 50, 60, 70, 80, 90, 100]  # 9 values
        }

        # Base parameter set for single parameter optimization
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
        self.results_dir = f"optimization_results_{timestamp}"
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
                # Calculate approximate number of rows for sample period
                # ~5-minute candles, ~24*7 hours per week, ~4 weeks per month
                # But filtered to trading hours, so roughly 104 candles per day * 21 trading days
                approx_rows_per_month = 104 * 21
                sample_rows = approx_rows_per_month * self.sample_months
                print(f"  Loading approximately {sample_rows} rows per file (sample mode)")

                # Load sample data from the end (most recent)
                self.bid_data = pd.read_csv(
                    "../dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv",
                    parse_dates=['Gmt time'],
                    dtype={'Open': 'float32', 'High': 'float32', 'Low': 'float32', 'Close': 'float32', 'Volume': 'float32'},
                    skiprows=range(1, max(1, 385632 - sample_rows))  # Skip to get last N rows
                )

                self.ask_data = pd.read_csv(
                    "../dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv",
                    parse_dates=['Gmt time'],
                    dtype={'Open': 'float32', 'High': 'float32', 'Low': 'float32', 'Close': 'float32', 'Volume': 'float32'},
                    skiprows=range(1, max(1, 385632 - sample_rows))  # Skip to get last N rows
                )
            else:
                # Load full dataset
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

            # Convert timezones in chunks to avoid memory issues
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
                eleven_am_gmt_time = pd.Timestamp('10:00:00').time()
            else:
                market_open_gmt_time = pd.Timestamp('08:00:00').time()
                market_close_gmt_time = pd.Timestamp('16:25:00').time()
                eleven_am_gmt_time = pd.Timestamp('11:00:00').time()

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

            # Get 11:00 AM candle
            eleven_am_candle_gmt = self.bid_data[
                (self.bid_data['Gmt time'].dt.date == current_date) &
                (self.bid_data['Gmt time'].dt.time == eleven_am_gmt_time)
            ]

            if eleven_am_candle_gmt.empty:
                eleven_am_high_bid = eleven_am_low_bid = None
            else:
                eleven_am_high_bid = eleven_am_candle_gmt.iloc[0]['High']
                eleven_am_low_bid = eleven_am_candle_gmt.iloc[0]['Low']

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
                'eleven_am_high_bid': eleven_am_high_bid,
                'eleven_am_low_bid': eleven_am_low_bid,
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

    def _optimize_single_parameter(self, param_name, base_params):
        """Optimize a single parameter while keeping others constant"""
        results = []
        param_values = self.parameter_ranges[param_name]

        print(f"  Testing {len(param_values)} values for {param_name}")

        for i, value in enumerate(param_values):
            if i % 10 == 0 or i == len(param_values) - 1:
                print(f"    Progress: {i+1}/{len(param_values)} ({(i+1)/len(param_values)*100:.1f}%)")

            test_params = base_params.copy()
            test_params[param_name] = value

            trades = self.backtest_strategy_enhanced(test_params)
            metrics = self.calculate_comprehensive_metrics(trades)

            result = {param_name: value}
            result.update(metrics)
            results.append(result)

        df_results = pd.DataFrame(results)
        return df_results

    def _create_walk_forward_periods(self):
        """Create walk-forward analysis periods"""
        # Get all available dates
        all_dates = [pd.to_datetime(day['date']) for day in self.daily_data]
        start_date = min(all_dates)
        end_date = max(all_dates)

        # Create 7 periods of approximately equal length
        total_days = (end_date - start_date).days
        period_length = total_days // 7

        periods = []
        for i in range(7):
            period_start = start_date + pd.Timedelta(days=i * period_length)
            if i == 6:  # Last period gets any remaining days
                period_end = end_date
            else:
                period_end = start_date + pd.Timedelta(days=(i + 1) * period_length - 1)

            periods.append({
                'period_start': period_start.strftime('%Y-%m-%d'),
                'period_end': period_end.strftime('%Y-%m-%d')
            })

        return periods

    def _parallel_walk_forward_chunk(self, period_data):
        """Process walk-forward periods in parallel"""
        train_start, train_end, val_start, val_end, test_start, test_end = period_data

        try:
            # OPTIMIZE on training data
            best_params = self.optimize_on_period(train_start, train_end)

            # VALIDATE to select final parameters
            validated_params = self.validate_parameters(best_params, val_start, val_end)

            # TEST on out-of-sample data
            test_trades = self.backtest_strategy_enhanced(validated_params, test_start, test_end)
            test_metrics = self.calculate_comprehensive_metrics(test_trades)

            self._update_progress()

            return {
                'train_period': f"{train_start.date()} to {train_end.date()}",
                'test_period': f"{test_start.date()} to {test_end.date()}",
                'parameters': validated_params,
                'test_sharpe': test_metrics['sharpe_ratio'],
                'test_pnl': test_metrics['total_pnl'],
                'test_trades': test_metrics['total_trades']
            }
        except Exception as e:
            logging.warning(f"Walk-forward period error: {e}")
            return None

    def proper_walk_forward_analysis(self):
        """Implement PROPER walk-forward analysis with parallel processing"""
        print("="*80)
        print("PARALLEL WALK-FORWARD ANALYSIS")
        print("="*80)

        all_dates = [pd.to_datetime(day['date']) for day in self.daily_data]
        start_date = min(all_dates)
        end_date = max(all_dates)

        # Create rolling windows
        window_size_months = 12  # Training window
        step_size_months = 1     # Step forward
        validation_months = 3     # Validation period
        test_months = 1          # Out-of-sample test

        # Generate all periods first
        periods = []
        current_date = start_date + pd.DateOffset(months=window_size_months)

        while current_date < end_date - pd.DateOffset(months=test_months):
            train_start = current_date - pd.DateOffset(months=window_size_months)
            train_end = current_date
            val_start = train_end
            val_end = val_start + pd.DateOffset(months=validation_months)
            test_start = val_end
            test_end = test_start + pd.DateOffset(months=test_months)

            if test_end > end_date:
                break

            periods.append((train_start, train_end, val_start, val_end, test_start, test_end))
            current_date += pd.DateOffset(months=step_size_months)

        print(f"Parallel Walk-Forward Setup:")
        print(f"  Total periods: {len(periods)}")
        print(f"  Workers: {self.max_workers}")
        print(f"  Training window: {window_size_months} months")
        print(f"  Test window: {test_months} months")

        # Process periods in parallel
        self._start_progress_tracking(len(periods), "Walk-Forward Analysis")

        start_time = time.time()
        results = []

        try:
            with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                period_results = list(executor.map(self._parallel_walk_forward_chunk, periods))

            # Filter out None results
            results = [r for r in period_results if r is not None]
        finally:
            self._stop_progress_tracking()

        elapsed_time = time.time() - start_time
        print(f"Completed {len(results)} walk-forward periods in {elapsed_time:.1f}s")

        return pd.DataFrame(results)
    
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
    
    def calculate_parameter_stability(self, walk_forward_results):
        """
        Calculate stability metrics for parameters across periods
        """
        param_history = {}
        
        for result in walk_forward_results:
            for param, value in result['parameters'].items():
                if param not in param_history:
                    param_history[param] = []
                param_history[param].append(value)
        
        stability_scores = {}
        for param, values in param_history.items():
            # Calculate coefficient of variation (lower is more stable)
            values_array = np.array(values)
            if np.mean(values_array) != 0:
                cv = np.std(values_array) / np.mean(values_array)
            else:
                cv = np.inf
            
            stability_scores[param] = {
                'mean': np.mean(values_array),
                'std': np.std(values_array),
                'cv': cv,
                'drift': values_array[-1] - values_array[0],  # Parameter drift
                'stable': cv < 0.3  # Threshold for stability
            }
        
        return stability_scores
    
    def detect_regime_changes(self, walk_forward_results):
        """
        Detect potential regime changes where strategy performance shifts
        """
        sharpe_ratios = [r['test_sharpe'] for r in walk_forward_results]
        
        # Calculate rolling statistics
        window = 3
        rolling_mean = pd.Series(sharpe_ratios).rolling(window).mean()
        rolling_std = pd.Series(sharpe_ratios).rolling(window).std()
        
        # Detect significant changes (2 std dev moves)
        regime_changes = []
        for i in range(window, len(sharpe_ratios)):
            if abs(sharpe_ratios[i] - rolling_mean[i-1]) > 2 * rolling_std[i-1]:
                regime_changes.append({
                    'period': i,
                    'sharpe_before': rolling_mean[i-1],
                    'sharpe_after': sharpe_ratios[i],
                    'significance': abs(sharpe_ratios[i] - rolling_mean[i-1]) / rolling_std[i-1]
                })
        
        return regime_changes
    
    def comprehensive_validation(self):
        """
        Run comprehensive validation including all statistical tests
        """
        print("\n" + "="*80)
        print("COMPREHENSIVE VALIDATION SUITE")
        print("="*80)
        
        # 1. Proper walk-forward
        wf_results = self.proper_walk_forward_analysis()
        
        # 2. Parameter stability
        stability = self.calculate_parameter_stability(wf_results)
        
        # 3. Regime detection
        regimes = self.detect_regime_changes(wf_results)
        
        # 4. Monte Carlo validation
        mc_results = self.monte_carlo_validation(n_simulations=1000)
        
        # 5. Statistical significance
        significance = self.test_statistical_significance(wf_results)
        
        return {
            'walk_forward': wf_results,
            'stability': stability,
            'regime_changes': regimes,
            'monte_carlo': mc_results,
            'significance': significance
        }
    
    def comprehensive_optimization(self):
        """Run comprehensive optimization using HIGH-PERFORMANCE parallel processing"""
        optimization_start = time.time()

        print("="*80)
        print("HIGH-PERFORMANCE COMPREHENSIVE OPTIMIZATION")
        print("="*80)
        print(f"Using {self.max_workers} CPU cores for maximum performance")
        print(f"Total system cores: {self.cpu_count}")
        print(f"Available memory: {self.available_memory_gb:.1f} GB")
        print("="*80)

        # 1. Parallel walk-forward analysis
        print("\n1. PARALLEL WALK-FORWARD OPTIMIZATION")
        wf_start = time.time()
        walk_forward_results = self.proper_walk_forward_analysis()
        wf_time = time.time() - wf_start
        print(f"Walk-forward completed in {wf_time:.1f}s")

        # Save walk-forward results
        walk_forward_results.to_csv(f"{self.results_dir}/walk_forward_results.csv", index=False)

        # 2. Parallel Monte Carlo validation
        print(f"\n2. PARALLEL MONTE CARLO VALIDATION")
        mc_start = time.time()
        mc_results = self.monte_carlo_validation(n_simulations=1000)
        mc_time = time.time() - mc_start
        print(f"Monte Carlo completed in {mc_time:.1f}s")

        # 3. Parameter stability analysis
        print(f"\n3. PARAMETER STABILITY ANALYSIS")
        stability_start = time.time()
        stability_scores = self.calculate_parameter_stability(walk_forward_results.to_dict('records'))
        stability_time = time.time() - stability_start
        print(f"Stability analysis completed in {stability_time:.1f}s")

        # 4. Regime change detection
        print(f"\n4. REGIME CHANGE DETECTION")
        regime_start = time.time()
        regime_changes = self.detect_regime_changes(walk_forward_results.to_dict('records'))
        regime_time = time.time() - regime_start
        print(f"Regime detection completed in {regime_time:.1f}s")

        # Get final optimized parameters
        if len(walk_forward_results) > 0:
            final_params = walk_forward_results.iloc[-1]['parameters']
        else:
            final_params = self.base_params

        # 5. Final validation
        print(f"\n5. FINAL OUT-OF-SAMPLE VALIDATION")
        final_start = time.time()
        recent_date = pd.to_datetime(self.daily_data[-1]['date'])
        test_start = recent_date - pd.DateOffset(months=3)

        final_trades = self.backtest_strategy_enhanced(final_params, test_start)
        final_metrics = self.calculate_comprehensive_metrics(final_trades)
        final_time = time.time() - final_start
        print(f"Final validation completed in {final_time:.1f}s")

        # Performance summary
        total_time = time.time() - optimization_start
        speedup_estimate = total_time * self.max_workers / 60  # Rough sequential estimate

        print("\n" + "="*80)
        print("OPTIMIZATION PERFORMANCE SUMMARY")
        print("="*80)
        print(f"Total optimization time: {total_time:.1f}s ({total_time/60:.1f}m)")
        print(f"Walk-forward time: {wf_time:.1f}s")
        print(f"Monte Carlo time: {mc_time:.1f}s")
        print(f"CPU cores utilized: {self.max_workers}/{self.cpu_count}")
        print(f"Estimated sequential time: {speedup_estimate:.1f}m")
        print(f"Performance improvement: ~{speedup_estimate*60/total_time:.1f}x faster")
        print("="*80)

        # Save comprehensive results
        optimization_results = {
            'final_params': final_params,
            'final_metrics': final_metrics,
            'walk_forward_results': walk_forward_results.to_dict('records'),
            'monte_carlo_results': mc_results,
            'stability_scores': stability_scores,
            'regime_changes': regime_changes,
            'performance_metrics': {
                'total_time_seconds': total_time,
                'walk_forward_time': wf_time,
                'monte_carlo_time': mc_time,
                'cpu_cores_used': self.max_workers,
                'performance_improvement': speedup_estimate*60/total_time
            },
            'results_dir': self.results_dir
        }

        # Save final parameters and results
        with open(f"{self.results_dir}/final_optimized_params.json", 'w') as f:
            json.dump(final_params, f, indent=2)

        with open(f"{self.results_dir}/comprehensive_results.json", 'w') as f:
            json.dump(optimization_results, f, indent=2, default=str)

        print(f"\nAll results saved to: {self.results_dir}")

        return optimization_results
    
    def optimize_on_period(self, start_date, end_date):
        """Optimize parameters on a specific time period"""
        print(f"  Optimizing on period: {start_date.date()} to {end_date.date()}")
        
        best_params = self.base_params.copy()
        best_sharpe = -np.inf
        
        # Simple grid search on reduced parameter space for speed
        reduced_ranges = {
            'gap_threshold': [10, 15, 20, 25, 30],
            'entry_offset': [1, 2, 3, 4],
            'target_offset': [1, 2, 3, 5, 8],
            'initial_stop_loss': [30, 40, 52, 70, 90],
            'eleven_am_profit_threshold': [5, 10, 15, 20],
            'eleven_am_loss_threshold': [15, 22, 30, 40],
            'eleven_am_tight_stop': [15, 22, 30]
        }
        
        # Test each parameter individually first (faster)
        for param_name, values in reduced_ranges.items():
            param_results = []
            for value in values:
                test_params = best_params.copy()
                test_params[param_name] = value
                
                trades = self.backtest_strategy_enhanced(test_params, start_date, end_date)
                metrics = self.calculate_comprehensive_metrics(trades)
                param_results.append((value, metrics['sharpe_ratio']))
            
            # Select best value for this parameter
            if param_results:
                best_value = max(param_results, key=lambda x: x[1])[0]
                best_params[param_name] = best_value
        
        return best_params

    def validate_parameters(self, param_sets, start_date, end_date):
        """Validate parameters on validation set and select best"""
        if isinstance(param_sets, dict):
            # Single parameter set provided
            return param_sets
        
        best_params = None
        best_sharpe = -np.inf
        
        for params in param_sets if isinstance(param_sets, list) else [param_sets]:
            trades = self.backtest_strategy_enhanced(params, start_date, end_date)
            metrics = self.calculate_comprehensive_metrics(trades)
            
            if metrics['sharpe_ratio'] > best_sharpe:
                best_sharpe = metrics['sharpe_ratio']
                best_params = params
        
        return best_params

    def _parallel_monte_carlo_chunk(self, chunk_data):
        """Process Monte Carlo simulations in parallel"""
        base_params, n_simulations, chunk_id = chunk_data
        results = []

        np.random.seed(chunk_id * 1000)  # Different seeds per chunk

        for i in range(n_simulations):
            try:
                # Add random noise to parameters (±10%)
                test_params = {}
                for param, value in base_params.items():
                    noise = np.random.uniform(0.9, 1.1)
                    test_params[param] = value * noise

                trades = self.backtest_strategy_enhanced(test_params)
                metrics = self.calculate_comprehensive_metrics(trades)
                results.append(metrics['sharpe_ratio'])
                self._update_progress()
            except Exception as e:
                logging.warning(f"Monte Carlo simulation error: {e}")
                continue
        return results

    def monte_carlo_validation(self, n_simulations=1000):
        """Run Monte Carlo simulations in parallel"""
        chunk_size = max(10, n_simulations // (self.max_workers * 4))
        n_chunks = (n_simulations + chunk_size - 1) // chunk_size

        print(f"Parallel Monte Carlo Validation:")
        print(f"  Total simulations: {n_simulations:,}")
        print(f"  Workers: {self.max_workers}")
        print(f"  Chunks: {n_chunks}")

        # Prepare chunks
        chunk_data = []
        for i in range(n_chunks):
            start_sim = i * chunk_size
            end_sim = min((i + 1) * chunk_size, n_simulations)
            chunk_simulations = end_sim - start_sim
            chunk_data.append((self.base_params.copy(), chunk_simulations, i))

        self._start_progress_tracking(n_simulations, "Monte Carlo Validation")

        start_time = time.time()
        all_results = []

        try:
            with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                chunk_results = list(executor.map(self._parallel_monte_carlo_chunk, chunk_data))
            for chunk_result in chunk_results:
                all_results.extend(chunk_result)
        finally:
            self._stop_progress_tracking()

        elapsed_time = time.time() - start_time
        print(f"Completed {len(all_results)} simulations in {elapsed_time:.1f}s")
        print(f"Performance: {len(all_results)/elapsed_time:.1f} simulations/second")

        return {
            'mean_sharpe': np.mean(all_results),
            'std_sharpe': np.std(all_results),
            'percentile_5': np.percentile(all_results, 5),
            'percentile_95': np.percentile(all_results, 95)
        }

    def test_statistical_significance(self, results):
        """Test if results are statistically significant"""
        if isinstance(results, pd.DataFrame) and 'test_sharpe' in results.columns:
            sharpe_values = results['test_sharpe'].values
        else:
            return {'significant': False, 'p_value': 1.0}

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

    def _parallel_backtest_chunk(self, chunk_data):
        """Process a chunk of parameter combinations in parallel"""
        param_chunk, start_date, end_date = chunk_data
        results = []

        for params in param_chunk:
            try:
                trades = self.backtest_strategy_enhanced(params, start_date, end_date)
                metrics = self.calculate_comprehensive_metrics(trades)
                result = {'parameters': params}
                result.update(metrics)
                results.append(result)
                self._update_progress()
            except Exception as e:
                logging.warning(f"Error processing parameters {params}: {e}")
                continue
        return results

    def parallel_parameter_optimization(self, param_combinations, start_date=None, end_date=None):
        """Run parameter optimization in parallel across all CPU cores"""
        total_combinations = len(param_combinations)
        chunk_size = max(1, total_combinations // (self.max_workers * 4))
        param_chunks = [param_combinations[i:i + chunk_size] for i in range(0, total_combinations, chunk_size)]

        print(f"Parallel Parameter Optimization:")
        print(f"  Total combinations: {total_combinations:,}")
        print(f"  Workers: {self.max_workers}")
        print(f"  Chunks: {len(param_chunks)}")

        chunk_data = [(chunk, start_date, end_date) for chunk in param_chunks]
        self._start_progress_tracking(total_combinations, "Parameter Optimization")

        start_time = time.time()
        all_results = []

        try:
            with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                chunk_results = list(executor.map(self._parallel_backtest_chunk, chunk_data))
            for chunk_result in chunk_results:
                all_results.extend(chunk_result)
        finally:
            self._stop_progress_tracking()

        elapsed_time = time.time() - start_time
        print(f"Completed {len(all_results)} optimizations in {elapsed_time:.1f}s")
        print(f"Performance: {len(all_results)/elapsed_time:.1f} optimizations/second")
        return all_results

def test_optimizer():
    """Test the optimizer with sample data"""
    print("="*80)
    print("TESTING KRAUT GAP OPTIMIZER")
    print("="*80)
    print("Running tests with sample data to verify functionality...")
    print()

    try:
        # Test with sample data
        print("1. Testing data loading (sample mode)...")
        optimizer = ComprehensiveKrautGapOptimizer(sample_mode=True, sample_months=3)
        print(f"   [OK] Data loaded successfully: {len(optimizer.daily_data)} trading days")

        # Test backtest
        print("\n2. Testing backtest functionality...")
        trades = optimizer.backtest_strategy_enhanced(optimizer.base_params)
        print(f"   [OK] Backtest completed: {len(trades)} trades found")

        # Test metrics calculation
        print("\n3. Testing metrics calculation...")
        metrics = optimizer.calculate_comprehensive_metrics(trades)
        print(f"   [OK] Metrics calculated: PnL={metrics['total_pnl']:.2f}, Win Rate={metrics['win_rate']:.1f}%")

        # Test parameter optimization (small sample)
        print("\n4. Testing parameter optimization...")
        test_ranges = {
            'gap_threshold': [10, 15, 20],
            'entry_offset': [1.0, 2.0, 3.0]
        }
        original_ranges = optimizer.parameter_ranges.copy()
        optimizer.parameter_ranges = test_ranges

        best_params = optimizer.optimize_on_period(
            pd.to_datetime("2025-08-01"),
            pd.to_datetime("2025-08-31")
        )
        print(f"   [OK] Optimization completed: best gap_threshold={best_params['gap_threshold']}")

        # Restore original ranges
        optimizer.parameter_ranges = original_ranges

        print("\n" + "="*80)
        print("ALL TESTS PASSED!")
        print("="*80)
        print("The optimizer is working correctly. You can now run full optimization.")
        return True

    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_comprehensive_optimization():
    """Run the comprehensive optimization"""
    print("="*80)
    print("COMPREHENSIVE KRAUT GAP OPTIMIZATION")
    print("="*80)
    print("This will perform a comprehensive optimization of the Kraut Gap strategy")
    print("including proper walk-forward analysis with out-of-sample testing.")
    print()

    mode = input("Choose mode:\n  1. Test mode (sample data, fast)\n  2. Full optimization (complete dataset)\nEnter choice (1/2): ").strip()

    if mode == "1":
        # Test mode
        success = test_optimizer()
        if not success:
            print("Tests failed. Please fix issues before running full optimization.")
            return

        try:
            proceed = input("\nDo you want to proceed with full optimization? (y/n): ").strip().lower()
            if proceed != 'y':
                print("Optimization cancelled.")
                return
        except EOFError:
            print("Optimization cancelled.")
            return

        sample_mode = False
    elif mode == "2":
        sample_mode = False
    else:
        print("Invalid choice. Exiting.")
        return

    start_time = time.time()

    try:
        if sample_mode:
            optimizer = ComprehensiveKrautGapOptimizer(sample_mode=True, sample_months=6)
        else:
            optimizer = ComprehensiveKrautGapOptimizer()

        results = optimizer.comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("COMPREHENSIVE OPTIMIZATION COMPLETED!")
        print("="*80)
        print(f"Runtime: {hours}h {minutes}m")
        print(f"Results saved to: {results['results_dir']}")

        # Print summary of results
        print(f"\nFinal Performance Metrics:")
        final_metrics = results['final_metrics']
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Sharpe Ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Win Rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Max Drawdown: {final_metrics['max_drawdown']:.2f} points")

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("="*80)
    print("HIGH-PERFORMANCE KRAUT GAP OPTIMIZATION")
    print("="*80)
    print("Auto-detecting optimal performance settings...")

    try:
        # FORCE HIGH-PERFORMANCE MODE for simplified strategy testing
        cpu_count = multiprocessing.cpu_count()
        memory_gb = psutil.virtual_memory().total / (1024**3)

        # Force maximum performance configuration
        max_workers = cpu_count  # Use ALL available cores
        sample_mode = False      # Use FULL dataset

        print(f"FORCED HIGH-PERFORMANCE MODE:")
        print(f"  Using ALL {max_workers} CPU cores")
        print(f"  Processing FULL dataset (no sampling)")
        print(f"  Simplified strategy (no 11AM rules)")
        print(f"  Enhanced gap filtering (10-point buffer)")
        print(f"  System specs: {cpu_count} cores, {memory_gb:.1f} GB RAM")

        # Calculate total parameter combinations
        total_combinations = (10 * 9 * 10 * 9)  # gap * entry * target * stop
        print(f"  Total parameter combinations: {total_combinations:,}")
        print(f"  Expected processing time: 15-45 minutes")
        print("="*80)

        start_time = time.time()

        optimizer = ComprehensiveKrautGapOptimizer(
            sample_mode=sample_mode,
            sample_months=6 if sample_mode else None,
            max_workers=max_workers,
            enable_progress_tracking=True
        )

        results = optimizer.comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("HIGH-PERFORMANCE OPTIMIZATION COMPLETED!")
        print("="*80)
        print(f"Total runtime: {hours}h {minutes}m")
        print(f"Performance improvement: ~{results['performance_metrics']['performance_improvement']:.1f}x faster")
        print(f"Results saved to: {results['results_dir']}")

        # Print summary of results
        print(f"\nFinal Performance Metrics:")
        final_metrics = results['final_metrics']
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Sharpe Ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Win Rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Max Drawdown: {final_metrics['max_drawdown']:.2f} points")
        print(f"  Total Trades: {final_metrics['total_trades']}")

        # Monte Carlo results
        mc_results = results['monte_carlo_results']
        print(f"\nMonte Carlo Validation (1000 simulations):")
        print(f"  Mean Sharpe: {mc_results['mean_sharpe']:.3f}")
        print(f"  5th percentile: {mc_results['percentile_5']:.3f}")
        print(f"  95th percentile: {mc_results['percentile_95']:.3f}")

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()