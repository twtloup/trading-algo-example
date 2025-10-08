#!/usr/bin/env python3
"""
Opening Range Data Processor

Loads and preprocesses 5-minute DAX BID/ASK data for Opening Range Breakout strategy.
Maintains separate BID/ASK feeds for accurate entry/exit simulation.

Key Features:
- UK timezone conversion (Europe/London)
- Trading hours filtering (08:00-16:30)
- Market holiday exclusion
- Efficient chunked processing for large datasets
- Daily data aggregation with separate BID/ASK arrays

Based on proven patterns from Kraut Gap optimizer.
"""

import pandas as pd
import numpy as np
from datetime import datetime, date, time as dt_time
import pytz
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
import logging
import psutil
from pathlib import Path

@dataclass
class PreprocessedDayData:
    """
    Container for a single day's preprocessed data

    Stores separate BID and ASK data for accurate price simulation:
    - Range HIGH/LOW calculated from MID prices (unbiased range formation)
    - Entry/exit monitoring uses BID/ASK (realistic spread simulation)
    """
    date: date
    weekday: int

    # Raw 5-minute candle data (08:00-16:30 UK time)
    timestamps: np.ndarray

    # BID data (for SHORT entries and LONG exits)
    bid_open: np.ndarray
    bid_high: np.ndarray
    bid_low: np.ndarray
    bid_close: np.ndarray

    # ASK data (for LONG entries and SHORT exits)
    ask_open: np.ndarray
    ask_high: np.ndarray
    ask_low: np.ndarray
    ask_close: np.ndarray

    # MID prices (for range formation - unbiased by spread)
    mid_open: np.ndarray = field(init=False)
    mid_high: np.ndarray = field(init=False)
    mid_low: np.ndarray = field(init=False)
    mid_close: np.ndarray = field(init=False)

    # Gap calculation (previous day close to current day open)
    prev_day_close_mid: Optional[float] = None
    current_day_open_mid: Optional[float] = None
    gap_size: Optional[float] = None
    gap_direction: Optional[str] = None  # 'UP', 'DOWN', or 'FLAT'

    def __post_init__(self):
        """Calculate mid prices and gap if previous day data available"""
        if len(self.bid_open) > 0 and len(self.ask_open) > 0:
            # Calculate mid prices (average of BID and ASK)
            self.mid_open = (self.bid_open + self.ask_open) / 2
            self.mid_high = (self.bid_high + self.ask_high) / 2
            self.mid_low = (self.bid_low + self.ask_low) / 2
            self.mid_close = (self.bid_close + self.ask_close) / 2

            # Current day opening mid price
            self.current_day_open_mid = self.mid_open[0]

            # Gap calculation (set externally with previous day data)
            if self.prev_day_close_mid is not None:
                self.gap_size = self.current_day_open_mid - self.prev_day_close_mid
                if self.gap_size > 5:
                    self.gap_direction = 'UP'
                elif self.gap_size < -5:
                    self.gap_direction = 'DOWN'
                else:
                    self.gap_direction = 'FLAT'


