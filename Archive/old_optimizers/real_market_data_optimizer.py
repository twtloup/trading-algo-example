#!/usr/bin/env python3
"""
Real Market Data DAX Optimizer

Uses ACTUAL 5-minute DAX data to trace trade execution throughout trading days.
NO artificial probability models - only real market movements.
"""

import pandas as pd
import numpy as np
import pytz
from pathlib import Path
from datetime import datetime, timedelta
import time
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import json

class RealMarketDataOptimizer:
    """
    Trade execution using ONLY real 5-minute DAX data from dukas_copy folder
    """

    def __init__(self):
        self.uk_tz = pytz.timezone('Europe/London')

        # German holidays
        self.german_holidays = {
            '2022-01-01', '2022-04-15', '2022-04-18', '2022-05-01', '2022-12-24', '2022-12-25', '2022-12-26', '2022-12-31',
            '2023-01-01', '2023-04-07', '2023-04-10', '2023-05-01', '2023-12-24', '2023-12-25', '2023-12-26', '2023-12-31',
            '2024-01-01', '2024-03-29', '2024-04-01', '2024-05-01', '2024-12-24', '2024-12-25', '2024-12-26', '2024-12-31',
            '2025-01-01', '2025-04-18', '2025-04-21', '2025-05-01', '2025-12-24', '2025-12-25', '2025-12-26', '2025-12-31'
        }

        # Parameter ranges for institutional optimization
        self.parameter_ranges = {
            'gap_threshold': [5, 10, 15, 20, 25, 30, 40, 50],     # 8 values
            'entry_offset': [1, 2, 3, 5, 8, 10],                 # 6 values
            'target_offset': [2, 5, 8, 12, 15, 20],              # 6 values
            'initial_stop_loss': [25, 50, 75, 100]               # 4 values - BIG stops
        }

        self.cpu_cores = mp.cpu_count()
        print(f"Initialized with {self.cpu_cores} CPU cores for parallel processing")

    def load_and_process_real_data(self):
        """
        Load and process real DAX data with corrected gap calculation
        """
        print("=== REAL MARKET DATA OPTIMIZER ===")
        print("Market hours: 8:00 AM - 4:30 PM UK local time")
        print("Using ONLY real 5-minute DAX data - NO artificial models")

        # Load data
        dukas_folder = Path("dukas_copy")
        bid_files = list(dukas_folder.glob("*BID*.csv"))
        ask_files = list(dukas_folder.glob("*ASK*.csv"))

        if not bid_files or not ask_files:
            print("ERROR: No DAX data files found in dukas_copy folder")
            return None, None

        print(f"Loading {bid_files[0]} and {ask_files[0]}...")
        bid_data = pd.read_csv(bid_files[0])
        ask_data = pd.read_csv(ask_files[0])
        print(f"Loaded {len(bid_data):,} BID rows, {len(ask_data):,} ASK rows")

        # Convert to UK time
        bid_data['timestamp'] = pd.to_datetime(bid_data['Gmt time'])
        ask_data['timestamp'] = pd.to_datetime(ask_data['Gmt time'])

        bid_data['uk_time'] = bid_data['timestamp'].dt.tz_localize('UTC').dt.tz_convert(self.uk_tz)
        ask_data['uk_time'] = ask_data['timestamp'].dt.tz_localize('UTC').dt.tz_convert(self.uk_tz)

        # Extract UK time components
        for df in [bid_data, ask_data]:
            df['date'] = df['uk_time'].dt.date
            df['hour'] = df['uk_time'].dt.hour
            df['minute'] = df['uk_time'].dt.minute
            df['weekday'] = df['uk_time'].dt.weekday

        # Get trading dates
        bid_trading_dates = set(bid_data[bid_data['weekday'] < 5]['date'])
        ask_trading_dates = set(ask_data[ask_data['weekday'] < 5]['date'])
        trading_dates = sorted(bid_trading_dates.intersection(ask_trading_dates))

        print(f"Found {len(trading_dates)} potential trading dates")

        # Process daily data with gap calculation
        daily_data = []
        processed = 0

        for i, current_date in enumerate(trading_dates):
            if i == 0:
                continue

            if str(current_date) in self.german_holidays:
                continue

            # Find previous trading day
            prev_trading_date = None
            for days_back in range(1, 8):
                candidate_date = current_date - timedelta(days=days_back)
                candidate_str = str(candidate_date)

                if candidate_date.weekday() >= 5 or candidate_str in self.german_holidays:
                    continue

                if candidate_date in trading_dates:
                    prev_trading_date = candidate_date
                    break

            if prev_trading_date is None:
                continue

            # Market opening: 8:00 AM UK
            current_bid = bid_data[bid_data['date'] == current_date]
            current_ask = ask_data[ask_data['date'] == current_date]

            opening_bid = current_bid[(current_bid['hour'] == 8) & (current_bid['minute'] == 0)]
            opening_ask = current_ask[(current_ask['hour'] == 8) & (current_ask['minute'] == 0)]

            if len(opening_bid) == 0 or len(opening_ask) == 0:
                opening_bid = current_bid[current_bid['hour'] >= 8].head(1)
                opening_ask = current_ask[current_ask['hour'] >= 8].head(1)

            if len(opening_bid) == 0 or len(opening_ask) == 0:
                continue

            # Market closing: 4:30 PM UK (previous day)
            prev_bid = bid_data[bid_data['date'] == prev_trading_date]
            prev_ask = ask_data[ask_data['date'] == prev_trading_date]

            closing_bid = prev_bid[(prev_bid['hour'] == 16) & (prev_bid['minute'] >= 25)]
            closing_ask = prev_ask[(prev_ask['hour'] == 16) & (prev_ask['minute'] >= 25)]

            if len(closing_bid) == 0 or len(closing_ask) == 0:
                closing_bid = prev_bid.tail(1)
                closing_ask = prev_ask.tail(1)

            if len(closing_bid) == 0 or len(closing_ask) == 0:
                continue

            # Gap calculation
            current_open_mid = (opening_bid.iloc[0]['Open'] + opening_ask.iloc[0]['Open']) / 2
            prev_close_mid = (closing_bid.iloc[0]['Close'] + closing_ask.iloc[0]['Close']) / 2
            gap = current_open_mid - prev_close_mid

            # First candle OHLC
            first_high_ask = opening_ask.iloc[0]['High']
            first_low_ask = opening_ask.iloc[0]['Low']
            first_high_bid = opening_bid.iloc[0]['High']
            first_low_bid = opening_bid.iloc[0]['Low']

            daily_record = {
                'date': str(current_date),
                'prev_trading_date': str(prev_trading_date),
                'market_open_mid': current_open_mid,
                'prev_close_mid': prev_close_mid,
                'gap_size': gap,
                'first_high_ask': first_high_ask,
                'first_low_ask': first_low_ask,
                'first_high_bid': first_high_bid,
                'first_low_bid': first_low_bid,
                'days_since_prev': (current_date - prev_trading_date).days
            }

            daily_data.append(daily_record)
            processed += 1

            if processed % 100 == 0:
                print(f"  Processed {processed} trading days...")

        print(f"Processing complete: {len(daily_data)} trading days")

        if daily_data:
            gaps = [abs(d['gap_size']) for d in daily_data]
            print(f"Gap statistics:")
            print(f"  Mean: {np.mean(gaps):.2f} points")
            print(f"  Median: {np.median(gaps):.2f} points")
            print(f"  Max: {np.max(gaps):.2f} points")
            print(f"  Gaps >=15 points: {sum(1 for g in gaps if g >= 15)} days")

        return daily_data, {'bid_data': bid_data, 'ask_data': ask_data}

    def simulate_real_trade_execution(self, day_data, bid_data, ask_data, parameters):
        """
        Execute trade using REAL market data throughout the trading day
        NO artificial probability models - traces actual price movements
        """
        trade_date = pd.to_datetime(day_data['date']).date()
        gap_size = day_data['gap_size']

        # Check gap threshold
        if abs(gap_size) < parameters['gap_threshold']:
            return None

        # Get intraday data for this trading day (8:00 AM - 4:30 PM UK)
        day_bid = bid_data[bid_data['date'] == trade_date]
        day_ask = ask_data[ask_data['date'] == trade_date]

        # Filter to trading hours (8:00-16:30 UK)
        trading_bid = day_bid[
            ((day_bid['hour'] >= 8) & (day_bid['hour'] < 16)) |
            ((day_bid['hour'] == 16) & (day_bid['minute'] <= 30))
        ].copy()

        trading_ask = day_ask[
            ((day_ask['hour'] >= 8) & (day_ask['hour'] < 16)) |
            ((day_ask['hour'] == 16) & (day_ask['minute'] <= 30))
        ].copy()

        if len(trading_bid) == 0 or len(trading_ask) == 0:
            return None

        # Sort by time
        trading_bid = trading_bid.sort_values('uk_time')
        trading_ask = trading_ask.sort_values('uk_time')

        # Determine trade direction based on gap
        if gap_size > 0:  # Gap up
            direction = 'SHORT'
            # Entry: first candle low - entry_offset (sell short)
            entry_trigger = day_data['first_low_bid'] - parameters['entry_offset']
            # Target: previous close + target_offset
            target_exit = day_data['prev_close_mid'] + parameters['target_offset']
            # Stop: entry + stop_loss (upward for short)
            stop_loss = entry_trigger + parameters['initial_stop_loss']
        else:  # Gap down
            direction = 'LONG'
            # Entry: first candle high + entry_offset (buy long)
            entry_trigger = day_data['first_high_ask'] + parameters['entry_offset']
            # Target: previous close - target_offset
            target_exit = day_data['prev_close_mid'] - parameters['target_offset']
            # Stop: entry - stop_loss (downward for long)
            stop_loss = entry_trigger - parameters['initial_stop_loss']

        # Trace execution through real market data
        entry_filled = False
        entry_price = None
        entry_time = None
        exit_price = None
        exit_reason = None
        exit_time = None

        # 11:00 AM rule variables
        eleven_am_rule_applied = False
        tight_stop = None

        # Process each 5-minute candle throughout the day
        for idx, (_, bid_candle) in enumerate(trading_bid.iterrows()):
            if idx >= len(trading_ask):
                break

            ask_candle = trading_ask.iloc[idx]
            candle_time = bid_candle['uk_time']

            # Check for entry if not filled yet
            if not entry_filled:
                if direction == 'SHORT':
                    # Can we sell short at entry_trigger?
                    if bid_candle['Low'] <= entry_trigger <= bid_candle['High']:
                        entry_filled = True
                        entry_price = entry_trigger
                        entry_time = candle_time
                        continue
                else:  # LONG
                    # Can we buy long at entry_trigger?
                    if ask_candle['Low'] <= entry_trigger <= ask_candle['High']:
                        entry_filled = True
                        entry_price = entry_trigger
                        entry_time = candle_time
                        continue

            # If entry filled, check for exit conditions
            if entry_filled:
                current_hour = candle_time.hour
                current_minute = candle_time.minute

                # Calculate current mid price for PnL check
                mid_price = (bid_candle['Close'] + ask_candle['Close']) / 2

                if direction == 'SHORT':
                    unrealized_pnl = entry_price - mid_price
                else:  # LONG
                    unrealized_pnl = mid_price - entry_price

                # 11:00 AM rule (at 11:00 UK time)
                if current_hour == 11 and current_minute == 0 and not eleven_am_rule_applied:
                    eleven_am_rule_applied = True

                    if unrealized_pnl >= 10:  # Profitable
                        if direction == 'SHORT':
                            tight_stop = entry_price - 10  # Tighter stop for short
                        else:  # LONG
                            tight_stop = entry_price + 10  # Tighter stop for long
                    elif unrealized_pnl <= -22:  # Large loss
                        # Close immediately at market
                        if direction == 'SHORT':
                            exit_price = ask_candle['Close']  # Buy to cover
                        else:  # LONG
                            exit_price = bid_candle['Close']  # Sell
                        exit_reason = '11AM_LOSS_RULE'
                        exit_time = candle_time
                        break

                # Check tight stop if applied
                if tight_stop is not None:
                    if direction == 'SHORT':
                        if ask_candle['High'] >= tight_stop:
                            exit_price = tight_stop
                            exit_reason = '11AM_TIGHT_STOP'
                            exit_time = candle_time
                            break
                    else:  # LONG
                        if bid_candle['Low'] <= tight_stop:
                            exit_price = tight_stop
                            exit_reason = '11AM_TIGHT_STOP'
                            exit_time = candle_time
                            break

                # Check regular stop loss
                if direction == 'SHORT':
                    if ask_candle['High'] >= stop_loss:
                        exit_price = stop_loss
                        exit_reason = 'STOP_LOSS'
                        exit_time = candle_time
                        break
                else:  # LONG
                    if bid_candle['Low'] <= stop_loss:
                        exit_price = stop_loss
                        exit_reason = 'STOP_LOSS'
                        exit_time = candle_time
                        break

                # Check target profit
                if direction == 'SHORT':
                    if bid_candle['Low'] <= target_exit:
                        exit_price = target_exit
                        exit_reason = 'TARGET_HIT'
                        exit_time = candle_time
                        break
                else:  # LONG
                    if ask_candle['High'] >= target_exit:
                        exit_price = target_exit
                        exit_reason = 'TARGET_HIT'
                        exit_time = candle_time
                        break

        # If still open at market close, close at market
        if entry_filled and exit_price is None:
            if direction == 'SHORT':
                exit_price = trading_ask.iloc[-1]['Close']  # Buy to cover
            else:  # LONG
                exit_price = trading_bid.iloc[-1]['Close']  # Sell
            exit_reason = 'MARKET_CLOSE'
            exit_time = trading_bid.iloc[-1]['uk_time']

        # Calculate PnL
        if entry_filled and exit_price is not None:
            if direction == 'SHORT':
                pnl = entry_price - exit_price
            else:  # LONG
                pnl = exit_price - entry_price

            return {
                'date': day_data['date'],
                'direction': direction,
                'gap_size': gap_size,
                'entry_trigger': entry_trigger,
                'entry_price': entry_price,
                'entry_time': str(entry_time),
                'target_exit': target_exit,
                'stop_loss': stop_loss,
                'exit_price': exit_price,
                'exit_reason': exit_reason,
                'exit_time': str(exit_time),
                'pnl': pnl,
                'eleven_am_applied': eleven_am_rule_applied,
                'tight_stop_used': tight_stop is not None
            }

        return None

    def backtest_parameters(self, params_chunk):
        """
        Backtest a chunk of parameter combinations using real market data
        """
        daily_data, raw_data = self.load_and_process_real_data()

        if not daily_data:
            return []

        bid_data = raw_data['bid_data']
        ask_data = raw_data['ask_data']

        results = []

        for parameters in params_chunk:
            trades = []

            # Run backtest on each trading day
            for day_data in daily_data:
                trade = self.simulate_real_trade_execution(day_data, bid_data, ask_data, parameters)
                if trade:
                    trades.append(trade)

            if len(trades) > 0:
                total_pnl = sum(t['pnl'] for t in trades)
                pnl_series = np.array([t['pnl'] for t in trades])

                # Calculate Sharpe ratio
                if len(pnl_series) > 1 and np.std(pnl_series) > 0:
                    sharpe_ratio = np.mean(pnl_series) / np.std(pnl_series) * np.sqrt(252)
                else:
                    sharpe_ratio = 0

                results.append({
                    'parameters': parameters,
                    'total_pnl': total_pnl,
                    'num_trades': len(trades),
                    'sharpe_ratio': sharpe_ratio,
                    'trades': trades
                })

        return results

    def run_institutional_optimization(self):
        """
        Run institutional-grade optimization using real market data
        """
        print("\n" + "="*60)
        print("INSTITUTIONAL OPTIMIZATION - REAL MARKET DATA")
        print("Using ONLY 5-minute DAX data from dukas_copy folder")
        print("="*60)

        # Generate all parameter combinations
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
        print(f"\nTotal parameter combinations: {total_combinations:,}")
        print(f"CPU cores available: {self.cpu_cores}")

        # Split into chunks for parallel processing
        chunk_size = max(1, total_combinations // (self.cpu_cores * 4))
        param_chunks = [param_combinations[i:i+chunk_size]
                       for i in range(0, total_combinations, chunk_size)]

        print(f"Processing in {len(param_chunks)} chunks of ~{chunk_size} combinations each")

        # Run parallel optimization
        start_time = time.time()
        print(f"\nStarting real market data optimization at {datetime.now().strftime('%H:%M:%S')}...")

        all_results = []
        with ProcessPoolExecutor(max_workers=self.cpu_cores) as executor:
            chunk_results = list(executor.map(self.backtest_parameters, param_chunks))

        # Flatten results
        for chunk_result in chunk_results:
            all_results.extend(chunk_result)

        total_time = time.time() - start_time
        print(f"\nOptimization completed in {total_time/60:.1f} minutes")
        print(f"Results: {len(all_results)} valid parameter combinations")

        if all_results:
            # Sort by Sharpe ratio
            sorted_results = sorted(all_results, key=lambda x: x['sharpe_ratio'], reverse=True)
            best_result = sorted_results[0]

            print(f"\nBest result (using REAL market data):")
            print(f"  Parameters: {best_result['parameters']}")
            print(f"  Sharpe ratio: {best_result['sharpe_ratio']:.3f}")
            print(f"  Total PnL: {best_result['total_pnl']:.2f}")
            print(f"  Trades: {best_result['num_trades']}")

            # Save results
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            results_dir = f"real_market_data_results_{timestamp}"
            Path(results_dir).mkdir(exist_ok=True)

            # Save best parameters and all results
            with open(f"{results_dir}/best_parameters.json", 'w') as f:
                json.dump({
                    'best_parameters': best_result['parameters'],
                    'performance': {
                        'sharpe_ratio': best_result['sharpe_ratio'],
                        'total_pnl': best_result['total_pnl'],
                        'num_trades': best_result['num_trades']
                    },
                    'optimization_info': {
                        'total_combinations': total_combinations,
                        'total_time_minutes': total_time/60,
                        'cpu_cores_used': self.cpu_cores,
                        'data_source': 'REAL_5MIN_DAX_DATA_ONLY'
                    }
                }, f, indent=2)

            print(f"\nResults saved to: {results_dir}/")
            print("✓ Using REAL market data - NO artificial models")

        return all_results

def main():
    optimizer = RealMarketDataOptimizer()
    results = optimizer.run_institutional_optimization()
    return results

if __name__ == "__main__":
    main()