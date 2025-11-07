# Data Acquisition Guide

## Overview

This framework requires historical market data for the DAX index (DEU.IDXEUR) to run backtests and optimizations. This guide explains how to acquire and format the data.

## Data Requirements

### Format Specifications

- **Instrument:** DAX 40 Index (DEU.IDXEUR)
- **Timeframe:** 5-minute OHLCV candles
- **Period:** Minimum 2-3 years for robust validation (2021-2025 recommended)
- **Timezone:** GMT (framework automatically converts to UK local time)
- **Price Types:** Both BID and ASK data required

### Required Columns

```csv
Gmt time,Open,High,Low,Close,Volume
01.01.2021 00:00:00.000,13718.5,13720.0,13715.0,13718.0,145
01.01.2021 00:05:00.000,13718.0,13722.5,13717.5,13721.0,203
...
```

## Recommended Source: Dukascopy

[Dukascopy Historical Data Portal](https://www.dukascopy.com/swiss/english/marketwatch/historical/)

### Why Dukascopy?

- ✅ Free historical data access
- ✅ High-quality tick and candle data
- ✅ Separate BID/ASK data streams
- ✅ Multiple timeframes available
- ✅ Long historical coverage
- ✅ No API key required for historical data

### Download Instructions

1. **Navigate to Dukascopy Historical Data**
   - Visit: https://www.dukascopy.com/swiss/english/marketwatch/historical/

2. **Select Parameters**
   - **Instrument:** DEU.IDXEUR (DAX 40 Index)
   - **Timeframe:** 5 minutes
   - **Period:** 01.01.2021 - 31.12.2025 (or current date)
   - **Format:** CSV
   - **Type:** Select "BID" first, then download "ASK" separately

3. **Download Both Files**
   - Download: `DEU.IDXEUR_Candlestick_5_M_BID_[dates].csv`
   - Download: `DEU.IDXEUR_Candlestick_5_M_ASK_[dates].csv`

4. **Place Files in Project**
   ```
   dax-trading-project-4/
   └── dukas_copy/
       ├── DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv
       └── DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv
   ```

## Alternative Data Sources

### Interactive Brokers (IBKR)

**Pros:**
- High-quality institutional data
- Direct integration via API
- Real-time and historical data

**Cons:**
- Requires active account
- API complexity
- Subscription fees for extended historical data

### Bloomberg Terminal

**Pros:**
- Professional-grade data quality
- Extensive historical coverage
- Advanced data manipulation tools

**Cons:**
- Expensive (~$2,000/month)
- Requires terminal access
- Export format conversion needed

### Your Broker

Many brokers provide historical data exports:
- Check if your broker offers DAX index data
- Export in CSV format if available
- Ensure timezone is clearly marked (GMT preferred)

## Data Structure Requirements

### Directory Structure

```
dukas_copy/
├── Bid/                    # Optional: organize by price type
│   └── DEU.IDXEUR_Candlestick_5_M_BID_[dates].csv
└── Ask/                    # Optional: organize by price type
    └── DEU.IDXEUR_Candlestick_5_M_ASK_[dates].csv

# Or flat structure (also supported):
dukas_copy/
├── DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv
└── DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv
```

### File Naming Convention

The framework expects files named:
- `*BID*.csv` - Contains bid prices
- `*ASK*.csv` - Contains ask prices

The exact naming can vary, but must include "BID" or "ASK" in the filename.

## Data Validation

### Verify Your Data

After downloading, run the validation script:

```bash
python validate_setup.py
```

This checks:
- ✅ Files exist in correct location
- ✅ Required columns present
- ✅ Data coverage (date range)
- ✅ No missing timestamps (gaps detected)
- ✅ Timezone parsing works correctly
- ✅ Trading hours data available

### Expected Data Volume

For 2021-2025 period (~4 years):
- **Total rows (each file):** ~120,000-130,000 candles
- **Trading days:** ~1,000-1,200 days
- **File size:** ~15-20 MB per file (uncompressed CSV)

### Data Quality Checks

The framework automatically:
1. **Filters to trading hours** (08:00-16:30 UK time)
2. **Handles timezone conversions** (GMT → UK local with BST/GMT awareness)
3. **Detects market gaps** (weekends, holidays, overnight)
4. **Validates OHLC relationships** (High >= Open/Close/Low, etc.)

## Troubleshooting

### Issue: "Data file not found"

**Solution:**
1. Verify files are in `dukas_copy/` directory
2. Check filename contains "BID" or "ASK"
3. Ensure `.csv` extension (not `.txt` or `.dat`)

### Issue: "Timezone parsing error"

**Solution:**
1. Verify timestamp column is named "Gmt time" (case-sensitive)
2. Check format matches: `dd.mm.yyyy HH:MM:SS.mmm`
3. Confirm timezone is GMT/UTC (not local time)

### Issue: "Insufficient data coverage"

**Solution:**
1. Walk-forward validation requires minimum 3 years
2. Download extended date range from Dukascopy
3. Check for gaps in data (missing months/years)

### Issue: "Column names don't match"

**Solution:**
Expected columns (case-sensitive):
```
Gmt time, Open, High, Low, Close, Volume
```

If your source uses different names, update column names in data processor or rename columns:

```python
# Example: Rename columns if needed
df.rename(columns={
    'timestamp': 'Gmt time',
    'open': 'Open',
    # ... etc
}, inplace=True)
```

## Data Privacy & Security

### Important Notes

⚠️ **Do not commit data files to Git repositories**
- Market data may be subject to licensing restrictions
- Large files (>15MB) cause repository bloat
- Use `.gitignore` to exclude `dukas_copy/` directory

⚠️ **Respect data licensing terms**
- Dukascopy data is for personal use
- Commercial redistribution may require licensing
- Check terms of service for your data source

## Using Your Own Data

### Custom Data Format

If using a different data source with different format:

1. **Update data loader** in `src/{strategy}/core/data_processor.py`:

```python
def load_data(self, file_path):
    """Modify this method to match your data format"""
    df = pd.read_csv(file_path)

    # Adjust column names if needed
    df.rename(columns={
        'your_timestamp_column': 'Gmt time',
        # ...
    }, inplace=True)

    # Parse timestamps
    df['Gmt time'] = pd.to_datetime(df['Gmt time'], format='your_format')

    return df
```

2. **Verify timezone handling** matches your data's timezone

3. **Test with validation script** before running full optimization

## Next Steps

After acquiring data:

1. ✅ **Validate setup:** `python validate_setup.py`
2. ✅ **Run tests:** `python run_tests.py`
3. ✅ **Try sample optimization:** Use 3-6 months first
4. ✅ **Full optimization:** Run on complete dataset
5. ✅ **Walk-forward validation:** Test strategy robustness

## Questions?

If you encounter data-related issues:
1. Check data format matches expected structure
2. Verify timezone consistency
3. Review validation script output for specific errors
4. Consult strategy documentation in `docs/{strategy_name}/`

---

**Note:** This guide assumes you're using the framework for educational, research, or personal trading purposes. Always respect data licensing agreements and use caution when applying historical backtests to live trading.
