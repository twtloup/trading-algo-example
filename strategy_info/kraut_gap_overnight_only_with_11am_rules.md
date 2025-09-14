# Kraut Gap DAX Trading Strategy - Overnight Gaps Only with 11AM Rules

I am working on a backtest for a trading strategy on the DAX index and I need your help running the backtest using the below strategy called the Kraut Gap DAX trading strategy. 

This version focuses specifically on **overnight gaps only** (excludes weekend/holiday gaps) while maintaining all 11AM rule adjustments.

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
- **11:00 AM Rule**: Applied at 11:00 AM UK local time

## Gap Type Filtering
- **OVERNIGHT GAPS ONLY**: This strategy only trades gaps that occur between consecutive trading days (Monday-Friday)
- **EXCLUDED**: Weekend gaps (Friday close to Monday open) and holiday gaps are completely ignored
- **Rationale**: Focus on regular overnight market movements, excluding extended closure periods

## Output Requirements
Alongside the individual trade data, I want you to create charts and a summary of key metrics including Sharpe ratio, win rate, PnL etc. 

**Trade Analysis Output**: One row per trading day where a trade was attempted (gap ≥ 15 points), showing current day opening price, previous day closing price, gap size, entry price, target exit price, stop loss limit, actual exit price, and any other important fields.

Feel free to ask me questions as you run the backtest. I cannot stress how important it is that we begin by running the backtests exactly as per the strategy parameters.

---

## KRAUT GAP DAX Trading Strategy - Overnight Only Version

### Core Rules

**Gap Threshold**: There must be at least a **15 point gap** between the closing price of one day and the opening price of the next trading day for a trade to be triggered.

**Gap Type Filter**: Only **overnight gaps** are traded (consecutive weekday trading sessions). Weekend and holiday gaps are excluded.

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
- **Initial Stop Loss**: Always set at 52 points from entry in the opposite direction to the trade
  - Short trades: `Entry_Price + 52`
  - Long trades: `Entry_Price - 52`

### 11:00 AM UK Time Rules

At 11:00 AM UK time, assess the trade status using the opening price of the 11:00-11:05 candle and apply the following rules:

#### Scenario 3: Trade Not Yet Triggered
- **Rule 1**: Change the stop loss from 52 points to 22 points from entry

#### Scenario 4: Trade Open and In Profit
- **Rule 2**: If position is in 10+ points profit → Tighten stop loss to 50% of current profit from entry
  - Example: Short entry at 100, current price 88 (12 points profit) → New stop loss = 100 - 6 = 94
- **Rule 3**: If position is in ≤9 points profit → Tighten stop loss from 52 to 22 points from entry

#### Scenario 5: Trade Open and In Loss
- **Rule 4**: If loss is <22 points → Tighten stop loss from 52 to 22 points from entry  
- **Rule 5**: If loss is ≥22 points → Tighten stop loss to the high/low of the 11:00-11:05 UK time candle
  - Short positions: Use the HIGH of the 11:00-11:05 candle
  - Long positions: Use the LOW of the 11:00-11:05 candle

*Note: P&L calculations for 11:00 AM rules use the opening price of the 11:00-11:05 candle*

### Price Type Usage Summary
- **Gap Calculation**: MID prices (BID+ASK)/2 for accuracy
- **Entry Triggers**: BID prices for SHORT trades, ASK prices for LONG trades
- **Exit Triggers**: ASK prices for SHORT trades (covering position), BID prices for LONG trades (selling position)
- **Stop Loss Triggers**: ASK prices for SHORT trades (covering position), BID prices for LONG trades (selling position)

### Strategy Focus
- **Target Market Condition**: Regular overnight market gaps between consecutive trading sessions
- **Excluded Scenarios**: Extended market closures (weekends, holidays) which may have different gap characteristics
- **Risk Management**: Full 11AM rule implementation for dynamic stop loss adjustments