#!/usr/bin/env python3
"""
Combine 2021 DAX trading data with existing 2022-2025 data.
This script standardizes date formats and merges the datasets chronologically.
"""

import pandas as pd
import os
from pathlib import Path
from datetime import datetime

def convert_date_format(df):
    """Convert European date format (DD.MM.YYYY) to ISO format (YYYY-MM-DD)"""
    def parse_date(date_str):
        # Handle both formats
        if '.' in date_str and len(date_str.split('.')[2].split()[0]) == 4:
            # European format: DD.MM.YYYY HH:MM:SS.mmm
            return pd.to_datetime(date_str, format='%d.%m.%Y %H:%M:%S.%f')
        else:
            # ISO format: YYYY-MM-DD HH:MM:SS
            return pd.to_datetime(date_str)

    df['Gmt time'] = df['Gmt time'].apply(parse_date)
    # Convert to consistent string format
    df['Gmt time'] = df['Gmt time'].dt.strftime('%Y-%m-%d %H:%M:%S')
    return df

def combine_bid_data():
    """Combine all BID data from 2021 with existing 2022-2025 data"""
    print("Combining BID data...")

    # Load existing 2022-2025 BID data
    main_bid_file = "dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv"
    existing_bid = pd.read_csv(main_bid_file)
    print(f"Loaded existing BID data: {len(existing_bid)} rows")

    # Load 2021 BID data files
    bid_2021_files = [
        "dukas_copy/Bid/DEU.IDXEUR_Candlestick_5_M_BID_01.01.2021-30.06.2021.csv",
        "dukas_copy/Bid/DEU.IDXEUR_Candlestick_5_M_BID_30.06.2021-31.12.2021.csv"
    ]

    bid_2021_data = []
    for file in bid_2021_files:
        if os.path.exists(file):
            df = pd.read_csv(file)
            df = convert_date_format(df)
            bid_2021_data.append(df)
            print(f"Loaded {file}: {len(df)} rows")

    # Combine all 2021 BID data
    combined_2021_bid = pd.concat(bid_2021_data, ignore_index=True)

    # Remove potential duplicates (overlapping dates between files)
    combined_2021_bid = combined_2021_bid.drop_duplicates(subset=['Gmt time'])
    print(f"Combined 2021 BID data: {len(combined_2021_bid)} rows")

    # Combine with existing data
    all_bid_data = pd.concat([combined_2021_bid, existing_bid], ignore_index=True)

    # Sort by timestamp
    all_bid_data['Gmt time'] = pd.to_datetime(all_bid_data['Gmt time'])
    all_bid_data = all_bid_data.sort_values('Gmt time')
    all_bid_data['Gmt time'] = all_bid_data['Gmt time'].dt.strftime('%Y-%m-%d %H:%M:%S')

    # Remove any duplicates
    all_bid_data = all_bid_data.drop_duplicates(subset=['Gmt time'])

    # Save new combined file
    output_file = "dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv"
    all_bid_data.to_csv(output_file, index=False)
    print(f"Saved combined BID data to {output_file}: {len(all_bid_data)} rows")

    return len(all_bid_data)

def combine_ask_data():
    """Combine all ASK data from 2021 with existing 2022-2025 data"""
    print("Combining ASK data...")

    # Load existing 2022-2025 ASK data
    main_ask_file = "dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv"
    existing_ask = pd.read_csv(main_ask_file)
    print(f"Loaded existing ASK data: {len(existing_ask)} rows")

    # Load 2021 ASK data files
    ask_2021_files = [
        "dukas_copy/Ask/DEU.IDXEUR_Candlestick_5_M_ASK_01.01.2021-30.06.2021.csv",
        "dukas_copy/Ask/DEU.IDXEUR_Candlestick_5_M_ASK_01.07.2021-31.12.2021.csv"
    ]

    ask_2021_data = []
    for file in ask_2021_files:
        if os.path.exists(file):
            df = pd.read_csv(file)
            df = convert_date_format(df)
            ask_2021_data.append(df)
            print(f"Loaded {file}: {len(df)} rows")

    # Combine all 2021 ASK data
    combined_2021_ask = pd.concat(ask_2021_data, ignore_index=True)

    # Remove potential duplicates (overlapping dates between files)
    combined_2021_ask = combined_2021_ask.drop_duplicates(subset=['Gmt time'])
    print(f"Combined 2021 ASK data: {len(combined_2021_ask)} rows")

    # Combine with existing data
    all_ask_data = pd.concat([combined_2021_ask, existing_ask], ignore_index=True)

    # Sort by timestamp
    all_ask_data['Gmt time'] = pd.to_datetime(all_ask_data['Gmt time'])
    all_ask_data = all_ask_data.sort_values('Gmt time')
    all_ask_data['Gmt time'] = all_ask_data['Gmt time'].dt.strftime('%Y-%m-%d %H:%M:%S')

    # Remove any duplicates
    all_ask_data = all_ask_data.drop_duplicates(subset=['Gmt time'])

    # Save new combined file
    output_file = "dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv"
    all_ask_data.to_csv(output_file, index=False)
    print(f"Saved combined ASK data to {output_file}: {len(all_ask_data)} rows")

    return len(all_ask_data)

def verify_data_integrity():
    """Verify the integrity of combined data"""
    print("\nVerifying data integrity...")

    # Check BID data
    bid_file = "dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv"
    if os.path.exists(bid_file):
        bid_df = pd.read_csv(bid_file, nrows=1000)  # Sample check
        bid_df['Gmt time'] = pd.to_datetime(bid_df['Gmt time'])
        print(f"BID data date range: {bid_df['Gmt time'].min()} to {bid_df['Gmt time'].max()}")

        # Check for proper chronological order
        is_sorted = bid_df['Gmt time'].is_monotonic_increasing
        print(f"BID data chronologically ordered: {is_sorted}")

    # Check ASK data
    ask_file = "dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv"
    if os.path.exists(ask_file):
        ask_df = pd.read_csv(ask_file, nrows=1000)  # Sample check
        ask_df['Gmt time'] = pd.to_datetime(ask_df['Gmt time'])
        print(f"ASK data date range: {ask_df['Gmt time'].min()} to {ask_df['Gmt time'].max()}")

        # Check for proper chronological order
        is_sorted = ask_df['Gmt time'].is_monotonic_increasing
        print(f"ASK data chronologically ordered: {is_sorted}")

def main():
    """Main function to combine all data"""
    print("Starting data combination process...")
    print("=" * 50)

    # Change to project directory
    os.chdir(r"C:\Users\tomlo\coding-projects\dax-trading-project-4")

    try:
        # Combine BID data
        bid_rows = combine_bid_data()
        print()

        # Combine ASK data
        ask_rows = combine_ask_data()
        print()

        # Verify integrity
        verify_data_integrity()

        print("\n" + "=" * 50)
        print("Data combination completed successfully!")
        print(f"Total BID rows: {bid_rows}")
        print(f"Total ASK rows: {ask_rows}")
        print("\nNew files created:")
        print("- dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv")
        print("- dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv")

    except Exception as e:
        print(f"Error during data combination: {e}")
        return False

    return True

if __name__ == "__main__":
    main()