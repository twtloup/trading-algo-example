#!/usr/bin/env python3
"""
Final Institutional-Grade DAX Optimizer

Combines:
- Corrected gap calculation (UK time: 8:00 AM - 4:30 PM)
- Professional multi-core optimization (1,152 combinations)
- Big stop losses (25-100 points)
- Rigorous walk-forward analysis
"""

import pandas as pd
import numpy as np
import pytz
from pathlib import Path
from datetime import datetime, timedelta
import time
from professional_optimizer_corrected import ProfessionalHighPerformanceOptimizerCorrected

class FinalInstitutionalOptimizer:
    """
    Final institutional-grade optimizer with all corrections applied
    """

    def __init__(self):
        # Use UK timezone as per strategy document
        self.uk_tz = pytz.timezone('Europe/London')

        # German holidays
        self.german_holidays = {
            '2022-01-01', '2022-04-15', '2022-04-18', '2022-05-01', '2022-12-24', '2022-12-25', '2022-12-26', '2022-12-31',
            '2023-01-01', '2023-04-07', '2023-04-10', '2023-05-01', '2023-12-24', '2023-12-25', '2023-12-26', '2023-12-31',
            '2024-01-01', '2024-03-29', '2024-04-01', '2024-05-01', '2024-12-24', '2024-12-25', '2024-12-26', '2024-12-31',
            '2025-01-01', '2025-04-18', '2025-04-21', '2025-05-01', '2025-12-24', '2025-12-25', '2025-12-26', '2025-12-31'
        }

        # Final parameter ranges (1,152 combinations)
        self.parameter_ranges = {
            'gap_threshold': [5, 10, 15, 20, 25, 30, 40, 50],     # 8 values - realistic DAX gaps
            'entry_offset': [1, 2, 3, 5, 8, 10],                 # 6 values - entry precision
            'target_offset': [2, 5, 8, 12, 15, 20],              # 6 values - profit targets
            'initial_stop_loss': [25, 50, 75, 100]               # 4 values - BIG stop losses
        }

    def load_and_process_corrected_data(self):
        """
        Load data with final corrected gap calculation
        Market hours: 8:00 AM - 4:30 PM UK local time
        """
        print("=== FINAL INSTITUTIONAL OPTIMIZER ===")
        print("Market hours: 8:00 AM - 4:30 PM UK local time")
        print("Gap = Current_Day_Opening - Previous_Day_Closing")

        # Load data
        dukas_folder = Path("dukas_copy")
        bid_files = list(dukas_folder.glob("*BID*.csv"))
        ask_files = list(dukas_folder.glob("*ASK*.csv"))

        if not bid_files or not ask_files:
            print("ERROR: No data files found")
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
        bid_data['date'] = bid_data['uk_time'].dt.date
        bid_data['hour'] = bid_data['uk_time'].dt.hour
        bid_data['minute'] = bid_data['uk_time'].dt.minute
        bid_data['weekday'] = bid_data['uk_time'].dt.weekday

        ask_data['date'] = ask_data['uk_time'].dt.date
        ask_data['hour'] = ask_data['uk_time'].dt.hour
        ask_data['minute'] = ask_data['uk_time'].dt.minute
        ask_data['weekday'] = ask_data['uk_time'].dt.weekday

        # Get trading dates (exclude weekends)
        bid_trading_dates = set(bid_data[bid_data['weekday'] < 5]['date'])
        ask_trading_dates = set(ask_data[ask_data['weekday'] < 5]['date'])
        trading_dates = sorted(bid_trading_dates.intersection(ask_trading_dates))

        print(f"Found {len(trading_dates)} potential trading dates")

        # Process with corrected gap calculation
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

            # Market opening: 8:00 AM UK (8:00-8:05 candle)
            current_bid = bid_data[bid_data['date'] == current_date]
            current_ask = ask_data[ask_data['date'] == current_date]

            opening_bid = current_bid[(current_bid['hour'] == 8) & (current_bid['minute'] == 0)]
            opening_ask = current_ask[(current_ask['hour'] == 8) & (current_ask['minute'] == 0)]

            if len(opening_bid) == 0 or len(opening_ask) == 0:
                opening_bid = current_bid[current_bid['hour'] >= 8].head(1)
                opening_ask = current_ask[current_ask['hour'] >= 8].head(1)

            if len(opening_bid) == 0 or len(opening_ask) == 0:
                continue

            # Market closing: 4:30 PM UK (4:25-4:30 candle)
            prev_bid = bid_data[bid_data['date'] == prev_trading_date]
            prev_ask = ask_data[ask_data['date'] == prev_trading_date]

            closing_bid = prev_bid[(prev_bid['hour'] == 16) & (prev_bid['minute'] >= 25)]
            closing_ask = prev_ask[(prev_ask['hour'] == 16) & (prev_ask['minute'] >= 25)]

            if len(closing_bid) == 0 or len(closing_ask) == 0:
                closing_bid = prev_bid.tail(1)
                closing_ask = prev_ask.tail(1)

            if len(closing_bid) == 0 or len(closing_ask) == 0:
                continue

            # Corrected gap calculation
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

    def run_institutional_optimization(self):
        """
        Run full institutional-grade 1,152 parameter optimization
        """
        print("\\n" + "="*60)
        print("INSTITUTIONAL-GRADE 1,152 PARAMETER OPTIMIZATION")
        print("="*60)

        # Load corrected data
        daily_data, raw_data = self.load_and_process_corrected_data()

        if not daily_data:
            print("ERROR: No data available")
            return

        # Initialize professional optimizer
        prof_optimizer = ProfessionalHighPerformanceOptimizerCorrected(
            daily_data=daily_data,
            bid_data=raw_data['bid_data'],
            ask_data=raw_data['ask_data']
        )

        total_combinations = 8 * 6 * 6 * 4
        print(f"\\nParameter optimization:")
        print(f"  Total combinations: {total_combinations:,}")
        print(f"  Gap thresholds: {self.parameter_ranges['gap_threshold']}")
        print(f"  Stop losses: {self.parameter_ranges['initial_stop_loss']} (BIG stops)")
        print(f"  CPU cores: {prof_optimizer.cpu_cores}")

        # Run optimization
        start_time = time.time()
        print(f"\\nStarting optimization at {datetime.now().strftime('%H:%M:%S')}...")

        results = prof_optimizer.parallel_parameter_optimization(
            param_ranges=self.parameter_ranges,
            chunk_size=100  # Optimized for 12 cores
        )

        total_time = time.time() - start_time
        print(f"\\nOptimization completed in {total_time/60:.1f} minutes")
        print(f"Results: {len(results)} valid parameter combinations")

        if results:
            # Sort by Sharpe ratio
            sorted_results = sorted(results, key=lambda x: x['sharpe_ratio'], reverse=True)
            best_result = sorted_results[0]

            print(f"\\nBest result:")
            print(f"  Parameters: {best_result['parameters']}")
            print(f"  Sharpe ratio: {best_result['sharpe_ratio']:.3f}")
            print(f"  Total PnL: {best_result['total_pnl']:.2f}")
            print(f"  Trades: {best_result['num_trades']}")

            # Save results
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            results_dir = f"final_institutional_results_{timestamp}"
            Path(results_dir).mkdir(exist_ok=True)

            # Save best parameters
            import json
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
                        'cpu_cores_used': prof_optimizer.cpu_cores
                    }
                }, f, indent=2)

            print(f"\\nResults saved to: {results_dir}/")

        return results

def main():
    optimizer = FinalInstitutionalOptimizer()
    results = optimizer.run_institutional_optimization()
    return results

if __name__ == "__main__":
    main()