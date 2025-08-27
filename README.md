# DAX Kraut Gap Trading Strategy Backtest

A comprehensive backtesting implementation of the Kraut Gap trading strategy for the DAX index using Python and actual market data.

## Strategy Overview

The Kraut Gap strategy trades in the opposite direction of significant gaps (15+ points) between the closing price of one day and the opening price of the next trading day.

### Key Strategy Rules

- **Gap Threshold**: 15+ points between previous close and current open
- **Trade Direction**: Opposite to gap direction (gap up → short, gap down → long)
- **Entry**: 2 points above/below first 5-minute candle high/low
- **Exit**: 2 points before gap fully closes
- **Stop Loss**: 52 points initially, with dynamic adjustments at 11am GMT
- **Trading Hours**: 8AM-4:30PM GMT (9AM-5:30PM local time)

### 11am GMT Rule Modifications

At 11am GMT, the following rules apply based on current position status:

1. **Rule 2**: If profit ≥10 points → Stop at 50% of current profit
2. **Rule 3**: If profit 0-9 points → Stop tightened to 22 points  
3. **Rule 4**: If loss <22 points → Stop tightened to 22 points
4. **Rule 5**: If loss ≥22 points → Stop set to first 5-min candle after 11am

## Results Summary (July 2025)

- **Total Trades**: 18
- **Win Rate**: 66.7% (12 wins, 6 losses)
- **Total P&L**: +163.2 points
- **Average Win**: 37.1 points
- **Average Loss**: -47.0 points
- **Best Trade**: +98.9 points
- **Target Achievement**: 44.4% of trades hit profit targets

## Project Structure

```
dax-trading-project-3/
├── README.md                           # This file
├── dax_backtest.py                     # Main backtest implementation
├── claude.md                           # Strategy specification document
├── dax_backtest_results.csv            # Trade results in CSV format
├── dax_backtest_results_final.png      # Performance visualization charts
├── backtest_results_final.txt          # Detailed text report
└── dukas_copy/                         # Market data directory
    ├── ASK/
    │   └── DEU.IDXEUR_Candlestick_5_M_ASK_01.07.2025-31.07.2025.csv
    └── BID/
        └── DEU.IDXEUR_Candlestick_5_M_BID_01.07.2025-31.07.2025.csv
```

## Requirements

- Python 3.7+
- pandas
- numpy  
- matplotlib
- seaborn

## Installation

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd dax-trading-project-3
   ```

2. Install required packages:
   ```bash
   pip install pandas numpy matplotlib seaborn
   ```

## Usage

Run the backtest:
```bash
python dax_backtest.py
```

This will generate:
- `dax_backtest_results.csv` - Detailed trade data
- `dax_backtest_results_final.png` - Performance charts  
- Console output with trade-by-trade analysis

## Data Format

The backtest uses 5-minute candlestick data with separate ASK and BID prices:
- **ASK prices**: Used for trade entries
- **BID prices**: Used for trade exits
- **Format**: CSV with columns (Local time, Open, High, Low, Close, Volume)

## Key Features

- ✅ **Proper Bid/Ask Handling**: Uses ASK for entries, BID for exits
- ✅ **Timezone Management**: Correctly handles GMT and local time conversions
- ✅ **11am Rule Engine**: Implements all 5 dynamic stop loss rules
- ✅ **Gap Detection**: Identifies and filters tradeable gaps
- ✅ **Risk Management**: 52-point initial stops with intelligent tightening
- ✅ **Performance Analytics**: Win rate, P&L, and exit reason analysis
- ✅ **Visualization**: Comprehensive charts and trade reports

## Results Files

### CSV Output (`dax_backtest_results.csv`)
Contains 16 columns per trade including:
- Date, gap size, entry/exit prices and times
- Target and stop levels, P&L, win/loss status
- Complete audit trail for each trade

### Charts (`dax_backtest_results_final.png`)
- Individual trade P&L
- Cumulative P&L curve
- Win/Loss distribution
- Gap size vs P&L correlation

### Text Report (`backtest_results_final.txt`)
- Trade-by-trade detailed breakdown
- Summary statistics
- Exit reason analysis

## Strategy Performance

The strategy demonstrates strong performance with:
- **High Win Rate**: 66.7% success rate
- **Positive Expectancy**: +163.2 points over 1 month
- **Effective Risk Management**: No loss exceeded -52 points
- **Target Achievement**: 44.4% of trades reached profit targets

## License

This project is for educational and research purposes. Market data provided by DukascoCopy.

## Disclaimer

Past performance does not guarantee future results. This is a backtesting study and should not be considered investment advice.