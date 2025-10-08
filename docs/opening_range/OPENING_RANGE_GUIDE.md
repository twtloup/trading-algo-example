# Opening Range Breakout Strategy - User Guide

## 📋 Table of Contents
1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Strategy Logic](#strategy-logic)
4. [Optimization Approach](#optimization-approach)
5. [Running the Optimization](#running-the-optimization)
6. [Understanding Results](#understanding-results)
7. [Advanced Usage](#advanced-usage)
8. [Troubleshooting](#troubleshooting)

---

## Overview

The Opening Range Breakout strategy is an intraday DAX trading system that:
1. Forms a range from the first N 5-minute candles (08:00 UK time)
2. Trades breakouts beyond this range with defined risk parameters
3. Uses comprehensive trailing stop mechanisms to lock in profits
4. Records gap information for analysis (no filtering)
5. Takes FIRST breakout (LONG or SHORT) regardless of gap direction

### Key Features
- **Multi-Period Range Formation**: Test 2-5 candle ranges (10-25 minutes)
- **3 Trailing Stop Types**: None, fixed distance, percentage-based
- **2-Phase Optimization**: Isolate impact of core params and trailing stops
- **Both Directions**: Trades breakouts in BOTH LONG and SHORT directions
- **Gap Analysis**: Records gap size/direction for post-analysis
- **Statistical Validation**: Walk-forward analysis + permutation tests
- **Realistic Simulation**: Separate BID/ASK price feeds for accurate spread modeling

---

## Quick Start

### Running a Sample Optimization (6 months)
```bash
# Windows
run_opening_range_optimization.bat --sample

# Linux/Mac
python run_opening_range_optimization.py --sample
```

### Running Full Optimization (3+ years)
```bash
# Windows
run_opening_range_optimization.bat

# Linux/Mac
python run_opening_range_optimization.py
```

### Expected Runtime
- **Sample mode (6 months)**: 10-20 minutes
- **Full dataset (3+ years)**: 4-8 hours

---

## Strategy Logic

### 1. Range Formation
- **Time**: First N candles starting 08:00 UK time
- **Price Source**: MID prices (average of BID and ASK)
- **Range High**: Highest MID high of first N candles
- **Range Low**: Lowest MID low of first N candles

**Example**: With `range_candles = 3`:
```
08:00 - Candle 1: MID High = 18,020, MID Low = 18,010
08:05 - Candle 2: MID High = 18,025, MID Low = 18,015
08:10 - Candle 3: MID High = 18,030, MID Low = 18,012
→ Range High = 18,030, Range Low = 18,010
```

### 2. Entry Signal
- **LONG**: ASK price breaks (Range High + entry_offset) points
- **SHORT**: BID price breaks (Range Low - entry_offset) points
- **Frequency**: Only ONE trade per day (first breakout)
- **Window**: From range completion until 16:30 UK time

**Entry Price Simulation**:
- LONG: Pay ASK price (realistic buy price including spread)
- SHORT: Receive BID price (realistic sell price)

### 3. Exit Logic

#### Fixed Target/Stop
- **Target**: entry_price ± (stop_loss × risk_reward_ratio)
- **Stop**: entry_price ± stop_loss points

#### Trailing Stop (Optional)
**Type 1: Fixed Distance**
- Activate when profit reaches `trailing_activation × stop_loss`
- Trail stop by `trailing_distance` points from extreme price
- LONG: Stop = highest_high_since_entry - trailing_distance
- SHORT: Stop = lowest_low_since_entry + trailing_distance

**Type 2: Percentage**
- Activate when profit reaches threshold
- Trail stop by `trailing_percentage`% of current price

**Type 3: None**
- Fixed target and stop only (no trailing)

#### End of Day
- Close any open position at 16:30 UK time

### 4. Gap Information (Recorded, NOT Filtered)
- **Gap Calculation**: Current day open (08:00) - Previous day close (16:30)
- **Gap Direction**: UP (positive gap) or DOWN (negative gap)
- **Recording**: All trades record gap_size and gap_direction
- **NO FILTERING**: Strategy takes ALL breakouts regardless of gap
- **Purpose**: Post-analysis to study correlation between gaps and performance

---

## Optimization Approach

### 2-Phase Optimization

#### Phase 2A: Core Parameters (NO Trailing)
**Parameters Tested**: ~2,044 combinations
- `range_candles`: 2, 3, 4, 5
- `entry_offset`: 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0 points
- `stop_loss`: 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80 points
- `risk_reward_ratio`: 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0

**Output**: Best core parameter combination

#### Phase 2B: Trailing Stop Parameters
**Parameters Tested**: ~360 combinations (using best core from 2A)
- `trailing_type`: 'none', 'fixed_distance', 'percentage'
- `trailing_activation`: 0.5, 1.0, 1.5 (× stop_loss)
- `trailing_distance`: 15, 20, 25, 30, 35, 40 points
- `trailing_percentage`: 0.5, 0.75, 1.0, 1.25, 1.5 %

**Output**: Final optimized strategy parameters

**Note**: Gap information is always recorded but NOT used for filtering.
All strategies take FIRST breakout (LONG or SHORT) regardless of gap.

---

## Running the Optimization

### Command Line Options

```bash
python run_opening_range_optimization.py [OPTIONS]
```

**Options**:
- `--sample`: Use 6 months of data (fast testing)
- `--skip-validation`: Skip walk-forward and permutation testing
- `--skip-visualization`: Skip chart generation

### Example Workflows

**1. Quick Test (Development)**
```bash
python run_opening_range_optimization.py --sample --skip-validation
# Runtime: ~5-10 minutes
```

**2. Full Optimization (No Validation)**
```bash
python run_opening_range_optimization.py --skip-validation
# Runtime: ~2-3 hours
```

**3. Complete Pipeline (Production)**
```bash
python run_opening_range_optimization.py
# Runtime: ~4-8 hours
```

---

## Understanding Results

### Directory Structure
```
results/opening_range/opening_range_results_YYYYMMDD_HHMMSS/
├── multi_phase/
│   ├── phase_2a_core_params.csv          # All core parameter combinations
│   ├── phase_2b_trailing_params.csv      # All trailing combinations (FINAL)
│   └── final_optimized_params.json       # Best parameters found
├── trades/
│   ├── final_optimized_trades.csv        # Individual trade details
│   └── final_performance_metrics.csv     # Summary statistics
├── validation/ (if validation run)
│   ├── permutation_test_results.json     # Statistical test results
│   └── permutation_summary.csv           # Test summary
├── walk_forward/ (if walk-forward run)
│   ├── walk_forward_core_only.csv        # Core params only validation
│   └── walk_forward_with_trailing.csv    # Core + trailing validation
└── visualizations/
    ├── phase_comparison.png              # Compare optimization phases
    ├── equity_curve_and_drawdown.png     # Cumulative P&L and drawdown
    ├── trailing_stop_analysis.png        # Trailing effectiveness
    └── monthly_returns_heatmap.png       # Monthly performance
```

### Key Files to Review

**1. final_optimized_params.json**
```json
{
  "range_candles": 3,
  "entry_offset": 2.5,
  "stop_loss": 50,
  "risk_reward_ratio": 2.0,
  "trailing_type": "fixed_distance",
  "trailing_activation": 1.0,
  "trailing_distance": 25,
  "sharpe_ratio": 1.45,
  "total_pnl": 2847.50,
  "win_rate": 52.3,
  "total_trades": 186
}
```

**2. final_optimized_trades.csv**
Columns:
- `date`, `weekday`, `direction` (LONG/SHORT)
- `prev_day_close`, `current_day_open` (MID prices)
- `range_candles`, `entry_offset` (optimized parameters)
- `range_high`, `range_low`, `range_size`
- `gap_size`, `gap_direction`
- `entry_price`, `stop_price`, `target_price`, `exit_price`
- `exit_reason` (TARGET, STOP_LOSS, TRAILING_STOP, END_OF_DAY)
- `pnl`, `trailing_activated`
- `highest_high_reached` (LONG) / `lowest_low_reached` (SHORT)

**3. final_performance_metrics.csv**
Key metrics:
- **Sharpe Ratio**: Risk-adjusted return (annualized)
- **Total P&L**: Cumulative profit/loss in points
- **Win Rate**: Percentage of profitable trades
- **Profit Factor**: Gross profit / gross loss
- **Max Drawdown**: Largest peak-to-trough decline

### Performance Interpretation

**Sharpe Ratio Guidance**:
- `< 0`: Strategy loses money on average
- `0 - 0.5`: Weak performance
- `0.5 - 1.0`: Acceptable performance
- `1.0 - 2.0`: Good performance
- `> 2.0`: Excellent performance (verify for overfitting!)

**Validation Checks**:
1. **Walk-Forward**: Out-of-sample Sharpe should be > 0
2. **Permutation Tests**: ≥60% of tests should pass (3/5)
3. **Parameter Stability**: Similar performance across different time periods

---

## Advanced Usage

### Testing Individual Modules

**Data Processor**:
```python
from src.opening_range.core.data_processor import OpeningRangeDataProcessor

processor = OpeningRangeDataProcessor()
data = processor.load_and_preprocess(sample_months=3)
print(f"Loaded {len(data)} trading days")
```

**Constraint Validator**:
```python
from src.opening_range.optimization.constraints import validate_opening_range_constraints

params = {'range_candles': 3, 'entry_offset': 2.0, 'stop_loss': 50, 'risk_reward_ratio': 2.0}
is_valid, reason = validate_opening_range_constraints(params)
print(f"Valid: {is_valid}, Reason: {reason}")
```

**Trailing Stop Manager**:
```python
from src.opening_range.core.trailing_stop_manager import TrailingStopManager, TrailingStopConfig

config = TrailingStopConfig(
    trailing_type='fixed_distance',
    trailing_activation=1.0,
    trailing_distance=25.0
)
manager = TrailingStopManager(config)
```

### Custom Parameter Ranges

Edit `src/opening_range/optimization/opening_range_optimizer.py`:

```python
# In phase_2a_core_params() method:
range_candles_values = [2, 3, 4, 5, 6]  # Add 6 candles (30 min range)
entry_offset_values = [1.0, 2.0, 3.0]   # Reduce granularity
```

### Running Specific Phases Only

```python
from src.opening_range.optimization.opening_range_optimizer import OpeningRangeOptimizer

optimizer = OpeningRangeOptimizer(processor, config)

# Run only Phase 2A
best_core, results_2a = optimizer.phase_2a_core_params()

# Run only Phase 2B (requires best_core from 2A)
best_trailing, results_2b = optimizer.phase_2b_trailing_params(best_core)
```

---

## Troubleshooting

### Issue: "No such file or directory: dukas_copy/..."
**Solution**: Ensure DAX data files exist in `dukas_copy/` directory
```
dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv
dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv
```

### Issue: Optimization running very slowly
**Solutions**:
1. Use `--sample` mode for testing
2. Reduce parameter ranges in optimizer code
3. Use `--skip-validation` to skip time-consuming tests

### Issue: Memory errors
**Solutions**:
1. Close other applications
2. Use sample mode: `--sample`
3. Reduce chunk size in data_processor.py (line 524):
   ```python
   chunk_size = 25000  # Reduce from 50000
   ```

### Issue: "ModuleNotFoundError"
**Solution**: Install required packages
```bash
pip install pandas numpy matplotlib seaborn scipy tqdm pytz psutil
```

### Issue: Trailing stop never activates
**Check**:
1. `trailing_activation` threshold is achievable
2. Trades reaching profit targets before activation
3. Review `trailing_activated` column in trades CSV

---

## Best Practices

### 1. Start with Sample Mode
Always test with `--sample` first to verify everything works before running full optimization.

### 2. Review Constraint Violations
Check logs for "INVALID" parameter combinations - these indicate violated mathematical constraints.

### 3. Compare Phases
Review phase comparison chart to see if trailing stops actually improve performance.

### 4. Validate Results
Always run walk-forward and permutation tests on production parameters to ensure robustness.

### 5. Monitor Trailing Stop Usage
Check the `trailing_activated` rate in results. If very low (<10%), trailing parameters may need adjustment.

---

## Parameter Guidelines

### Range Candles
- **2-3 candles** (10-15 min): Narrow ranges, more breakouts, higher frequency
- **4-5 candles** (20-25 min): Wider ranges, fewer breakouts, potentially stronger signals

### Entry Offset
- **Small (1-2 points)**: Earlier entries, more trades, more false breakouts
- **Large (4-5 points)**: Later entries, fewer trades, stronger confirmation

### Stop Loss
- **Tight (25-40 points)**: Lower risk per trade, higher win rate needed
- **Wide (60-80 points)**: Higher risk per trade, lower win rate acceptable

### Risk/Reward Ratio
- **Conservative (1.0-1.5)**: Easier to achieve, lower profit per winner
- **Aggressive (2.5-4.0)**: Harder to achieve, higher profit per winner

### Trailing Activation
- **Early (0.5× stop)**: Activates sooner, may stop out prematurely
- **Late (1.5× stop)**: Activates later, locks in more profit but less frequently

---

## Next Steps

After completing optimization:
1. Review results in `results/opening_range/` directory
2. Analyze trades in Excel/Python for deeper insights
3. Test on forward data (not used in optimization)
4. Consider paper trading before live implementation
5. Monitor performance and re-optimize periodically

---

## Support

For questions or issues:
1. Check `IMPLEMENTATION_STATUS.md` for technical details
2. Review `PROJECT_STRUCTURE.md` for project overview
3. Examine Kraut Gap optimizer (`src/kraut_gap/`) as reference pattern

---

**Last Updated**: 2025-10-08
**Version**: 2.0
**Author**: Trading Optimization Framework
