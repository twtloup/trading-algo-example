#!/usr/bin/env python3
"""
Corrected Gap Analysis Runner

Integrates corrected gap calculation with 500+ parameter optimization
"""

import pandas as pd
import numpy as np
import pytz
from pathlib import Path
from datetime import datetime, timedelta
import time

def load_and_process_corrected_dax_data():
    """
    Load DAX data with CORRECTED gap calculation
    Returns data suitable for rigorous walk-forward optimization
    """
    print("=== CORRECTED DAX GAP ANALYSIS ===")
    print("Fixing critical gap calculation errors...")

    # Load data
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

    # CORRECTED: Use German timezone for DAX market
    german_tz = pytz.timezone('Europe/Berlin')

    # Convert timestamps
    bid_data['timestamp'] = pd.to_datetime(bid_data['Gmt time'])
    ask_data['timestamp'] = pd.to_datetime(ask_data['Gmt time'])

    # Convert to German time (CET/CEST)
    bid_data['german_time'] = bid_data['timestamp'].dt.tz_localize('UTC').dt.tz_convert(german_tz)
    ask_data['german_time'] = ask_data['timestamp'].dt.tz_localize('UTC').dt.tz_convert(german_tz)

    # Extract time components
    bid_data['date'] = bid_data['german_time'].dt.date
    bid_data['hour'] = bid_data['german_time'].dt.hour
    bid_data['minute'] = bid_data['german_time'].dt.minute
    bid_data['weekday'] = bid_data['german_time'].dt.weekday

    ask_data['date'] = ask_data['german_time'].dt.date
    ask_data['hour'] = ask_data['german_time'].dt.hour
    ask_data['minute'] = ask_data['german_time'].dt.minute
    ask_data['weekday'] = ask_data['german_time'].dt.weekday

    # Get trading dates (exclude weekends)
    bid_trading_dates = set(bid_data[bid_data['weekday'] < 5]['date'])  # Monday=0 to Friday=4
    ask_trading_dates = set(ask_data[ask_data['weekday'] < 5]['date'])
    trading_dates = sorted(bid_trading_dates.intersection(ask_trading_dates))

    print(f"Found {len(trading_dates)} potential trading dates (weekends excluded)")

    # Process with corrected gap calculation
    daily_data = []
    processed = 0

    # German holidays (basic set)
    german_holidays = {
        '2022-01-01', '2022-04-15', '2022-04-18', '2022-05-01', '2022-12-24', '2022-12-25', '2022-12-26', '2022-12-31',
        '2023-01-01', '2023-04-07', '2023-04-10', '2023-05-01', '2023-12-24', '2023-12-25', '2023-12-26', '2023-12-31',
        '2024-01-01', '2024-03-29', '2024-04-01', '2024-05-01', '2024-12-24', '2024-12-25', '2024-12-26', '2024-12-31',
        '2025-01-01', '2025-04-18', '2025-04-21', '2025-05-01', '2025-12-24', '2025-12-25', '2025-12-26', '2025-12-31'
    }

    for i, current_date in enumerate(trading_dates):
        if i == 0:  # Skip first date (no previous day)
            continue

        # Skip German holidays
        if str(current_date) in german_holidays:
            continue

        # Find previous trading day (excluding weekends/holidays)
        prev_trading_date = None
        for days_back in range(1, 8):
            candidate_date = current_date - timedelta(days=days_back)
            candidate_str = str(candidate_date)

            # Skip weekends and holidays
            if candidate_date.weekday() >= 5 or candidate_str in german_holidays:
                continue

            # Check if we have data
            if candidate_date in trading_dates:
                prev_trading_date = candidate_date
                break

        if prev_trading_date is None:
            continue

        # Get current day data (DAX hours: 9:00-17:30 CET)
        current_bid = bid_data[bid_data['date'] == current_date]
        current_ask = ask_data[ask_data['date'] == current_date]

        # Get opening candle (9:00-9:05 CET)
        opening_bid = current_bid[(current_bid['hour'] == 9) & (current_bid['minute'] == 0)]
        opening_ask = current_ask[(current_ask['hour'] == 9) & (current_ask['minute'] == 0)]

        if len(opening_bid) == 0 or len(opening_ask) == 0:
            continue

        # Get previous day closing data
        prev_bid = bid_data[bid_data['date'] == prev_trading_date]
        prev_ask = ask_data[ask_data['date'] == prev_trading_date]

        # Get closing candle (17:25-17:30 CET)
        closing_bid = prev_bid[(prev_bid['hour'] == 17) & (prev_bid['minute'] == 25)]
        closing_ask = prev_ask[(prev_ask['hour'] == 17) & (prev_ask['minute'] == 25)]

        if len(closing_bid) == 0 or len(closing_ask) == 0:
            # Fallback to last available data
            closing_bid = prev_bid.tail(1)
            closing_ask = prev_ask.tail(1)

        if len(closing_bid) == 0 or len(closing_ask) == 0:
            continue

        # CORRECTED gap calculation using MID prices
        current_open_mid = (opening_bid.iloc[0]['Open'] + opening_ask.iloc[0]['Open']) / 2
        prev_close_mid = (closing_bid.iloc[0]['Close'] + closing_ask.iloc[0]['Close']) / 2
        gap = current_open_mid - prev_close_mid

        # Get first candle OHLC for strategy
        first_high_ask = opening_ask.iloc[0]['High']
        first_low_ask = opening_ask.iloc[0]['Low']
        first_high_bid = opening_bid.iloc[0]['High']
        first_low_bid = opening_bid.iloc[0]['Low']

        # Create daily record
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

    print(f"\\nCORRECTED processing complete: {len(daily_data)} trading days")

    if daily_data:
        gaps = [abs(d['gap_size']) for d in daily_data]
        print(f"\\nCORRECTED Gap Statistics:")
        print(f"  Mean gap: {np.mean(gaps):.2f} points")
        print(f"  Median gap: {np.median(gaps):.2f} points")
        print(f"  Max gap: {np.max(gaps):.2f} points")
        print(f"  Gaps >=15 points (strategy threshold): {sum(1 for g in gaps if g >= 15)} days")
        print(f"  Gaps >=50 points (large gaps): {sum(1 for g in gaps if g >= 50)} days")

        # Show sample gaps
        print(f"\\nSample corrected gaps:")
        for i, day in enumerate(daily_data[:5]):
            print(f"  {day['date']}: {day['gap_size']:.2f} points (prev: {day['prev_trading_date']})")

    return daily_data, {'bid_data': bid_data, 'ask_data': ask_data}