class OpeningRangeDataProcessor:
    """
    High-performance data processor for Opening Range Breakout strategy

    Efficiently loads and preprocesses DAX 5-minute BID/ASK data with:
    - Timezone conversion to UK time
    - Trading hours filtering
    - Market holiday exclusion
    - Memory-efficient chunked processing
    """

    # German market holidays (2022-2025)
    GERMAN_MARKET_HOLIDAYS = [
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

    def __init__(self, data_directory: str = "dukas_copy", memory_limit_pct: float = 0.95):
        """
        Initialize data processor

        Args:
            data_directory: Directory containing BID/ASK CSV files
            memory_limit_pct: Stop loading if memory usage exceeds this percentage
        """
        self.data_directory = Path(data_directory)
        self.memory_limit_pct = memory_limit_pct
        self.uk_tz = pytz.timezone('Europe/London')

        # Trading hours (UK time)
        self.trading_start = dt_time(8, 0)  # 08:00 UK
        self.trading_end = dt_time(16, 30)  # 16:30 UK

        # Preprocessed data storage
        self.preprocessed_data: List[PreprocessedDayData] = []

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

    def load_and_preprocess(self, sample_months: Optional[int] = None) -> List[PreprocessedDayData]:
        """
        Load and preprocess BID/ASK data

        Args:
            sample_months: If set, only load this many months of data (for testing)

        Returns:
            List of PreprocessedDayData objects, one per trading day
        """
        logging.info("="*80)
        logging.info("LOADING DAX 5-MINUTE BID/ASK DATA")
        logging.info("="*80)

        # Load both BID and ASK data
        bid_file = self.data_directory / "DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv"
        ask_file = self.data_directory / "DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv"

        logging.info(f"Loading BID data from: {bid_file}")
        bid_data = self._load_filtered_csv(bid_file, sample_months)

        logging.info(f"Loading ASK data from: {ask_file}")
        ask_data = self._load_filtered_csv(ask_file, sample_months)

        # Aggregate by trading day
        logging.info("Aggregating data by trading day...")
        self.preprocessed_data = self._aggregate_by_day(bid_data, ask_data)

        # Calculate gaps between days
        self._calculate_gaps()

        logging.info("="*80)
        logging.info(f"DATA PROCESSING COMPLETE")
        logging.info(f"  Total trading days: {len(self.preprocessed_data)}")
        if self.preprocessed_data:
            logging.info(f"  Date range: {self.preprocessed_data[0].date} to {self.preprocessed_data[-1].date}")
            total_candles = sum(len(day.bid_open) for day in self.preprocessed_data)
            logging.info(f"  Total 5-min candles: {total_candles:,}")
        logging.info("="*80)

        return self.preprocessed_data

    def _load_filtered_csv(self, file_path: Path, sample_months: Optional[int] = None) -> pd.DataFrame:
        """
        Load CSV with efficient filtering for trading hours and market holidays

        Args:
            file_path: Path to CSV file
            sample_months: If set, limit to approximately this many months

        Returns:
            Filtered DataFrame with UK timezone
        """
        process = psutil.Process()
        initial_memory_mb = process.memory_info().rss / 1024 / 1024

        filtered_data = []
        chunk_size = 50000
        total_rows_processed = 0
        total_rows_kept = 0

        # Calculate sample size if requested
        nrows = None
        if sample_months:
            approx_rows_per_month = 104 * 21  # ~104 candles/day * 21 trading days
            nrows = approx_rows_per_month * sample_months * 3  # Extra for filtering

        try:
            chunk_reader = pd.read_csv(
                file_path,
                chunksize=chunk_size,
                parse_dates=['Gmt time'],
                dtype={
                    'Open': 'float32', 'High': 'float32',
                    'Low': 'float32', 'Close': 'float32',
                    'Volume': 'float32'
                },
                nrows=nrows
            )

            for chunk in chunk_reader:
                if chunk.empty:
                    continue

                # Convert to UK time
                chunk['uk_time'] = chunk['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(self.uk_tz)
                chunk['date'] = chunk['uk_time'].dt.date
                chunk['time'] = chunk['uk_time'].dt.time
                chunk['weekday'] = chunk['uk_time'].dt.dayofweek

                # Filter: trading hours, weekdays, exclude holidays
                mask = (
                    (chunk['weekday'] < 5) &  # Monday-Friday
                    (chunk['time'] >= self.trading_start) &
                    (chunk['time'] <= self.trading_end) &
                    (~chunk['date'].isin(self.GERMAN_MARKET_HOLIDAYS))
                )

                filtered_chunk = chunk[mask].copy()
                total_rows_processed += len(chunk)
                total_rows_kept += len(filtered_chunk)

                if len(filtered_chunk) > 0:
                    filtered_data.append(filtered_chunk)

                # Memory check
                current_memory = psutil.virtual_memory().percent / 100
                if current_memory > self.memory_limit_pct:
                    logging.warning(f"Memory limit ({self.memory_limit_pct*100}%) reached, stopping load")
                    break

            # Combine all chunks
            if filtered_data:
                result = pd.concat(filtered_data, ignore_index=True)
                result = result.sort_values('uk_time').reset_index(drop=True)
            else:
                result = pd.DataFrame()

            final_memory_mb = process.memory_info().rss / 1024 / 1024
            memory_used_mb = final_memory_mb - initial_memory_mb

            logging.info(f"  Processed {total_rows_processed:,} rows, kept {total_rows_kept:,} ({total_rows_kept/total_rows_processed*100:.1f}%)")
            logging.info(f"  Memory used: {memory_used_mb:.1f} MB")

            return result

        except Exception as e:
            logging.error(f"Error loading {file_path}: {e}")
            raise

    def _aggregate_by_day(self, bid_data: pd.DataFrame, ask_data: pd.DataFrame) -> List[PreprocessedDayData]:
        """
        Aggregate 5-minute data by trading day

        Args:
            bid_data: BID price DataFrame
            ask_data: ASK price DataFrame

        Returns:
            List of PreprocessedDayData objects
        """
        daily_data = []

        # Group both datasets by date
        bid_grouped = bid_data.groupby('date')
        ask_grouped = ask_data.groupby('date')

        # Get common dates (days present in both BID and ASK)
        common_dates = sorted(set(bid_grouped.groups.keys()) & set(ask_grouped.groups.keys()))

        for trade_date in common_dates:
            bid_day = bid_grouped.get_group(trade_date)
            ask_day = ask_grouped.get_group(trade_date)

            # Ensure same number of candles (should match if data is clean)
            if len(bid_day) != len(ask_day):
                logging.warning(f"Mismatch in candle count for {trade_date}: BID={len(bid_day)}, ASK={len(ask_day)}")
                continue

            # Create preprocessed day data
            day_data = PreprocessedDayData(
                date=trade_date,
                weekday=bid_day.iloc[0]['weekday'],
                timestamps=bid_day['uk_time'].values,
                bid_open=bid_day['Open'].values.astype(np.float32),
                bid_high=bid_day['High'].values.astype(np.float32),
                bid_low=bid_day['Low'].values.astype(np.float32),
                bid_close=bid_day['Close'].values.astype(np.float32),
                ask_open=ask_day['Open'].values.astype(np.float32),
                ask_high=ask_day['High'].values.astype(np.float32),
                ask_low=ask_day['Low'].values.astype(np.float32),
                ask_close=ask_day['Close'].values.astype(np.float32),
            )

            daily_data.append(day_data)

        return daily_data

    def _calculate_gaps(self):
        """Calculate gap sizes between trading days"""
        for i in range(1, len(self.preprocessed_data)):
            prev_day = self.preprocessed_data[i-1]
            curr_day = self.preprocessed_data[i]

            # Previous day close mid price (16:30)
            prev_close_mid = prev_day.mid_close[-1]

            # Store in current day
            curr_day.prev_day_close_mid = prev_close_mid

            # Recalculate gap
            curr_day.gap_size = curr_day.current_day_open_mid - prev_close_mid
            if curr_day.gap_size > 5:
                curr_day.gap_direction = 'UP'
            elif curr_day.gap_size < -5:
                curr_day.gap_direction = 'DOWN'
            else:
                curr_day.gap_direction = 'FLAT'


if __name__ == "__main__":
    """Test the data processor"""
    processor = OpeningRangeDataProcessor()

    # Load sample data (3 months for testing)
    data = processor.load_and_preprocess(sample_months=3)

    if data:
        print(f"\nSample day data (second day - has gap):")
        if len(data) > 1:
            sample_day = data[1]
        else:
            sample_day = data[0]

        print(f"  Date: {sample_day.date}")
        print(f"  Weekday: {sample_day.weekday}")
        print(f"  Candles: {len(sample_day.bid_open)}")
        print(f"  BID Open[0]: {sample_day.bid_open[0]:.2f}")
        print(f"  ASK Open[0]: {sample_day.ask_open[0]:.2f}")
        print(f"  MID Open[0]: {sample_day.mid_open[0]:.2f}")
        print(f"  MID High[0]: {sample_day.mid_high[0]:.2f}")
        print(f"  MID Low[0]: {sample_day.mid_low[0]:.2f}")
        if sample_day.gap_size is not None:
            print(f"  Gap: {sample_day.gap_size:.2f} ({sample_day.gap_direction})")
        else:
            print(f"  Gap: N/A (first day)")
