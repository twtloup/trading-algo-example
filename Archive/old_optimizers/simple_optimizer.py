#!/usr/bin/env python3
"""
Simple Single-Threaded Kraut Gap Optimizer

This version avoids Windows multiprocessing issues by running everything sequentially.
It provides the same comprehensive optimization but without parallel processing.
"""

import pandas as pd
import numpy as np
import os
import json
import itertools
from datetime import datetime, timedelta, date
import pytz
import time
import logging

class SimpleKrautGapOptimizer:
    """
    Simple single-threaded optimizer for the Kraut Gap DAX trading strategy
    """

    def __init__(self, sample_mode=False, sample_months=6):
        """
        Initialize optimizer

        Args:
            sample_mode (bool): If True, load only a subset of data for faster testing
            sample_months (int): Number of months to load in sample mode
        """
        self.sample_mode = sample_mode
        self.sample_months = sample_months

        print(f"Simple Optimizer Configuration:")
        print(f"  Single-threaded execution (Windows compatible)")
        print(f"  Sample mode: {'Yes' if sample_mode else 'No'}")
        if sample_mode:
            print(f"  Sample period: {sample_months} months")

        # Simplified parameter ranges
        self.parameter_ranges = {
            'gap_threshold': [5, 10, 15, 20, 25, 30, 35, 40, 45, 50],
            'entry_offset': [0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0],
            'target_offset': [-5.0, -3.0, -1.0, 0.0, 1.0, 2.0, 3.0, 5.0, 7.5, 10.0],
            'initial_stop_loss': [20, 30, 40, 50, 60, 70, 80, 90, 100]
        }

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
        self.results_dir = f"simple_optimization_results_{timestamp}"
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
        """Load and preprocess market data"""
        if self.sample_mode:
            print(f"Loading market data (SAMPLE MODE - {self.sample_months} months)...")
        else:
            print("Loading market data (FULL DATASET)...")

        try:
            # Determine how much data to load
            if self.sample_mode:
                # Calculate approximate number of rows for sample period
                approx_rows_per_month = 104 * 21
                sample_rows = approx_rows_per_month * self.sample_months
                print(f"  Loading approximately {sample_rows} rows per file (sample mode)")

                # Load sample data from the end (most recent)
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

            # Convert to UK timezone
            print("  Converting timezones...")
            uk_tz = pytz.timezone('Europe/London')
            self.bid_data['uk_time'] = self.bid_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
            self.ask_data['uk_time'] = self.ask_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)

            # Extract date/time components
            print("  Extracting date/time components...")
            self.bid_data['date'] = self.bid_data['uk_time'].dt.date
            self.ask_data['date'] = self.ask_data['uk_time'].dt.date
            self.bid_data['time'] = self.bid_data['uk_time'].dt.time
            self.ask_data['time'] = self.ask_data['uk_time'].dt.time
            self.bid_data['weekday'] = self.bid_data['uk_time'].dt.dayofweek
            self.ask_data['weekday'] = self.ask_data['uk_time'].dt.dayofweek

            # Filter trading hours
            print("  Filtering trading hours...")
            trading_start = pd.Timestamp('08:00:00').time()
            trading_end = pd.Timestamp('16:30:00').time()

            bid_mask = (
                (self.bid_data['weekday'] < 5) &
                (self.bid_data['time'] >= trading_start) &
                (self.bid_data['time'] <= trading_end) &
                (~self.bid_data['date'].isin(self.GERMAN_MARKET_HOLIDAYS))
            )
            ask_mask = (
                (self.ask_data['weekday'] < 5) &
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

    def backtest_strategy_enhanced(self, params, start_date=None, end_date=None):
        """Enhanced backtest of the Kraut Gap strategy with configurable parameters"""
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

            # Filter to overnight gaps only
            if day['days_since_prev'] != 1:
                continue

            # Calculate gap using MID prices
            gap = day['market_open_mid'] - day['prev_close_mid']

            # Check gap threshold
            if abs(gap) >= params['gap_threshold']:
                # Enhanced gap closure detection
                gap_near_closure = False

                if gap > 0:  # Gap up
                    if day['first_low_ask'] <= (day['prev_close_mid'] + 10):
                        gap_near_closure = True
                else:  # Gap down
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
        """Execute a SHORT trade based on the gap up scenario"""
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

            # Check if entry is triggered
            if not trade_triggered and candle['data_type'] == 'BID' and candle['Low'] <= entry_trigger:
                trade_triggered = True

            if not trade_triggered:
                continue

            # Check if target is reached
            if candle['data_type'] == 'ASK' and candle['Low'] <= target_exit:
                exit_price = target_exit
                exit_reason = "TARGET"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

            # Check if stop loss is hit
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
        """Execute a LONG trade based on the gap down scenario"""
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

            # Check if entry is triggered
            if not trade_triggered and candle['data_type'] == 'ASK' and candle['High'] >= entry_trigger:
                trade_triggered = True

            if not trade_triggered:
                continue

            # Check if target is reached
            if candle['data_type'] == 'BID' and candle['High'] >= target_exit:
                exit_price = target_exit
                exit_reason = "TARGET"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

            # Check if stop loss is hit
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

    def calculate_realistic_pnl(self, entry_price, exit_price, direction, include_costs=True):
        """Calculate P&L with realistic transaction costs"""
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

    def optimize_parameters_simple(self):
        """Simple parameter optimization using grid search"""
        print("="*80)
        print("SIMPLE PARAMETER OPTIMIZATION")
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

        results = []
        start_time = time.time()

        # Test each combination
        for i, params in enumerate(param_combinations):
            if i % 100 == 0 or i == total_combinations - 1:
                elapsed = time.time() - start_time
                rate = (i + 1) / elapsed if elapsed > 0 else 0
                eta = (total_combinations - i - 1) / rate if rate > 0 else 0
                print(f"  Progress: {i+1:,}/{total_combinations:,} ({(i+1)/total_combinations*100:.1f}%) - "
                      f"Rate: {rate:.1f}/sec - ETA: {eta/60:.1f}min")

            try:
                trades = self.backtest_strategy_enhanced(params)
                metrics = self.calculate_comprehensive_metrics(trades)

                result = {'parameters': params}
                result.update(metrics)
                results.append(result)
            except Exception as e:
                continue

        elapsed_time = time.time() - start_time
        print(f"Optimization completed in {elapsed_time:.1f}s")
        print(f"Performance: {len(results)/elapsed_time:.1f} optimizations/second")

        # Convert to DataFrame and find best results
        df_results = pd.DataFrame(results)

        # Sort by Sharpe ratio
        df_results = df_results.sort_values('sharpe_ratio', ascending=False)

        # Save results
        df_results.to_csv(f"{self.results_dir}/parameter_optimization_results.csv", index=False)

        # Get top 10 results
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

    def walk_forward_analysis(self):
        """Simple walk-forward analysis without multiprocessing"""
        print("\n" + "="*80)
        print("SIMPLE WALK-FORWARD ANALYSIS")
        print("="*80)

        all_dates = [pd.to_datetime(day['date']) for day in self.daily_data]
        start_date = min(all_dates)
        end_date = max(all_dates)

        # Create rolling windows
        window_size_months = 12
        step_size_months = 3
        test_months = 1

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

        print(f"Walk-forward periods: {len(periods)}")

        results = []
        for i, period in enumerate(periods):
            print(f"\nPeriod {i+1}/{len(periods)}: Training {period['train_start'].date()} to {period['train_end'].date()}")

            # Simple optimization on training period - test fewer combinations for speed
            reduced_ranges = {
                'gap_threshold': [10, 15, 20, 25, 30],
                'entry_offset': [1.0, 2.0, 3.0, 4.0],
                'target_offset': [0.0, 1.0, 2.0, 3.0, 5.0],
                'initial_stop_loss': [30, 40, 52, 70, 90]
            }

            best_params = None
            best_sharpe = -np.inf

            # Test reduced combinations
            for gap_threshold in reduced_ranges['gap_threshold']:
                for entry_offset in reduced_ranges['entry_offset']:
                    for target_offset in reduced_ranges['target_offset']:
                        for initial_stop_loss in reduced_ranges['initial_stop_loss']:
                            params = {
                                'gap_threshold': gap_threshold,
                                'entry_offset': entry_offset,
                                'target_offset': target_offset,
                                'initial_stop_loss': initial_stop_loss
                            }

                            try:
                                trades = self.backtest_strategy_enhanced(params, period['train_start'], period['train_end'])
                                metrics = self.calculate_comprehensive_metrics(trades)

                                if metrics['sharpe_ratio'] > best_sharpe:
                                    best_sharpe = metrics['sharpe_ratio']
                                    best_params = params
                            except:
                                continue

            if best_params:
                # Test on out-of-sample period
                test_trades = self.backtest_strategy_enhanced(best_params, period['test_start'], period['test_end'])
                test_metrics = self.calculate_comprehensive_metrics(test_trades)

                results.append({
                    'train_period': f"{period['train_start'].date()} to {period['train_end'].date()}",
                    'test_period': f"{period['test_start'].date()} to {period['test_end'].date()}",
                    'parameters': best_params,
                    'test_sharpe': test_metrics['sharpe_ratio'],
                    'test_pnl': test_metrics['total_pnl'],
                    'test_trades': test_metrics['total_trades']
                })

                print(f"  Best params: {best_params}")
                print(f"  Out-of-sample Sharpe: {test_metrics['sharpe_ratio']:.3f}")

        # Save walk-forward results
        df_wf = pd.DataFrame(results)
        df_wf.to_csv(f"{self.results_dir}/walk_forward_results.csv", index=False)

        return df_wf

    def comprehensive_optimization(self):
        """Run comprehensive optimization without multiprocessing"""
        print("="*80)
        print("SIMPLE COMPREHENSIVE OPTIMIZATION")
        print("="*80)
        print("Single-threaded optimization for Windows compatibility")
        print("="*80)

        start_time = time.time()

        # 1. Parameter optimization
        print("\n1. PARAMETER OPTIMIZATION")
        param_results = self.optimize_parameters_simple()

        # 2. Walk-forward analysis
        print("\n2. WALK-FORWARD ANALYSIS")
        wf_results = self.walk_forward_analysis()

        # 3. Final validation on recent data
        print("\n3. FINAL VALIDATION")
        best_params = param_results.iloc[0]['parameters']

        recent_date = pd.to_datetime(self.daily_data[-1]['date'])
        test_start = recent_date - pd.DateOffset(months=3)

        final_trades = self.backtest_strategy_enhanced(best_params, test_start)
        final_metrics = self.calculate_comprehensive_metrics(final_trades)

        total_time = time.time() - start_time

        print("\n" + "="*80)
        print("OPTIMIZATION COMPLETED")
        print("="*80)
        print(f"Total time: {total_time:.1f}s ({total_time/60:.1f}m)")
        print(f"Results saved to: {self.results_dir}")

        # Print final results
        print(f"\nBest Parameters:")
        for param, value in best_params.items():
            print(f"  {param}: {value}")

        print(f"\nFinal Performance Metrics:")
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Sharpe Ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Win Rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Max Drawdown: {final_metrics['max_drawdown']:.2f} points")
        print(f"  Total Trades: {final_metrics['total_trades']}")

        # Save final results
        optimization_results = {
            'best_params': best_params,
            'final_metrics': final_metrics,
            'parameter_results': param_results.to_dict('records'),
            'walk_forward_results': wf_results.to_dict('records'),
            'optimization_time_seconds': total_time,
            'results_dir': self.results_dir
        }

        with open(f"{self.results_dir}/final_results.json", 'w') as f:
            json.dump(optimization_results, f, indent=2, default=str)

        return optimization_results

def run_simple_optimization():
    """Run the simple optimization"""
    print("="*80)
    print("SIMPLE KRAUT GAP OPTIMIZER")
    print("="*80)
    print("Windows-compatible single-threaded optimization")
    print()

    mode = input("Choose mode:\n  1. Sample mode (recent 6 months, fast)\n  2. Full dataset (complete data)\nEnter choice (1/2): ").strip()

    if mode == "1":
        sample_mode = True
    elif mode == "2":
        sample_mode = False
    else:
        print("Invalid choice. Using sample mode.")
        sample_mode = True

    start_time = time.time()

    try:
        optimizer = SimpleKrautGapOptimizer(sample_mode=sample_mode)
        results = optimizer.comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("OPTIMIZATION SUCCESSFUL!")
        print("="*80)
        print(f"Runtime: {hours}h {minutes}m")
        print(f"Results directory: {results['results_dir']}")

        return results

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    run_simple_optimization()