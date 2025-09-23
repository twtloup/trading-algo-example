#!/usr/bin/env python3
"""
Optimized Real Market Data DAX Trader

High-performance version that loads data once and reuses across all parameters.
Uses ONLY real 5-minute DAX data - NO artificial models.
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
import pickle

# Real market data optimization using actual 5-minute DAX data

def load_and_preprocess_all_data():
    """
    Load and preprocess ALL data once for maximum efficiency
    """
    print("=== OPTIMIZED REAL MARKET DATA TRADER ===")
    print("Loading data once for maximum efficiency...")

    uk_tz = pytz.timezone('Europe/London')

    german_holidays = {
        '2022-01-01', '2022-04-15', '2022-04-18', '2022-05-01', '2022-12-24', '2022-12-25', '2022-12-26', '2022-12-31',
        '2023-01-01', '2023-04-07', '2023-04-10', '2023-05-01', '2023-12-24', '2023-12-25', '2023-12-26', '2023-12-31',
        '2024-01-01', '2024-03-29', '2024-04-01', '2024-05-01', '2024-12-24', '2024-12-25', '2024-12-26', '2024-12-31',
        '2025-01-01', '2025-04-18', '2025-04-21', '2025-05-01', '2025-12-24', '2025-12-25', '2025-12-26', '2025-12-31'
    }

    # Load raw data
    dukas_folder = Path("dukas_copy")
    bid_files = list(dukas_folder.glob("*BID*.csv"))
    ask_files = list(dukas_folder.glob("*ASK*.csv"))

    if not bid_files or not ask_files:
        print("ERROR: No DAX data files found")
        return None, None

    print(f"Loading {bid_files[0]} and {ask_files[0]}...")
    bid_data = pd.read_csv(bid_files[0])
    ask_data = pd.read_csv(ask_files[0])
    print(f"Loaded {len(bid_data):,} BID rows, {len(ask_data):,} ASK rows")

    # Convert to UK time
    bid_data['timestamp'] = pd.to_datetime(bid_data['Gmt time'])
    ask_data['timestamp'] = pd.to_datetime(ask_data['Gmt time'])

    bid_data['uk_time'] = bid_data['timestamp'].dt.tz_localize('UTC').dt.tz_convert(uk_tz)
    ask_data['uk_time'] = ask_data['timestamp'].dt.tz_localize('UTC').dt.tz_convert(uk_tz)

    # Extract time components
    for df in [bid_data, ask_data]:
        df['date'] = df['uk_time'].dt.date
        df['hour'] = df['uk_time'].dt.hour
        df['minute'] = df['uk_time'].dt.minute
        df['weekday'] = df['uk_time'].dt.weekday

    # Get trading dates
    bid_trading_dates = set(bid_data[bid_data['weekday'] < 5]['date'])
    ask_trading_dates = set(ask_data[ask_data['weekday'] < 5]['date'])
    trading_dates = sorted(bid_trading_dates.intersection(ask_trading_dates))

    print(f"Found {len(trading_dates)} trading dates")

    # Process daily gap data
    daily_data = []
    intraday_data = {}  # Store intraday data for each trading date

    for i, current_date in enumerate(trading_dates):
        if i == 0:
            continue

        if str(current_date) in german_holidays:
            continue

        # Find previous trading day
        prev_trading_date = None
        for days_back in range(1, 8):
            candidate_date = current_date - timedelta(days=days_back)
            if (candidate_date.weekday() < 5 and
                str(candidate_date) not in german_holidays and
                candidate_date in trading_dates):
                prev_trading_date = candidate_date
                break

        if prev_trading_date is None:
            continue

        # Get opening and closing data
        current_bid = bid_data[bid_data['date'] == current_date]
        current_ask = ask_data[ask_data['date'] == current_date]
        prev_bid = bid_data[bid_data['date'] == prev_trading_date]
        prev_ask = ask_data[ask_data['date'] == prev_trading_date]

        # Opening (8:00 AM UK)
        opening_bid = current_bid[(current_bid['hour'] == 8) & (current_bid['minute'] == 0)]
        opening_ask = current_ask[(current_ask['hour'] == 8) & (current_ask['minute'] == 0)]

        if len(opening_bid) == 0 or len(opening_ask) == 0:
            opening_bid = current_bid[current_bid['hour'] >= 8].head(1)
            opening_ask = current_ask[current_ask['hour'] >= 8].head(1)

        # Closing (4:30 PM UK previous day)
        closing_bid = prev_bid[(prev_bid['hour'] == 16) & (prev_bid['minute'] >= 25)]
        closing_ask = prev_ask[(prev_ask['hour'] == 16) & (prev_ask['minute'] >= 25)]

        if len(closing_bid) == 0 or len(closing_ask) == 0:
            closing_bid = prev_bid.tail(1)
            closing_ask = prev_ask.tail(1)

        if (len(opening_bid) == 0 or len(opening_ask) == 0 or
            len(closing_bid) == 0 or len(closing_ask) == 0):
            continue

        # Calculate gap
        current_open_mid = (opening_bid.iloc[0]['Open'] + opening_ask.iloc[0]['Open']) / 2
        prev_close_mid = (closing_bid.iloc[0]['Close'] + closing_ask.iloc[0]['Close']) / 2
        gap = current_open_mid - prev_close_mid

        # First candle OHLC
        first_high_ask = opening_ask.iloc[0]['High']
        first_low_ask = opening_ask.iloc[0]['Low']
        first_high_bid = opening_bid.iloc[0]['High']
        first_low_bid = opening_bid.iloc[0]['Low']

        # Store daily data
        daily_record = {
            'date': str(current_date),
            'prev_trading_date': str(prev_trading_date),
            'market_open_mid': current_open_mid,
            'prev_close_mid': prev_close_mid,
            'gap_size': gap,
            'first_high_ask': first_high_ask,
            'first_low_ask': first_low_ask,
            'first_high_bid': first_high_bid,
            'first_low_bid': first_low_bid
        }
        daily_data.append(daily_record)

        # Preprocess intraday data for this date (8:00-16:30 UK)
        day_bid = current_bid[
            ((current_bid['hour'] >= 8) & (current_bid['hour'] < 16)) |
            ((current_bid['hour'] == 16) & (current_bid['minute'] <= 30))
        ].copy().sort_values('uk_time')

        day_ask = current_ask[
            ((current_ask['hour'] >= 8) & (current_ask['hour'] < 16)) |
            ((current_ask['hour'] == 16) & (current_ask['minute'] <= 30))
        ].copy().sort_values('uk_time')

        if len(day_bid) > 0 and len(day_ask) > 0:
            # Store as numpy arrays for speed
            intraday_data[str(current_date)] = {
                'bid_data': day_bid[['uk_time', 'Open', 'High', 'Low', 'Close', 'hour', 'minute']].values,
                'ask_data': day_ask[['uk_time', 'Open', 'High', 'Low', 'Close', 'hour', 'minute']].values
            }

    print(f"Preprocessed {len(daily_data)} trading days with intraday data")

    if daily_data:
        gaps = [abs(d['gap_size']) for d in daily_data]
        print(f"Gap statistics: Mean {np.mean(gaps):.2f}, Gaps >=15: {sum(1 for g in gaps if g >= 15)}")

    return daily_data, intraday_data

def simulate_trade_execution(day_data, intraday_data, parameters):
    """
    Fast trade execution using preprocessed intraday data
    """
    trade_date = day_data['date']
    gap_size = day_data['gap_size']

    # Check gap threshold
    if abs(gap_size) < parameters['gap_threshold']:
        return None

    # Get preprocessed intraday data
    if trade_date not in intraday_data:
        return None

    bid_candles = intraday_data[trade_date]['bid_data']
    ask_candles = intraday_data[trade_date]['ask_data']

    if len(bid_candles) == 0 or len(ask_candles) == 0:
        return None

    # Determine trade direction and levels
    if gap_size > 0:  # Gap up - SHORT
        direction = 'SHORT'
        entry_trigger = day_data['first_low_bid'] - parameters['entry_offset']
        target_exit = day_data['prev_close_mid'] + parameters['target_offset']
        stop_loss = entry_trigger + parameters['initial_stop_loss']
    else:  # Gap down - LONG
        direction = 'LONG'
        entry_trigger = day_data['first_high_ask'] + parameters['entry_offset']
        target_exit = day_data['prev_close_mid'] - parameters['target_offset']
        stop_loss = entry_trigger - parameters['initial_stop_loss']

    # Trade execution variables
    entry_filled = False
    entry_price = None
    exit_price = None
    exit_reason = None
    eleven_am_rule_applied = False
    tight_stop = None

    # Process candles
    min_len = min(len(bid_candles), len(ask_candles))

    for i in range(min_len):
        bid_candle = bid_candles[i]
        ask_candle = ask_candles[i]

        current_hour = int(bid_candle[5])  # hour column
        current_minute = int(bid_candle[6])  # minute column

        # Check for entry
        if not entry_filled:
            if direction == 'SHORT':
                if bid_candle[3] <= entry_trigger <= bid_candle[2]:  # Low <= trigger <= High
                    entry_filled = True
                    entry_price = entry_trigger
                    continue
            else:  # LONG
                if ask_candle[3] <= entry_trigger <= ask_candle[2]:  # Low <= trigger <= High
                    entry_filled = True
                    entry_price = entry_trigger
                    continue

        # If entry filled, check exits
        if entry_filled:
            mid_price = (bid_candle[4] + ask_candle[4]) / 2  # Close prices

            if direction == 'SHORT':
                unrealized_pnl = entry_price - mid_price
            else:
                unrealized_pnl = mid_price - entry_price

            # 11:00 AM rule
            if current_hour == 11 and current_minute == 0 and not eleven_am_rule_applied:
                eleven_am_rule_applied = True
                if unrealized_pnl >= 10:
                    if direction == 'SHORT':
                        tight_stop = entry_price - 10
                    else:
                        tight_stop = entry_price + 10
                elif unrealized_pnl <= -22:
                    # Close immediately
                    if direction == 'SHORT':
                        exit_price = ask_candle[4]  # Close price
                    else:
                        exit_price = bid_candle[4]  # Close price
                    exit_reason = '11AM_LOSS_RULE'
                    break

            # Check tight stop
            if tight_stop is not None:
                if direction == 'SHORT':
                    if ask_candle[2] >= tight_stop:  # High
                        exit_price = tight_stop
                        exit_reason = '11AM_TIGHT_STOP'
                        break
                else:
                    if bid_candle[3] <= tight_stop:  # Low
                        exit_price = tight_stop
                        exit_reason = '11AM_TIGHT_STOP'
                        break

            # Check regular stop
            if direction == 'SHORT':
                if ask_candle[2] >= stop_loss:  # High
                    exit_price = stop_loss
                    exit_reason = 'STOP_LOSS'
                    break
            else:
                if bid_candle[3] <= stop_loss:  # Low
                    exit_price = stop_loss
                    exit_reason = 'STOP_LOSS'
                    break

            # Check target
            if direction == 'SHORT':
                if bid_candle[3] <= target_exit:  # Low
                    exit_price = target_exit
                    exit_reason = 'TARGET_HIT'
                    break
            else:
                if ask_candle[2] >= target_exit:  # High
                    exit_price = target_exit
                    exit_reason = 'TARGET_HIT'
                    break

    # Close at market if still open
    if entry_filled and exit_price is None:
        if direction == 'SHORT':
            exit_price = ask_candles[-1][4]  # Last ask close
        else:
            exit_price = bid_candles[-1][4]  # Last bid close
        exit_reason = 'MARKET_CLOSE'

    # Calculate PnL
    if entry_filled and exit_price is not None:
        if direction == 'SHORT':
            pnl = entry_price - exit_price
        else:
            pnl = exit_price - entry_price

        return {
            'date': day_data['date'],
            'direction': direction,
            'gap_size': gap_size,
            'entry_trigger': entry_trigger,
            'entry_price': entry_price,
            'target_exit': target_exit,
            'stop_loss': stop_loss,
            'exit_price': exit_price,
            'exit_reason': exit_reason,
            'pnl': pnl,
            'eleven_am_applied': eleven_am_rule_applied
        }

    return None

def backtest_parameters_optimized(params_data):
    """
    Optimized parameter backtesting - receives data directly
    """
    params_chunk, daily_data, intraday_data = params_data

    results = []

    for parameters in params_chunk:
        trades = []

        # Run backtest on each trading day
        for day_data in daily_data:
            trade = simulate_trade_execution(day_data, intraday_data, parameters)
            if trade:
                trades.append(trade)

        if len(trades) > 0:
            total_pnl = sum(t['pnl'] for t in trades)
            pnl_series = np.array([t['pnl'] for t in trades])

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

def run_optimized_optimization():
    """
    Run optimized institutional optimization
    """
    print("\n" + "="*60)
    print("OPTIMIZED REAL MARKET DATA OPTIMIZATION")
    print("="*60)

    # Load and preprocess data once
    daily_data, intraday_data = load_and_preprocess_all_data()

    if not daily_data:
        print("ERROR: No data available")
        return

    # Parameter ranges
    parameter_ranges = {
        'gap_threshold': [5, 10, 15, 20, 25, 30, 40, 50],
        'entry_offset': [1, 2, 3, 5, 8, 10],
        'target_offset': [2, 5, 8, 12, 15, 20],
        'initial_stop_loss': [25, 50, 75, 100]
    }

    # Generate parameter combinations
    param_combinations = []
    for gap_threshold in parameter_ranges['gap_threshold']:
        for entry_offset in parameter_ranges['entry_offset']:
            for target_offset in parameter_ranges['target_offset']:
                for initial_stop_loss in parameter_ranges['initial_stop_loss']:
                    param_combinations.append({
                        'gap_threshold': gap_threshold,
                        'entry_offset': entry_offset,
                        'target_offset': target_offset,
                        'initial_stop_loss': initial_stop_loss
                    })

    total_combinations = len(param_combinations)
    cpu_cores = mp.cpu_count()
    print(f"Total combinations: {total_combinations:,}")
    print(f"CPU cores: {cpu_cores}")

    # Split into chunks
    chunk_size = max(1, total_combinations // (cpu_cores * 2))
    param_chunks = [param_combinations[i:i+chunk_size]
                   for i in range(0, total_combinations, chunk_size)]

    print(f"Processing in {len(param_chunks)} chunks")

    # Prepare data for multiprocessing
    chunk_data = [(chunk, daily_data, intraday_data) for chunk in param_chunks]

    # Run optimization
    start_time = time.time()
    print(f"Starting optimization at {datetime.now().strftime('%H:%M:%S')}...")

    all_results = []
    with ProcessPoolExecutor(max_workers=cpu_cores) as executor:
        chunk_results = list(executor.map(backtest_parameters_optimized, chunk_data))

    # Flatten results
    for chunk_result in chunk_results:
        all_results.extend(chunk_result)

    total_time = time.time() - start_time
    print(f"\nOptimization completed in {total_time/60:.1f} minutes")
    print(f"Results: {len(all_results)} valid combinations")

    if all_results:
        # Sort by Sharpe ratio
        sorted_results = sorted(all_results, key=lambda x: x['sharpe_ratio'], reverse=True)
        best_result = sorted_results[0]

        print(f"\nBest result (REAL market data):")
        print(f"  Parameters: {best_result['parameters']}")
        print(f"  Sharpe ratio: {best_result['sharpe_ratio']:.3f}")
        print(f"  Total PnL: {best_result['total_pnl']:.2f}")
        print(f"  Trades: {best_result['num_trades']}")

        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_dir = f"optimized_real_data_results_{timestamp}"
        Path(results_dir).mkdir(exist_ok=True)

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
                    'cpu_cores_used': cpu_cores,
                    'data_source': 'REAL_5MIN_DAX_ONLY_OPTIMIZED'
                }
            }, f, indent=2)

        print(f"\nResults saved to: {results_dir}/")
        return all_results

if __name__ == "__main__":
    run_optimized_optimization()