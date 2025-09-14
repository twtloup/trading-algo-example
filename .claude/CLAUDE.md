# Kraut Gap DAX Trading Strategy - Backtest Requirements

I am working on a backtest for a trading strategy on the DAX index. The core strategy details are contained in the strategy_info folder.

It is very important that we use only actual market data. I will download this from a reliable source on the internet and add this to the dukas_copy folder. I will add both Bid and Ask price data which needs to be used correctly within the back test as well. I will begin by adding only one month of data, we can move onto testing more data once we have correctly developed the code.

I need you to create the backtest using the csv files that I upload. Present back all the data on the trade execution so that I can analyse it myself and specifically state the current day opening price, previous day closing price, gap size, entry price, target exit price, stop loss limit, actual exit price, and any other important fields as you see fit. Note as well, in order to execute a trade we need both the current day and previous day's data. When looking at the previous day's price on a Monday, you must take the closing price of the previous Friday to calculate the gap. Always use the last available weekday trading day's close for gap calculations - weekends and public holidays can be ignored.

## Data Format
- Separate CSV files for bid and ask data in the dukas_copy folder
- File names will contain either "BID" or "ASK"
- Column names: Gmt time, Open, High, Low, Close, Volume
- Data is provided in GMT timezone

## Market Hours & Timing
- **Trading Hours**: 08:00-16:30 UK local time (adjusts automatically for BST/GMT)
- **Market Opening**: Determined by the opening price at 08:00 UK time
- **Market Closing**: Determined by the closing price of the 16:25-16:30 UK time candle
- **First 5-Minute Candle**: 08:00-08:05 UK time
- **11:00 AM Rule**: Applied at 11:00 AM UK local time

## Output Requirements
Alongside the individual trade data, I want you to create charts and a summary of key metrics including Sharpe ratio, win rate, PnL etc.

**Trade Analysis Output**: One row per trading day where a trade was attempted (gap ≥ 15 points), showing current day opening price, previous day closing price, gap size, entry price, target exit price, stop loss limit, actual exit price, and any other important fields.

Feel free to ask me questions as you run the backtest. I cannot stress how important it is that we begin by running the backtests exactly as per the strategy parameters.

---

## Strategy Optimization Framework

As I develop these trading strategies further, I need guidance on systematic optimization approaches. The following framework should be used to help me understand and implement proper optimization techniques:

### 1. Parameter Optimization Areas
- **Gap Threshold**: Currently 15 points - test ranges (10-25 points)
- **Entry Offset**: Currently 2 points from first candle high/low - test ranges (1-5 points)
- **Target Offset**: Currently 2 points before gap closure - test ranges (1-10 points)
- **Initial Stop Loss**: Currently 52 points - test ranges (30-80 points)
- **11AM Rule Thresholds**: Profit/loss levels for stop adjustments (currently 10pts profit, 22pts loss)
- **Time-based Rules**: Entry cutoff times, rule application times

### 2. Optimization Methodology
- **Walk-forward Analysis**: Train on historical periods, test on out-of-sample data
- **Parameter Sensitivity**: Test robustness across parameter ranges
- **Market Regime Analysis**: Performance across different market conditions
- **Statistical Significance**: Ensure sufficient sample sizes for reliable conclusions

### 3. Risk Management Optimization
- **Position Sizing**: Fixed vs dynamic position sizing methods
- **Maximum Drawdown**: Optimize parameters to control downside risk
- **Risk-adjusted Returns**: Sharpe ratio, Calmar ratio optimization
- **Correlation Analysis**: How strategy performs in different market environments

### 4. Validation Framework
- **Out-of-Sample Testing**: Reserve 20-30% of data for final validation
- **Monte Carlo Analysis**: Randomize trade order to test consistency
- **Robustness Testing**: Small parameter changes should not dramatically affect results
- **Transaction Cost Impact**: Include realistic spreads and slippage

### 5. Implementation Guidelines
When implementing optimization:
1. Start with single parameter optimization before multi-parameter
2. Use proper train/test splits to avoid overfitting
3. Focus on risk-adjusted metrics, not just total returns
4. Document all parameter changes and rationale
5. Test parameter stability across different time periods
6. Consider practical implementation constraints (liquidity, execution)

This framework should guide the systematic improvement of the Kraut Gap strategy while maintaining statistical rigor and practical applicability.