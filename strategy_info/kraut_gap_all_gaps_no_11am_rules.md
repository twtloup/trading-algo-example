# Kraut Gap DAX Trading Strategy - All Gaps without 11AM Rules

I am working on a backtest for a trading strategy on the DAX index and I need your help running the backtest using the below strategy called the Kraut Gap DAX trading strategy. 

This version trades **all types of gaps** (overnight, weekend, and holiday gaps) while **removing all 11AM rule adjustments** for a pure gap-fade strategy across all market reopening scenarios.

It is very important that we use only actual market data. I will download this from a reliable source on the internet and add this to the dukas_copy folder. I will add both Bid and Ask price data which needs to be used correctly within the back test as well. I will begin by adding only one month of data, we can move onto testing more data once we have correctly developed the code. 

I need you to create the backtest using the csv files that I upload. Present back all the data on the trade execution so that I can analyse it myself and specifically state the current day opening price, previous day closing price, gap size, entry price, target exit price, stop loss limit, actual exit price, and any other important fields as you see fit. Note as well, in order to execute a trade we need both the current day and previous day's data. When looking at the previous day's price on a Monday, you must take the closing price of the previous Friday to calculate the gap. Always use the last available weekday trading day's close for gap calculations - weekends and public holidays can be ignored.

## Data Format
- Separate CSV files for bid and ask data in the dukas_copy folder
- File names will contain either "BID" or "ASK" 
- Column names: Gmt time, Open, High, Low, Close, Volume
- Data is provided in GMT timezone

## German Market Holiday Handling
- German market holidays are automatically identified and excluded from trading days
- Standard German holidays include: New Year's Day, Good Friday, Easter Monday, Labour Day, Christmas Eve, Christmas Day, Boxing Day, New Year's Eve
- When calculating gaps, the system uses the last available trading day's close (excluding weekends and German holidays)
- This ensures accurate gap calculations when markets reopen after extended closures

## Market Hours & Timing
- **Trading Hours**: 08:00-16:30 UK local time (adjusts automatically for BST/GMT)
- **Market Opening**: Determined by the opening price at 08:00 UK time
- **Market Closing**: Determined by the closing price of the 16:25-16:30 UK time candle
- **First 5-Minute Candle**: 08:00-08:05 UK time
- **No 11:00 AM Rules**: No intraday stop loss adjustments are applied

## Gap Type Inclusion
- **ALL GAPS TRADED**: This strategy trades all types of gaps:
  - **Overnight gaps**: Between consecutive weekday trading sessions
  - **Weekend gaps**: Friday close to Monday open
  - **Holiday gaps**: Before and after German market holidays
- **Rationale**: Capture gap-fade opportunities across all market reopening scenarios

## Output Requirements
Alongside the individual trade data, I want you to create charts and a summary of key metrics including Sharpe ratio, win rate, PnL etc. 

**Trade Analysis Output**: One row per trading day where a trade was attempted (gap ≥ 15 points), showing current day opening price, previous day closing price, gap size, entry price, target exit price, stop loss limit, actual exit price, and any other important fields.

Feel free to ask me questions as you run the backtest. I cannot stress how important it is that we begin by running the backtests exactly as per the strategy parameters.

---

## KRAUT GAP DAX Trading Strategy - All Gaps, No 11AM Rules

### Core Rules

**Gap Threshold**: There must be at least a **15 point gap** between the closing price of one day and the opening price of the next trading day for a trade to be triggered.

**Gap Type Filter**: **All gap types** are traded including overnight, weekend, and holiday gaps.

**Gap Calculation**: Gaps are calculated using MID prices (BID+ASK)/2 for improved accuracy:
`Gap = Current_Day_Open_Mid - Previous_Day_Close_Mid`

*Note: BID-only gap is also calculated for comparison purposes*

**Trade Direction**: Trading is in the opposite direction to the gap
- Positive gap (price gapped up) → Trade SHORT
- Negative gap (price gapped down) → Trade LONG

### Entry Rules
- **Short Trade**: Entry is 2 points below the low of the first 5-minute candle (08:00-08:05 UK time)
- **Long Trade**: Entry is 2 points above the high of the first 5-minute candle (08:00-08:05 UK time)

### Exit Rules
- **Target Exit**: 2 points before the gap has fully closed
  - For short trades: `Previous_Day_Close_Mid + 2`
  - For long trades: `Previous_Day_Close_Mid - 2`

### Stop Loss Rules
- **Fixed Stop Loss**: Always set at 52 points from entry in the opposite direction to the trade
  - Short trades: `Entry_Price + 52`
  - Long trades: `Entry_Price - 52`
- **No Adjustments**: Stop loss remains fixed throughout the entire trading day
- **No 11AM Rules**: No intraday stop loss modifications are applied

### Price Type Usage Summary
- **Gap Calculation**: MID prices (BID+ASK)/2 for accuracy
- **Entry Triggers**: BID prices for SHORT trades, ASK prices for LONG trades
- **Exit Triggers**: ASK prices for SHORT trades (covering position), BID prices for LONG trades (selling position)
- **Stop Loss Triggers**: ASK prices for SHORT trades (covering position), BID prices for LONG trades (selling position)

### Strategy Focus
- **Target Market Condition**: All gap scenarios including regular overnight moves, weekend gaps, and post-holiday reopening gaps
- **Comprehensive Coverage**: Tests gap-fade hypothesis across all market reopening conditions
- **Risk Management**: Simple fixed stop loss at 52 points, no dynamic adjustments
- **Strategy Philosophy**: Pure gap-fade strategy without time-based risk management modifications, applied universally to all gap types