"""
Gap Closure Analysis for DAX
=============================

Analyzes how often overnight gaps close during the trading day.

Gap Definition:
- Compare previous day's 17:30 close vs next day's 09:00 open
- Trading hours: 09:00-17:30 local time (CET/CEST)

Gap Closure:
- Gap up closes when price LOW touches/crosses previous close
- Gap down closes when price HIGH touches/crosses previous close
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, time
import warnings
warnings.filterwarnings('ignore')


class GapClosureAnalyzer:
    """Analyzes overnight gap closure patterns in DAX data."""

    def __init__(self, data_path: str):
        """
        Initialize the analyzer.

        Args:
            data_path: Path to the BID CSV file
        """
        self.data_path = Path(data_path)
        self.df = None
        self.trading_hours_df = None
        self.gap_results = []

    def load_data(self):
        """Load and prepare the data with timezone handling."""
        print(f"Loading data from {self.data_path}...")

        # Load CSV
        self.df = pd.read_csv(self.data_path)

        # Parse datetime
        self.df['Gmt time'] = pd.to_datetime(self.df['Gmt time'])

        # Convert to CET/CEST (Europe/Berlin timezone)
        self.df['Local time'] = self.df['Gmt time'].dt.tz_localize('UTC').dt.tz_convert('Europe/Berlin')

        # Extract date and time components
        self.df['Date'] = self.df['Local time'].dt.date
        self.df['Time'] = self.df['Local time'].dt.time

        print(f"Loaded {len(self.df):,} candles")
        print(f"Date range: {self.df['Date'].min()} to {self.df['Date'].max()}")

    def filter_trading_hours(self):
        """Filter for trading hours (09:00-17:30)."""
        print("\nFiltering for trading hours (09:00-17:30)...")

        # Define trading hours
        start_time = time(9, 0)
        end_time = time(17, 30)

        # Filter trading hours (inclusive of 17:30)
        mask = (self.df['Time'] >= start_time) & (self.df['Time'] <= end_time)
        self.trading_hours_df = self.df[mask].copy()

        # Sort by local time
        self.trading_hours_df = self.trading_hours_df.sort_values('Local time').reset_index(drop=True)

        print(f"Filtered to {len(self.trading_hours_df):,} candles during trading hours")

        # Get unique trading days
        unique_days = self.trading_hours_df['Date'].nunique()
        print(f"Found {unique_days} unique trading days")

    def detect_gaps(self):
        """Detect overnight gaps by comparing previous 17:30 close vs next 09:00 open."""
        print("\nDetecting overnight gaps...")

        # Group by date to get daily sessions
        grouped = self.trading_hours_df.groupby('Date')

        dates = sorted(self.trading_hours_df['Date'].unique())

        for i in range(len(dates) - 1):
            prev_date = dates[i]
            curr_date = dates[i + 1]

            # Get previous day's data
            prev_day_data = grouped.get_group(prev_date)

            # Get current day's data
            curr_day_data = grouped.get_group(curr_date)

            # Get previous day's close (last candle at 17:30)
            prev_close_candles = prev_day_data[prev_day_data['Time'] == time(17, 30)]
            if len(prev_close_candles) == 0:
                continue
            prev_close = prev_close_candles.iloc[-1]['Close']

            # Get current day's open (first candle at 09:00)
            curr_open_candles = curr_day_data[curr_day_data['Time'] == time(9, 0)]
            if len(curr_open_candles) == 0:
                continue
            curr_open = curr_open_candles.iloc[0]['Open']

            # Calculate gap
            gap_size = curr_open - prev_close

            # Skip if no significant gap (less than 0.5 points)
            if abs(gap_size) < 0.5:
                continue

            # Determine gap direction
            gap_direction = 'up' if gap_size > 0 else 'down'

            # Check if gap closes during the day
            gap_closed, time_to_close = self._check_gap_closure(
                curr_day_data, prev_close, gap_direction
            )

            # Store result
            self.gap_results.append({
                'date': curr_date,
                'prev_close': prev_close,
                'curr_open': curr_open,
                'gap_size': gap_size,
                'gap_direction': gap_direction,
                'gap_closed': gap_closed,
                'time_to_close_minutes': time_to_close
            })

        print(f"Detected {len(self.gap_results)} gaps")

    def _check_gap_closure(self, day_data, prev_close, gap_direction):
        """
        Check if gap closes during the trading day.

        Args:
            day_data: DataFrame of current day's candles
            prev_close: Previous day's closing price
            gap_direction: 'up' or 'down'

        Returns:
            (gap_closed: bool, time_to_close: int or None)
        """
        for idx, row in day_data.iterrows():
            if gap_direction == 'up':
                # Gap up closes when price touches or goes below previous close
                if row['Low'] <= prev_close:
                    # Calculate time from 09:00
                    time_diff = (row['Local time'] - day_data.iloc[0]['Local time']).total_seconds() / 60
                    return True, int(time_diff)
            else:  # gap_direction == 'down'
                # Gap down closes when price touches or goes above previous close
                if row['High'] >= prev_close:
                    # Calculate time from 09:00
                    time_diff = (row['Local time'] - day_data.iloc[0]['Local time']).total_seconds() / 60
                    return True, int(time_diff)

        return False, None

    def calculate_statistics(self):
        """Calculate and display statistics."""
        print("\n" + "="*60)
        print("GAP CLOSURE ANALYSIS RESULTS")
        print("="*60)

        if not self.gap_results:
            print("No gaps detected!")
            return

        # Convert to DataFrame for easier analysis
        results_df = pd.DataFrame(self.gap_results)

        # Overall statistics
        total_gaps = len(results_df)
        total_closed = results_df['gap_closed'].sum()
        closure_rate = (total_closed / total_gaps) * 100

        print(f"\nOVERALL STATISTICS")
        print(f"-" * 60)
        print(f"Total gaps detected: {total_gaps}")
        print(f"Gaps that closed: {total_closed}")
        print(f"Overall closure rate: {closure_rate:.1f}%")

        # By direction
        print(f"\nBY GAP DIRECTION")
        print(f"-" * 60)

        for direction in ['up', 'down']:
            dir_data = results_df[results_df['gap_direction'] == direction]
            if len(dir_data) > 0:
                dir_total = len(dir_data)
                dir_closed = dir_data['gap_closed'].sum()
                dir_rate = (dir_closed / dir_total) * 100
                avg_gap_size = dir_data['gap_size'].abs().mean()

                print(f"\nGap {direction.upper()}:")
                print(f"  Count: {dir_total}")
                print(f"  Closed: {dir_closed}")
                print(f"  Closure rate: {dir_rate:.1f}%")
                print(f"  Avg gap size: {avg_gap_size:.2f} points")

        # Gap size analysis
        print(f"\nGAP SIZE DISTRIBUTION")
        print(f"-" * 60)

        # Define gap size categories
        results_df['gap_size_abs'] = results_df['gap_size'].abs()
        results_df['gap_category'] = pd.cut(
            results_df['gap_size_abs'],
            bins=[0, 10, 20, 50, np.inf],
            labels=['Small (0-10)', 'Medium (10-20)', 'Large (20-50)', 'Very Large (>50)']
        )

        for category in ['Small (0-10)', 'Medium (10-20)', 'Large (20-50)', 'Very Large (>50)']:
            cat_data = results_df[results_df['gap_category'] == category]
            if len(cat_data) > 0:
                cat_total = len(cat_data)
                cat_closed = cat_data['gap_closed'].sum()
                cat_rate = (cat_closed / cat_total) * 100

                print(f"\n{category}:")
                print(f"  Count: {cat_total}")
                print(f"  Closed: {cat_closed}")
                print(f"  Closure rate: {cat_rate:.1f}%")

        # Time to closure
        closed_gaps = results_df[results_df['gap_closed'] == True]
        if len(closed_gaps) > 0:
            print(f"\nTIME TO CLOSURE (for closed gaps)")
            print(f"-" * 60)
            avg_time = closed_gaps['time_to_close_minutes'].mean()
            median_time = closed_gaps['time_to_close_minutes'].median()
            print(f"Average time to close: {avg_time:.0f} minutes ({avg_time/60:.1f} hours)")
            print(f"Median time to close: {median_time:.0f} minutes ({median_time/60:.1f} hours)")

        # Store for export
        self.results_df = results_df

    def export_results(self):
        """Export detailed results to CSV."""
        output_dir = Path('results/gap_analysis')
        output_dir.mkdir(parents=True, exist_ok=True)

        # Export detailed results
        output_file = output_dir / 'gap_closure_detailed_results.csv'
        self.results_df.to_csv(output_file, index=False)
        print(f"\n{'='*60}")
        print(f"Detailed results exported to: {output_file}")

        # Create summary report
        summary = {
            'metric': [],
            'value': []
        }

        total_gaps = len(self.results_df)
        total_closed = self.results_df['gap_closed'].sum()
        closure_rate = (total_closed / total_gaps) * 100

        summary['metric'].extend([
            'Total Gaps',
            'Gaps Closed',
            'Overall Closure Rate (%)',
            'Gap Up Count',
            'Gap Up Closed',
            'Gap Up Closure Rate (%)',
            'Gap Down Count',
            'Gap Down Closed',
            'Gap Down Closure Rate (%)',
            'Avg Gap Size (points)',
            'Avg Time to Close (minutes)'
        ])

        gap_up = self.results_df[self.results_df['gap_direction'] == 'up']
        gap_down = self.results_df[self.results_df['gap_direction'] == 'down']
        closed = self.results_df[self.results_df['gap_closed'] == True]

        summary['value'].extend([
            total_gaps,
            total_closed,
            f"{closure_rate:.1f}",
            len(gap_up),
            gap_up['gap_closed'].sum(),
            f"{(gap_up['gap_closed'].sum() / len(gap_up) * 100):.1f}" if len(gap_up) > 0 else "N/A",
            len(gap_down),
            gap_down['gap_closed'].sum(),
            f"{(gap_down['gap_closed'].sum() / len(gap_down) * 100):.1f}" if len(gap_down) > 0 else "N/A",
            f"{self.results_df['gap_size'].abs().mean():.2f}",
            f"{closed['time_to_close_minutes'].mean():.0f}" if len(closed) > 0 else "N/A"
        ])

        summary_df = pd.DataFrame(summary)
        summary_file = output_dir / 'gap_closure_summary.csv'
        summary_df.to_csv(summary_file, index=False)
        print(f"Summary report exported to: {summary_file}")
        print(f"{'='*60}\n")

    def run_analysis(self):
        """Run the complete gap closure analysis."""
        self.load_data()
        self.filter_trading_hours()
        self.detect_gaps()
        self.calculate_statistics()
        self.export_results()


def main():
    """Main execution function."""
    # Path to the consolidated BID data
    data_path = 'dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv'

    # Create analyzer and run
    analyzer = GapClosureAnalyzer(data_path)
    analyzer.run_analysis()


if __name__ == '__main__':
    main()