def run_corrected_500_parameter_optimization():
    """
    Run 500+ parameter optimization with CORRECTED gap calculation
    """
    print("\\n" + "="*60)
    print("STARTING 500+ PARAMETER OPTIMIZATION WITH CORRECTED GAPS")
    print("="*60)

    # Load corrected data
    daily_data, raw_data = load_and_process_corrected_dax_data()

    if not daily_data:
        print("ERROR: No corrected data available for optimization")
        return

    # Update standalone rigorous optimizer with corrected data
    from rigorous_walk_forward_optimizer_standalone import StandaloneRigorousWalkForwardOptimizer

    # Initialize with corrected data
    rigorous_optimizer = StandaloneRigorousWalkForwardOptimizer()
    rigorous_optimizer.daily_data = daily_data
    rigorous_optimizer.bid_data = raw_data['bid_data']
    rigorous_optimizer.ask_data = raw_data['ask_data']

    # CORRECTED parameter ranges for realistic DAX gaps
    rigorous_optimizer.wf_parameter_ranges = {
        'gap_threshold': [5, 10, 15, 20, 25, 30, 40, 50],     # 8 values - realistic DAX gaps
        'entry_offset': [1, 2, 3, 5, 8, 10],                 # 6 values - entry precision
        'target_offset': [2, 5, 8, 12, 15, 20],              # 6 values - profit targets
        'initial_stop_loss': [25, 50, 75, 100]               # 4 values - BIG stop losses as requested
        # Total: 8×6×6×4 = 1,152 combinations (500+ achieved!)
    }

    total_combinations = 8 * 6 * 6 * 4
    print(f"\\nParameter ranges updated for corrected gaps:")
    print(f"  Gap thresholds: 5-50 points (realistic for corrected DAX gaps)")
    print(f"  Entry offsets: 1-10 points")
    print(f"  Target offsets: 2-20 points")
    print(f"  Stop losses: 25-100 points (BIG stop losses as requested)")
    print(f"  Total combinations: {total_combinations:,}")

    # Run optimization
    start_time = time.time()
    print(f"\\nStarting rigorous walk-forward analysis at {datetime.now().strftime('%H:%M:%S')}...")

    results = rigorous_optimizer.rigorous_walk_forward_analysis()

    total_time = time.time() - start_time
    print(f"\\nOptimization completed in {total_time/60:.1f} minutes")

    return results

if __name__ == "__main__":
    run_corrected_500_parameter_optimization()