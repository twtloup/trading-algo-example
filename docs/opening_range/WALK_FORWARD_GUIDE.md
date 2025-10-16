# Walk-Forward Testing Guide for Gap-Filtered Opening Range Strategy

## Overview

This guide explains how to run and analyze walk-forward validation for the gap-filtered opening range strategy. Walk-forward testing provides out-of-sample validation to prevent overfitting and give realistic performance expectations.

## Configuration

### Default Settings
- **Training Period**: 2 years (24 months)
- **Testing Period**: 1 year (12 months)
- **Roll-Forward**: Quarterly (every 3 months)
- **Windows Created**: ~7 windows (based on available data 2021-2025)

### Window Structure
```
Window 1: Train 2021-01 to 2022-12 → Test 2023-01 to 2023-12
Window 2: Train 2021-04 to 2023-03 → Test 2023-04 to 2024-03
Window 3: Train 2021-07 to 2023-06 → Test 2023-07 to 2024-06
... and so on
```

## Running Walk-Forward Analysis

### Option 1: Windows Batch File (Easiest)
```bash
run_walk_forward_gap_filtered.bat
```

### Option 2: Python Command Line

**Full Analysis** (all windows, 2-4 hours):
```bash
python run_walk_forward_gap_filtered.py
```

**Quick Test** (1 window, ~20 minutes):
```bash
python run_walk_forward_gap_filtered.py --sample 1
```

**Custom Configuration**:
```bash
python run_walk_forward_gap_filtered.py --train-months 18 --test-months 6 --roll-months 3
```

### Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--sample N` | Test with only N windows | All windows |
| `--train-months N` | Training period in months | 24 (2 years) |
| `--test-months N` | Testing period in months | 12 (1 year) |
| `--roll-months N` | Roll-forward period | 3 (quarterly) |

## What Happens During Analysis

### For Each Window:

1. **Optimization Phase** (Training Period)
   - Tests 6,468 parameter combinations
   - Compares gap-filtered vs unfiltered strategies
   - Selects optimal parameters based on Sharpe ratio
   - Duration: ~20-30 minutes per window

2. **Validation Phase** (Testing Period)
   - Applies optimized parameters to out-of-sample data
   - Calculates test metrics (Sharpe, P&L, trades)
   - Measures degradation from in-sample to out-of-sample
   - Evaluates gap filter effectiveness

3. **Results Storage**
   - Saves optimization results for each window
   - Tracks parameter stability
   - Records gap filter impact

## Interpreting Results

### Key Metrics

**Average Out-of-Sample Sharpe Ratio**
- **> 1.0**: Strong performance (PASS)
- **0.5 - 1.0**: Moderate performance
- **< 0.5**: Weak performance (FAIL)

**Performance Degradation**
- **< 20%**: Low degradation (excellent)
- **20-30%**: Moderate degradation (acceptable)
- **> 30%**: High degradation (concerning)

**Profitability Rate**
- **>= 60%**: Consistent (PASS)
- **50-60%**: Moderate consistency
- **< 50%**: Inconsistent (FAIL)

### Validation Verdict

The framework provides an overall verdict:

✅ **VALIDATED**
- Average OOS Sharpe > 1.0
- Degradation < 30%
- Profitable in >= 60% of windows

⚠️ **MARGINAL**
- Average OOS Sharpe > 0.5
- Profitable in >= 50% of windows
- May have higher degradation

❌ **NOT VALIDATED**
- Poor out-of-sample performance
- Strategy likely overfit

## Analyzing Results

After the walk-forward completes, analyze results:

```bash
python analyze_walk_forward_gap_filtered.py
```

This will automatically find the most recent results and generate:

### Output Files

**`aggregate/window_summary.csv`**
- Complete results for all windows
- In-sample and out-of-sample metrics
- Gap filter impact data

**`analysis/performance_statistics.csv`**
- Aggregate statistics
- Mean, median, std dev of metrics
- Profitability breakdown

**`analysis/degradation_analysis.csv`**
- Window-by-window degradation
- Categorization (Low/Moderate/High)

**`analysis/gap_filter_effectiveness.csv`**
- Gap filter impact across time periods
- Trade reduction analysis
- Sharpe improvement tracking

### Visualizations

