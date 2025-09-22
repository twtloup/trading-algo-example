# Kraut Gap Strategy - Parameter Optimization Guide

## Overview

This comprehensive optimization framework systematically tests and optimizes all parameters of your Kraut Gap DAX trading strategy. The system is designed for overnight runs and provides statistical validation of parameter choices.

## Files Created

### 1. `comprehensive_optimizer.py`
The core optimization engine with the following capabilities:
- **Enhanced Backtesting**: Improved trade execution simulation using day's high/low ranges
- **Multi-Parameter Optimization**: Tests thousands of parameter combinations efficiently
- **Risk-Adjusted Metrics**: Sharpe, Sortino, Calmar ratios, maximum drawdown analysis
- **Walk-Forward Analysis**: Tests parameter stability across different time periods
- **Statistical Validation**: Ensures sufficient trade samples for reliable conclusions

### 2. `run_optimization.py`
Interactive launcher with different optimization modes:
- **Quick Test** (5-10 min): Validates optimizer functionality
- **Core Parameters** (30-60 min): Optimizes gap threshold, entry/target offsets, stop loss
- **11AM Rules** (15-30 min): Focuses on 11AM rule parameter optimization
- **Walk-Forward Analysis** (45-90 min): Tests robustness across time periods
- **Full Suite** (3-8 hours): Complete comprehensive optimization + statistical validation
- **Permutation Validation** (30-60 min): Validates existing optimization results

### 3. `permutation_testing.py`
Comprehensive statistical validation module with 5 different permutation tests:
- **Trade Date Shuffling**: Tests if timing matters vs random luck
- **Return Shuffling**: Tests if strategy beats random returns
- **Parameter Randomization**: Tests if optimized params beat random selection
- **Block Bootstrap**: Tests robustness to time structure changes
- **Monte Carlo Stability**: Tests parameter sensitivity to small changes

### 4. `run_optimization.bat`
Windows batch file for easy execution - just double-click to start.

## Parameter Optimization Ranges

Based on CLAUDE.md guidelines, the following parameters are optimized:

### Core Strategy Parameters
- **Gap Threshold**: 8, 10, 12, 15, 18, 20, 22, 25, 30 points
- **Entry Offset**: 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5 points
- **Target Offset**: 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 7, 10 points
- **Initial Stop Loss**: 25, 30, 35, 40, 45, 50, 52, 55, 60, 65, 70, 80 points

### 11AM Rule Parameters
- **Profit Threshold**: 5, 7, 8, 10, 12, 15, 18 points
- **Loss Threshold**: 15, 18, 20, 22, 25, 28, 30 points
- **Tight Stop**: 10, 15, 18, 20, 22, 25, 30, 35 points

## Current Strategy Baseline (for comparison)
- Gap Threshold: 15 points
- Entry Offset: 2 points
- Target Offset: 2 points
- Initial Stop Loss: 52 points
- 11AM Profit Threshold: 10 points
- 11AM Loss Threshold: 22 points
- 11AM Tight Stop: 22 points

## Output Files

All results are saved to timestamped directories (`optimization_results_YYYYMMDD_HHMMSS`):

### Individual Parameter Results
- `gap_threshold_optimization.csv`: Results for each gap threshold value
- `entry_offset_optimization.csv`: Entry offset optimization results
- `target_offset_optimization.csv`: Target offset optimization results
- `initial_stop_loss_optimization.csv`: Stop loss optimization results
- `eleven_am_*_optimization.csv`: 11AM rule parameter results

### Combined Optimization Results
- `core_params_optimization.csv`: Multi-parameter core optimization
- `eleven_am_params_optimization.csv`: Combined 11AM rule optimization
- `final_optimized_params.json`: Best parameter combination found
- `final_optimized_trades.csv`: Individual trades using optimal parameters
- `final_performance_metrics.csv`: Summary performance metrics

### Analysis Files
- `walk_forward_analysis.csv`: Time-based robustness testing
- `individual_parameter_optimization.png`: Visualization of single-parameter results
- `optimized_strategy_performance.png`: Final strategy performance charts

### Permutation Testing Results
- `permutation_test_results.json`: Detailed statistical test results
- `permutation_summary.csv`: Summary of all permutation tests
- `permutation_test_results.png`: Comprehensive test visualizations
- `permutation_summary.png`: Overall validation assessment

## Key Performance Metrics

The optimizer evaluates parameters using multiple metrics:

### Primary Optimization Metric
- **Sharpe Ratio**: Risk-adjusted returns (primary optimization target)

