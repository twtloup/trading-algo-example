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
from typing import Dict, List


class TransactionCostModel:
    def __init__(self):
        # DAX professional trading costs (conservative estimates)
        self.spread_points = 0.8        # Average bid-ask spread
        self.commission_per_trade = 2.0  # Commission per side
        self.slippage_factor = 0.3      # Market impact slippage

    def calculate_realistic_pnl(self, gross_pnl, entry_price, position_size=1):
        """Calculate net PnL including all transaction costs"""
        # Spread cost (pay spread on entry and exit)
        spread_cost = self.spread_points * 2

        # Slippage (proportional to volatility)
        slippage_cost = abs(gross_pnl) * 0.02  # 2% of move as slippage

        # Fixed commission
        commission_cost = self.commission_per_trade * 2  # Entry + exit

        total_costs = spread_cost + slippage_cost + commission_cost
        net_pnl = gross_pnl - total_costs

        return {
            'net_pnl': net_pnl,
            'gross_pnl': gross_pnl,
            'spread_cost': spread_cost,
            'slippage_cost': slippage_cost,
            'commission_cost': commission_cost,
            'total_costs': total_costs
        }


class ComprehensiveKrautGapOptimizer:
    """
    Comprehensive optimizer for the Kraut Gap DAX trading strategy
    """

    def __init__(self):
        # Initialize transaction cost model for professional-grade analysis
        self.transaction_cost_model = TransactionCostModel()

        # Default parameter ranges for optimization
        self.parameter_ranges = {
            'gap_threshold': list(range(5, 41, 2)),  # 5-40 points, step 2
            'entry_offset': [i*0.5 for i in range(1, 21)],  # 0.5-10.0 points
            'target_offset': [i*0.5 for i in range(1, 21)],  # 0.5-10.0 points
            'initial_stop_loss': list(range(15, 101, 3)),  # 15-100 points, step 3
            'eleven_am_profit_threshold': list(range(1, 31, 1)),  # 1-30 points
            'eleven_am_loss_threshold': list(range(5, 101, 3)),  # 5-100 points, step 3
            'eleven_am_tight_stop': list(range(5, 101, 3))  # 5-100 points, step 3
        }

        # Base parameter set for single parameter optimization
        self.base_params = {
            'gap_threshold': 15,
            'entry_offset': 2.0,
            'target_offset': 2.0,
            'initial_stop_loss': 52,
            'eleven_am_profit_threshold': 10,
            'eleven_am_loss_threshold': 22,
            'eleven_am_tight_stop': 22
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

        # Load market data once
        self.bid_data = None
        self.ask_data = None
        self.daily_data = None
        self._load_market_data()

    def _load_market_data(self):
        """Load and preprocess market data"""
        print("Loading market data...")

        try:
            self.bid_data = pd.read_csv("dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv")
            self.ask_data = pd.read_csv("dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv")

            # Parse dates
            self.bid_data['Gmt time'] = pd.to_datetime(self.bid_data['Gmt time'])
            self.ask_data['Gmt time'] = pd.to_datetime(self.ask_data['Gmt time'])

            print(f"Loaded {len(self.bid_data)} BID records and {len(self.ask_data)} ASK records")

            # Convert to UK timezone
            uk_tz = pytz.timezone('Europe/London')
            self.bid_data['uk_time'] = self.bid_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
            self.ask_data['uk_time'] = self.ask_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)

            self.bid_data['date'] = self.bid_data['uk_time'].dt.date
            self.ask_data['date'] = self.ask_data['uk_time'].dt.date
            self.bid_data['time'] = self.bid_data['uk_time'].dt.time
            self.ask_data['time'] = self.ask_data['uk_time'].dt.time
            self.bid_data['weekday'] = self.bid_data['uk_time'].dt.dayofweek
            self.ask_data['weekday'] = self.ask_data['uk_time'].dt.dayofweek

            # Filter out weekends and holidays
            self.bid_data = self.bid_data[self.bid_data['weekday'] < 5]
            self.ask_data = self.ask_data[self.ask_data['weekday'] < 5]
            self.bid_data = self.bid_data[~self.bid_data['date'].isin(self.GERMAN_MARKET_HOLIDAYS)]
            self.ask_data = self.ask_data[~self.ask_data['date'].isin(self.GERMAN_MARKET_HOLIDAYS)]

            # Filter trading hours (08:00-16:30 UK)
            trading_start = pd.Timestamp('08:00:00').time()
            trading_end = pd.Timestamp('16:30:00').time()

            self.bid_data = self.bid_data[(self.bid_data['time'] >= trading_start) & (self.bid_data['time'] <= trading_end)]
            self.ask_data = self.ask_data[(self.ask_data['time'] >= trading_start) & (self.ask_data['time'] <= trading_end)]

            # Prepare daily data
            self._prepare_daily_data()

            print(f"Prepared {len(self.daily_data)} trading days for analysis")

        except Exception as e:
            print(f"Error loading market data: {e}")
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
                # Check if gap has already closed within the first 5-minute candle
                gap_already_closed = False

                if gap > 0:  # Gap up -> Check if SHORT target would have been hit
                    target_level = day['prev_close_mid'] + params['target_offset']
                    if day['first_low_ask'] <= target_level:
                        gap_already_closed = True
                else:  # Gap down -> Check if LONG target would have been hit
                    target_level = day['prev_close_mid'] - params['target_offset']
                    if day['first_high_bid'] >= target_level:
                        gap_already_closed = True

                if gap_already_closed:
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
        initial_stop_loss = entry_trigger + params['initial_stop_loss']

        # Initialize stop loss and 11AM rule tracking
        current_stop_loss = initial_stop_loss
        eleven_am_rule_applied = None
        eleven_am_pnl = None
        eleven_am_new_stop = None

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
            candle_uk_time = candle['uk_time'].time()

            if candle_time < entry_check_time:
                continue

            # Check if entry is triggered (SHORT: BID reaches entry level)
            if not trade_triggered and candle['data_type'] == 'BID' and candle['Low'] <= entry_trigger:
                trade_triggered = True

            # Apply 11:00 AM rules at exactly 11:00 AM UK time
            if (trade_triggered and candle_uk_time == pd.Timestamp('11:00:00').time() and
                eleven_am_rule_applied is None and candle['data_type'] == 'BID'):
                eleven_am_price = candle['Open']
                current_pnl = entry_trigger - eleven_am_price
                eleven_am_pnl = current_pnl

                if day['eleven_am_high_bid'] is not None:
                    if current_pnl <= -params['eleven_am_loss_threshold']:
                        # Rule 5: Loss >= threshold, use 11AM candle high
                        current_stop_loss = day['eleven_am_high_bid']
                        eleven_am_rule_applied = f"Rule 5: Loss >={params['eleven_am_loss_threshold']}pts, SL to 11AM high"
                        eleven_am_new_stop = current_stop_loss
                    elif current_pnl >= params['eleven_am_profit_threshold']:
                        # Rule 2: Profit >= threshold, tighten to 50% of profit
                        current_stop_loss = entry_trigger - (current_pnl * 0.5)
                        eleven_am_rule_applied = f"Rule 2: Profit >={params['eleven_am_profit_threshold']}pts, SL to 50% of profit"
                        eleven_am_new_stop = current_stop_loss
                    elif current_pnl > 0 and current_pnl < params['eleven_am_profit_threshold']:
                        # Rule 3: Small profit, tighten to tight stop
                        current_stop_loss = entry_trigger + params['eleven_am_tight_stop']
                        eleven_am_rule_applied = f"Rule 3: Profit <{params['eleven_am_profit_threshold']}pts, SL to {params['eleven_am_tight_stop']}pts"
                        eleven_am_new_stop = current_stop_loss
                    elif current_pnl <= 0 and current_pnl > -params['eleven_am_loss_threshold']:
                        # Rule 4: Small loss, tighten to tight stop
                        current_stop_loss = entry_trigger + params['eleven_am_tight_stop']
                        eleven_am_rule_applied = f"Rule 4: Loss <{params['eleven_am_loss_threshold']}pts, SL to {params['eleven_am_tight_stop']}pts"
                        eleven_am_new_stop = current_stop_loss

            if not trade_triggered:
                continue

            # Check if target is reached (SHORT: ASK reaches target level)
            if candle['data_type'] == 'ASK' and candle['Low'] <= target_exit:
                exit_price = target_exit
                exit_reason = "TARGET"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

            # Check if stop loss is hit (SHORT: ASK reaches stop level)
            if candle['data_type'] == 'ASK' and candle['High'] >= current_stop_loss:
                exit_price = current_stop_loss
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
            pnl = entry_trigger - exit_price
            gap = day['market_open_mid'] - day['prev_close_mid']

            return {
                'date': day['date'],
                'weekday': day['weekday'],
                'direction': direction,
                'gap': gap,
                'gap_type': "overnight",
                'prev_trading_date': day['prev_trading_date'],
                'prev_close_bid': day['prev_close_bid'],
                'prev_close_ask': day['prev_close_ask'],
                'prev_close_mid': day['prev_close_mid'],
                'current_open_bid': day['market_open_bid'],
                'current_open_ask': day['market_open_ask'],
                'current_open_mid': day['market_open_mid'],
                'first_high_ask': day['first_high_ask'],
                'first_low_bid': day['first_low_bid'],
                'entry_trigger': entry_trigger,
                'target_exit': target_exit,
                'initial_stop_loss': initial_stop_loss,
                'eleven_am_rule': eleven_am_rule_applied if eleven_am_rule_applied else "No 11AM rule",
                'eleven_am_pnl': eleven_am_pnl if eleven_am_pnl is not None else 0,
                'eleven_am_new_stop': eleven_am_new_stop if eleven_am_new_stop is not None else initial_stop_loss,
                'final_stop_loss': current_stop_loss,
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
        initial_stop_loss = entry_trigger - params['initial_stop_loss']

        # Initialize stop loss and 11AM rule tracking
        current_stop_loss = initial_stop_loss
        eleven_am_rule_applied = None
        eleven_am_pnl = None
        eleven_am_new_stop = None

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
            candle_uk_time = candle['uk_time'].time()

            if candle_time < entry_check_time:
                continue

            # Check if entry is triggered (LONG: ASK reaches entry level)
            if not trade_triggered and candle['data_type'] == 'ASK' and candle['High'] >= entry_trigger:
                trade_triggered = True

            # Apply 11:00 AM rules at exactly 11:00 AM UK time
            if (trade_triggered and candle_uk_time == pd.Timestamp('11:00:00').time() and
                eleven_am_rule_applied is None and candle['data_type'] == 'ASK'):
                eleven_am_price = candle['Open']
                current_pnl = eleven_am_price - entry_trigger
                eleven_am_pnl = current_pnl

                if day['eleven_am_low_bid'] is not None:
                    if current_pnl <= -params['eleven_am_loss_threshold']:
                        # Rule 5: Loss >= threshold, use 11AM candle low
                        current_stop_loss = day['eleven_am_low_bid']
                        eleven_am_rule_applied = f"Rule 5: Loss >={params['eleven_am_loss_threshold']}pts, SL to 11AM low"
                        eleven_am_new_stop = current_stop_loss
                    elif current_pnl >= params['eleven_am_profit_threshold']:
                        # Rule 2: Profit >= threshold, tighten to 50% of profit
                        current_stop_loss = entry_trigger + (current_pnl * 0.5)
                        eleven_am_rule_applied = f"Rule 2: Profit >={params['eleven_am_profit_threshold']}pts, SL to 50% of profit"
                        eleven_am_new_stop = current_stop_loss
                    elif current_pnl > 0 and current_pnl < params['eleven_am_profit_threshold']:
                        # Rule 3: Small profit, tighten to tight stop
                        current_stop_loss = entry_trigger - params['eleven_am_tight_stop']
                        eleven_am_rule_applied = f"Rule 3: Profit <{params['eleven_am_profit_threshold']}pts, SL to {params['eleven_am_tight_stop']}pts"
                        eleven_am_new_stop = current_stop_loss
                    elif current_pnl <= 0 and current_pnl > -params['eleven_am_loss_threshold']:
                        # Rule 4: Small loss, tighten to tight stop
                        current_stop_loss = entry_trigger - params['eleven_am_tight_stop']
                        eleven_am_rule_applied = f"Rule 4: Loss <{params['eleven_am_loss_threshold']}pts, SL to {params['eleven_am_tight_stop']}pts"
                        eleven_am_new_stop = current_stop_loss

            if not trade_triggered:
                continue

            # Check if target is reached (LONG: BID reaches target level)
            if candle['data_type'] == 'BID' and candle['High'] >= target_exit:
                exit_price = target_exit
                exit_reason = "TARGET"
                exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                break

            # Check if stop loss is hit (LONG: BID reaches stop level)
            if candle['data_type'] == 'BID' and candle['Low'] <= current_stop_loss:
                exit_price = current_stop_loss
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
            pnl = exit_price - entry_trigger
            gap = day['market_open_mid'] - day['prev_close_mid']

            return {
                'date': day['date'],
                'weekday': day['weekday'],
                'direction': direction,
                'gap': gap,
                'gap_type': "overnight",
                'prev_trading_date': day['prev_trading_date'],
                'prev_close_bid': day['prev_close_bid'],
                'prev_close_ask': day['prev_close_ask'],
                'prev_close_mid': day['prev_close_mid'],
                'current_open_bid': day['market_open_bid'],
                'current_open_ask': day['market_open_ask'],
                'current_open_mid': day['market_open_mid'],
                'first_high_ask': day['first_high_ask'],
                'first_low_bid': day['first_low_bid'],
                'entry_trigger': entry_trigger,
                'target_exit': target_exit,
                'initial_stop_loss': initial_stop_loss,
                'eleven_am_rule': eleven_am_rule_applied if eleven_am_rule_applied else "No 11AM rule",
                'eleven_am_pnl': eleven_am_pnl if eleven_am_pnl is not None else 0,
                'eleven_am_new_stop': eleven_am_new_stop if eleven_am_new_stop is not None else initial_stop_loss,
                'final_stop_loss': current_stop_loss,
                'exit_price': exit_price,
                'exit_time': exit_time,
                'exit_reason': exit_reason,
                'pnl': pnl
            }

        return None

    def calculate_comprehensive_metrics(self, trades_data) -> Dict:
        """
        Calculate professional-grade risk metrics
        """
        # Handle both list and DataFrame inputs
        if isinstance(trades_data, list):
            if len(trades_data) == 0:
                return self._empty_metrics()
            trades_df = pd.DataFrame(trades_data)
        else:
            trades_df = trades_data
            if trades_df.empty:
                return self._empty_metrics()

        # Basic calculations
        total_trades = len(trades_df)
        profitable_trades = len(trades_df[trades_df['pnl'] > 0])
        win_rate = profitable_trades / total_trades if total_trades > 0 else 0

        pnl_series = trades_df['pnl']
        total_pnl = pnl_series.sum()
        avg_trade = pnl_series.mean()

        # Risk metrics with transaction costs
        returns = pnl_series / 1000  # Normalize for risk calculations
        daily_returns = self._convert_to_daily_returns(trades_df)

        # Enhanced Sharpe calculation
        sharpe_ratio = self._calculate_sharpe_ratio(daily_returns)

        # Sortino Ratio (downside deviation)
        downside_returns = daily_returns[daily_returns < 0]
        downside_std = downside_returns.std() if len(downside_returns) > 1 else 0
        sortino_ratio = daily_returns.mean() / downside_std * np.sqrt(252) if downside_std > 0 else 0

        # Calmar Ratio
        max_dd = self._calculate_max_drawdown(trades_df)['max_drawdown_pct']
        calmar_ratio = (total_pnl / abs(max_dd)) if max_dd < 0 else 0

        # Value at Risk (95% and 99%)
        var_95 = np.percentile(pnl_series, 5) if len(pnl_series) > 20 else 0
        var_99 = np.percentile(pnl_series, 1) if len(pnl_series) > 20 else 0

        # Conditional Value at Risk (Expected Shortfall)
        cvar_95 = pnl_series[pnl_series <= var_95].mean() if len(pnl_series[pnl_series <= var_95]) > 0 else 0

        # Maximum Adverse Excursion
        mae = trades_df['max_adverse_excursion'].mean() if 'max_adverse_excursion' in trades_df.columns else 0

        # Profit Factor
        gross_profit = pnl_series[pnl_series > 0].sum()
        gross_loss = abs(pnl_series[pnl_series < 0].sum())
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')

        # Tail Ratio
        avg_win = pnl_series[pnl_series > 0].mean() if profitable_trades > 0 else 0
        avg_loss = pnl_series[pnl_series < 0].mean() if (total_trades - profitable_trades) > 0 else 0
        tail_ratio = abs(avg_win / avg_loss) if avg_loss < 0 else 0

        # Kelly Criterion
        kelly_f = self._calculate_kelly_criterion(trades_df)

        # Exit reason analysis (maintain compatibility)
        exit_counts = trades_df['exit_reason'].value_counts() if 'exit_reason' in trades_df.columns else {}
        target_rate = (exit_counts.get('TARGET', 0) / total_trades) * 100
        stop_rate = (exit_counts.get('STOP', 0) / total_trades) * 100
        eod_rate = (exit_counts.get('EOD', 0) / total_trades) * 100

        # 11AM rule analysis (maintain compatibility)
        eleven_am_applied = len(trades_df[trades_df['eleven_am_rule'] != "No 11AM rule"]) if 'eleven_am_rule' in trades_df.columns else 0
        eleven_am_rate = (eleven_am_applied / total_trades) * 100

        # Return comprehensive metrics
        return {
            'total_trades': total_trades,
            'win_rate': win_rate * 100,  # Convert to percentage
            'total_pnl': total_pnl,
            'avg_trade_pnl': avg_trade,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'calmar_ratio': calmar_ratio,
            'max_drawdown_pct': max_dd,
            'profit_factor': profit_factor,
            'tail_ratio': tail_ratio,
            'var_95': var_95,
            'var_99': var_99,
            'cvar_95': cvar_95,
            'max_adverse_excursion': mae,
            'kelly_fraction': kelly_f,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'volatility_annualized': daily_returns.std() * np.sqrt(252) if len(daily_returns) > 1 else 0,
            # Legacy compatibility fields
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'max_drawdown': abs(max_dd),
            'target_rate': target_rate,
            'stop_rate': stop_rate,
            'eod_rate': eod_rate,
            'eleven_am_rate': eleven_am_rate,
            'avg_pnl_per_trade': avg_trade
        }

    def _empty_metrics(self):
        """Return empty metrics structure"""
        return {
            'total_trades': 0, 'win_rate': 0, 'total_pnl': 0, 'avg_trade_pnl': 0,
            'sharpe_ratio': 0, 'sortino_ratio': 0, 'calmar_ratio': 0, 'max_drawdown_pct': 0,
            'profit_factor': 0, 'tail_ratio': 0, 'var_95': 0, 'var_99': 0, 'cvar_95': 0,
            'max_adverse_excursion': 0, 'kelly_fraction': 0, 'gross_profit': 0, 'gross_loss': 0,
            'volatility_annualized': 0, 'avg_win': 0, 'avg_loss': 0, 'max_drawdown': 0,
            'target_rate': 0, 'stop_rate': 0, 'eod_rate': 0, 'eleven_am_rate': 0, 'avg_pnl_per_trade': 0
        }

    def _convert_to_daily_returns(self, trades_df: pd.DataFrame) -> pd.Series:
        """Convert trade PnL to daily returns time series"""
        if 'date' in trades_df.columns:
            daily_pnl = trades_df.groupby('date')['pnl'].sum()
            return daily_pnl / 1000  # Normalize
        else:
            return trades_df['pnl'] / 1000  # Fallback

    def _calculate_max_drawdown(self, trades_df: pd.DataFrame) -> Dict:
        """Calculate maximum drawdown with detailed analysis"""
        cumulative_pnl = trades_df['pnl'].cumsum()
        running_max = cumulative_pnl.expanding().max()
        drawdown = cumulative_pnl - running_max
        max_drawdown = drawdown.min()

        return {
            'max_drawdown_pct': max_drawdown,
            'drawdown_series': drawdown
        }

    def _calculate_kelly_criterion(self, trades_df: pd.DataFrame) -> float:
        """Calculate optimal Kelly fraction for position sizing"""
        if len(trades_df) < 10:
            return 0

        wins = trades_df[trades_df['pnl'] > 0]['pnl']
        losses = trades_df[trades_df['pnl'] < 0]['pnl']

        if len(wins) == 0 or len(losses) == 0:
            return 0

        p = len(wins) / len(trades_df)  # Win probability
        avg_win = wins.mean()
        avg_loss = abs(losses.mean())

        b = avg_win / avg_loss  # Win/loss ratio

        # Kelly fraction: f = (bp - q) / b
        kelly_f = (b * p - (1 - p)) / b

        return max(0, min(kelly_f, 0.25))  # Cap at 25% for safety

    def _calculate_sharpe_ratio(self, returns: pd.Series) -> float:
        """Calculate annualized Sharpe ratio"""
        if len(returns) == 0 or returns.std() == 0:
            return 0.0
        return (returns.mean() / returns.std()) * np.sqrt(252)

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

    def walk_forward_analysis(self, params):
        """Perform walk-forward analysis using the given parameters"""
        print("Performing walk-forward analysis...")

        periods = self._create_walk_forward_periods()
        results = []

        for i, period in enumerate(periods):
            print(f"  Analyzing period {i+1}/7: {period['period_start']} to {period['period_end']}")

            # Run backtest for this period
            trades = self.backtest_strategy_enhanced(params, period['period_start'], period['period_end'])
            metrics = self.calculate_comprehensive_metrics(trades)

            result = {
                'period_start': period['period_start'],
                'period_end': period['period_end']
            }
            result.update(metrics)
            results.append(result)

        return pd.DataFrame(results)

    def comprehensive_optimization(self):
        """Run the comprehensive optimization process"""
        print("="*80)
        print("COMPREHENSIVE KRAUT GAP OPTIMIZATION")
        print("="*80)

        # Stage 1: Individual parameter optimization
        print("\nSTAGE 1: Individual Parameter Optimization")
        print("-" * 50)

        stage1_results = {}
        optimized_params = self.base_params.copy()

        for param_name in self.parameter_ranges:
            print(f"\nOptimizing {param_name}...")
            results_df = self._optimize_single_parameter(param_name, optimized_params)

            # Save individual parameter results
            results_df.to_csv(f"{self.results_dir}/{param_name}_optimization.csv", index=False)

            # Find best value based on Sharpe ratio
            best_idx = results_df['sharpe_ratio'].idxmax()
            best_value = results_df.loc[best_idx, param_name]
            best_sharpe = results_df.loc[best_idx, 'sharpe_ratio']

            print(f"  Best {param_name}: {best_value} (Sharpe: {best_sharpe:.3f})")

            # Update parameters for next optimization
            optimized_params[param_name] = best_value
            stage1_results[param_name] = results_df

        # Save Stage 1 optimized parameters
        with open(f"{self.results_dir}/stage1_optimized_params.json", 'w') as f:
            json.dump(optimized_params, f, indent=2)

        print(f"\nStage 1 completed. Optimized parameters:")
        for key, value in optimized_params.items():
            print(f"  {key}: {value}")

        # Stage 2: Multi-parameter optimization around Stage 1 results
        print("\nSTAGE 2: Multi-parameter Optimization")
        print("-" * 50)

        # Create focused parameter ranges around Stage 1 results
        core_param_ranges = {}
        eleven_am_param_ranges = {}

        # Core parameters: smaller ranges around optimized values
        for param in ['gap_threshold', 'entry_offset', 'target_offset', 'initial_stop_loss']:
            base_val = optimized_params[param]
            if param == 'gap_threshold':
                core_param_ranges[param] = [max(5, base_val-4), base_val-2, base_val, base_val+2, max(40, base_val+4)]
            elif param in ['entry_offset', 'target_offset']:
                core_param_ranges[param] = [max(0.5, base_val-1.0), max(0.5, base_val-0.5), base_val, base_val+0.5, base_val+1.0]
            else:  # initial_stop_loss
                core_param_ranges[param] = [max(15, base_val-6), max(15, base_val-3), base_val, base_val+3, min(100, base_val+6)]

        # 11AM parameters: focused ranges
        for param in ['eleven_am_profit_threshold', 'eleven_am_loss_threshold', 'eleven_am_tight_stop']:
            base_val = optimized_params[param]
            if param == 'eleven_am_profit_threshold':
                eleven_am_param_ranges[param] = [max(1, base_val-2), max(1, base_val-1), base_val, base_val+1, min(30, base_val+2)]
            else:
                eleven_am_param_ranges[param] = [max(5, base_val-6), max(5, base_val-3), base_val, base_val+3, min(100, base_val+6)]

        # Generate core parameter combinations
        core_combinations = list(itertools.product(*core_param_ranges.values()))
        print(f"Testing {len(core_combinations)} core parameter combinations...")

        core_results = []
        for i, combo in enumerate(core_combinations):
            if i % 1000 == 0 or i == len(core_combinations) - 1:
                print(f"  Progress: {i+1}/{len(core_combinations)} ({(i+1)/len(core_combinations)*100:.1f}%)")

            test_params = optimized_params.copy()
            for j, param in enumerate(core_param_ranges.keys()):
                test_params[param] = combo[j]

            trades = self.backtest_strategy_enhanced(test_params)
            metrics = self.calculate_comprehensive_metrics(trades)

            result = {}
            for param in core_param_ranges.keys():
                result[param] = test_params[param]
            result.update(metrics)
            core_results.append(result)

        # Save core parameter results
        core_df = pd.DataFrame(core_results)
        core_df.to_csv(f"{self.results_dir}/core_params_optimization.csv", index=False)

        # Find best core parameters
        best_core_idx = core_df['sharpe_ratio'].idxmax()
        best_core_params = optimized_params.copy()
        for param in core_param_ranges.keys():
            best_core_params[param] = core_df.loc[best_core_idx, param]

        print(f"Best core parameters found (Sharpe: {core_df.loc[best_core_idx, 'sharpe_ratio']:.3f})")

        # Generate 11AM parameter combinations with best core parameters
        eleven_am_combinations = list(itertools.product(*eleven_am_param_ranges.values()))
        print(f"Testing {len(eleven_am_combinations)} 11AM parameter combinations...")

        eleven_am_results = []
        for i, combo in enumerate(eleven_am_combinations):
            if i % 100 == 0 or i == len(eleven_am_combinations) - 1:
                print(f"  Progress: {i+1}/{len(eleven_am_combinations)} ({(i+1)/len(eleven_am_combinations)*100:.1f}%)")

            test_params = best_core_params.copy()
            for j, param in enumerate(eleven_am_param_ranges.keys()):
                test_params[param] = combo[j]

            trades = self.backtest_strategy_enhanced(test_params)
            metrics = self.calculate_comprehensive_metrics(trades)

            result = {}
            for param in eleven_am_param_ranges.keys():
                result[param] = test_params[param]
            result.update(metrics)
            eleven_am_results.append(result)

        # Save 11AM parameter results
        eleven_am_df = pd.DataFrame(eleven_am_results)
        eleven_am_df.to_csv(f"{self.results_dir}/eleven_am_params_optimization.csv", index=False)

        # Find best overall parameters
        best_eleven_am_idx = eleven_am_df['sharpe_ratio'].idxmax()
        final_params = best_core_params.copy()
        for param in eleven_am_param_ranges.keys():
            final_params[param] = eleven_am_df.loc[best_eleven_am_idx, param]

        print(f"Best 11AM parameters found (Sharpe: {eleven_am_df.loc[best_eleven_am_idx, 'sharpe_ratio']:.3f})")

        # Save final optimized parameters
        with open(f"{self.results_dir}/final_optimized_params.json", 'w') as f:
            json.dump(final_params, f, indent=2)

        # Stage 3: Walk-forward analysis
        print("\nSTAGE 3: Walk-forward Analysis")
        print("-" * 50)

        walk_forward_df = self.walk_forward_analysis(final_params)
        walk_forward_df.to_csv(f"{self.results_dir}/walk_forward_analysis.csv", index=False)

        # Stage 4: Final backtest with optimized parameters
        print("\nSTAGE 4: Final Backtest")
        print("-" * 50)

        final_trades = self.backtest_strategy_enhanced(final_params)
        final_metrics = self.calculate_comprehensive_metrics(final_trades)

        # Save final results
        final_trades_df = pd.DataFrame(final_trades)
        final_trades_df.to_csv(f"{self.results_dir}/final_optimized_trades.csv", index=False)

        final_metrics_df = pd.DataFrame([final_metrics])
        final_metrics_df.to_csv(f"{self.results_dir}/final_performance_metrics.csv", index=False)

        # Print summary
        print(f"\n" + "="*80)
        print("OPTIMIZATION COMPLETED")
        print("="*80)
        print(f"Results saved to: {self.results_dir}")
        print(f"\nFinal optimized parameters:")
        for key, value in final_params.items():
            print(f"  {key}: {value}")

        print(f"\nFinal performance metrics:")
        print(f"  Total trades: {final_metrics['total_trades']}")
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Win rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Sharpe ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Max drawdown: {final_metrics['max_drawdown']:.2f} points")

        return {
            'final_params': final_params,
            'final_metrics': final_metrics,
            'final_trades': final_trades,
            'walk_forward_results': walk_forward_df,
            'results_dir': self.results_dir
        }


def run_comprehensive_optimization():
    """Run the comprehensive optimization"""
    print("="*80)
    print("COMPREHENSIVE KRAUT GAP OPTIMIZATION")
    print("="*80)
    print("This will perform a comprehensive optimization of the Kraut Gap strategy")
    print("including single parameter optimization, multi-parameter optimization,")
    print("and walk-forward analysis.")
    print()

    confirm = input("Run comprehensive optimization? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Optimization cancelled.")
        return

    start_time = time.time()

    try:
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

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_comprehensive_optimization()