**`performance_by_window.png`**
- Sharpe ratios (in-sample vs out-of-sample)
- Trade counts per window

**`degradation_analysis.png`**
- Degradation percentage by window
- Distribution histogram

**`gap_filter_effectiveness.png`**
- Sharpe improvement from gap filtering
- Trade reduction impact

**`train_vs_test_scatter.png`**
- Scatter plot of in-sample vs out-of-sample
- Shows prediction accuracy

### Text Report

**`walk_forward_analysis_report.txt`**
- Comprehensive summary
- Validation verdict
- Recommendations

## Gap Filter Analysis

The walk-forward framework specifically tracks gap filter effectiveness:

### Metrics Tracked

1. **Train Sharpe Improvement**: Gap filter benefit in training
2. **Test Sharpe Improvement**: Gap filter benefit in testing (most important)
3. **Trade Reduction**: % fewer trades due to filtering
4. **Beneficial Windows**: How often filtering helps

### Interpretation

**Consistent Benefit**: Gap filter improves OOS Sharpe in most windows
- Indicates filtering rules are robust across time periods
- Strategy is not overfit to specific market conditions

**Inconsistent/Negative**: Gap filter hurts performance
- May indicate rules are too restrictive
- Or that relationship changed over time

## Expected Runtime

- **Sample Test (1 window)**: ~20 minutes
- **Full Analysis (7 windows)**: ~2-3 hours
- **Per Window**:
  - Optimization: ~20-25 minutes (6,468 combinations)
  - Validation: ~1-2 minutes
  - Results saving: <1 minute

## Results Directory Structure

```
results/opening_range/walk_forward_gap_filtered_YYYYMMDD_HHMMSS/
├── windows/
│   ├── window_1/
│   │   └── train_results/        # Full optimization results
│   ├── window_2/
│   └── ...
├── aggregate/
│   ├── window_summary.csv         # All window results
│   └── walk_forward_summary.json  # Configuration & summary
└── analysis/                      # Generated by analysis script
    ├── *.csv                      # Detailed analysis files
    ├── *.png                      # Visualizations
    └── walk_forward_analysis_report.txt
```

## Troubleshooting

### "No valid walk-forward windows created"
- Check data availability
- Verify minimum trade requirements (50 train, 20 test)
- Adjust training/testing periods if data is limited

### "Insufficient data"
- Reduce training period (`--train-months 18`)
- Increase roll-forward period (`--roll-months 6`)

### Long runtime
- Use `--sample N` for quick validation
- Expected: ~20-30 minutes per window

### Import errors
- Ensure you're in the project root directory
- Verify all dependencies are installed

## Next Steps After Walk-Forward

1. **Review Results**
   - Check validation verdict
   - Examine window-by-window performance
   - Analyze gap filter consistency

2. **If VALIDATED**
   - Consider paper trading
   - Run additional robustness checks
   - Test on different instruments

3. **If MARGINAL**
   - Review parameter stability
   - Consider stricter filtering
   - Analyze weak windows

4. **If NOT VALIDATED**
   - Strategy may be overfit
   - Review optimization methodology
   - Consider different parameters or rules

## Best Practices

1. **Don't Cherry-Pick**: Accept the aggregated results, don't exclude "bad" windows
2. **Parameter Stability**: Large variation in optimal parameters suggests instability
3. **Degradation Monitoring**: Consistent high degradation indicates overfitting
4. **Gap Filter Consistency**: Look for consistent benefit, not just average
5. **Market Regime**: Consider if test periods cover different market conditions

## Command Reference

```bash
# Full walk-forward (recommended)
python run_walk_forward_gap_filtered.py

# Quick test (1 window)
python run_walk_forward_gap_filtered.py --sample 1

# Custom configuration
python run_walk_forward_gap_filtered.py --train-months 18 --test-months 6 --roll-months 6

# Analyze most recent results
python analyze_walk_forward_gap_filtered.py

# Analyze specific results
python analyze_walk_forward_gap_filtered.py --results-dir "path/to/results"
```

## Support

For issues or questions:
1. Check this guide first
2. Review error messages carefully
3. Verify data availability and configuration
4. Check that previous optimization completed successfully

---

**Last Updated**: October 2025
**Framework Version**: 1.0
**Compatible With**: Gap-filtered opening range optimizer v1.0