### Additional Metrics Tracked
- **Total P&L**: Absolute profit/loss
- **Win Rate**: Percentage of profitable trades
- **Profit Factor**: Gross profits / Gross losses
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Calmar Ratio**: Annual return / Maximum drawdown
- **Sortino Ratio**: Return / Downside deviation
- **Target/Stop/EOD Rates**: Exit reason distribution

## Optimization Methodology

### Stage 1: Individual Parameter Optimization
- Tests each parameter individually while keeping others at baseline
- Identifies optimal value for each parameter in isolation
- Updates baseline with best values sequentially

### Stage 2: Multi-Parameter Optimization
- **Core Parameters**: Optimizes gap threshold, entry/target offsets, stop loss together
- **11AM Rules**: Optimizes all 11AM rule parameters as a group
- Tests parameter interactions and finds optimal combinations

### Stage 3: Validation & Robustness Testing
- **Final Validation**: Tests complete optimized parameter set
- **Walk-Forward Analysis**: Tests parameter stability across time periods
- **Statistical Significance**: Ensures sufficient sample sizes

### Stage 4: Permutation Testing & Statistical Validation
- **Trade Date Shuffle**: Tests if strategy timing beats random chance (H₀: timing doesn't matter)
- **Return Shuffle**: Tests if returns are skill-based vs random walk (H₀: returns are random)
- **Parameter Randomization**: Tests if optimization beats random parameters (H₀: no optimization benefit)
- **Block Bootstrap**: Tests robustness while preserving time structure (H₀: time clustering matters)
- **Monte Carlo Stability**: Tests parameter sensitivity to small changes (H₀: parameters are unstable)

Each test provides p-values with 95% confidence intervals. Strategy is considered validated if ≥60% of tests show statistical significance (p < 0.05).

## How to Run

### For Overnight Comprehensive Optimization:
1. Double-click `run_optimization.bat` OR run `python run_optimization.py`
2. Select option 5 (Full Comprehensive Suite)
3. Confirm to start overnight run (3-8 hours with statistical validation)
4. Results will be saved automatically with permutation testing

### For Targeted Testing:
- **Option 1**: Quick validation test (5-10 min)
- **Option 2**: Focus on core trading parameters (30-60 min)
- **Option 3**: Optimize only 11AM rules (15-30 min)
- **Option 4**: Test parameter robustness across time (45-90 min)
- **Option 6**: Validate existing optimization results (30-60 min)

## Expected Results

### Optimization Goals
- **Higher Sharpe Ratio**: Better risk-adjusted returns
- **Reduced Maximum Drawdown**: Lower downside risk
- **Improved Win Rate**: More consistent performance
- **Parameter Stability**: Robust across different time periods

### Typical Improvements Expected
- 10-30% improvement in Sharpe ratio
- 5-15% reduction in maximum drawdown
- More stable performance across market conditions
- Better understanding of parameter sensitivity

## Data Requirements

Ensure you have the following data in the `dukas_copy` folder:
- `DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv`
- `DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv`

The optimizer automatically:
- Filters weekends and German market holidays
- Converts to UK timezone for proper trading hours
- Uses 5-minute tick data as specified in CLAUDE.md

## Implementation Notes

### Enhanced Trade Simulation
- Uses day's high/low ranges for realistic exit simulation
- Proper bid/ask execution: LONG uses ASK entry/BID exit, SHORT uses BID entry/ASK exit
- Accurate 11AM rule application using opening prices at exactly 11:00 AM UK time

### Statistical Validation
- Minimum trade samples for reliable optimization
- Parameter sensitivity analysis
- Walk-forward validation to prevent overfitting

### Risk Management Focus
- Emphasizes risk-adjusted metrics over absolute returns
- Maximum drawdown control
- Consistent performance across different market regimes

## Next Steps After Optimization

1. **Review Results**: Analyze the optimized parameters and performance improvements
2. **Validate Findings**: Run additional out-of-sample tests if needed
3. **Implement Changes**: Update your live strategy with optimized parameters
4. **Monitor Performance**: Track real performance against optimized backtest
5. **Periodic Re-optimization**: Re-run optimization quarterly with new data

## Troubleshooting

### Common Issues:
- **Data Loading Errors**: Ensure CSV files are in `dukas_copy` folder with correct names
- **Memory Issues**: For very large datasets, consider using shorter time periods
- **Long Runtime**: Full optimization can take 2-6 hours - this is normal

### Performance Tips:
- Close other applications during optimization
- Ensure sufficient disk space for results (typically 50-100MB)
- Let the optimization run uninterrupted for best results

---

This optimization framework follows the systematic approach outlined in your CLAUDE.md requirements and provides comprehensive parameter testing while maintaining statistical rigor and practical applicability.