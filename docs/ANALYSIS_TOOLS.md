# Analysis Tools Documentation

**Created**: 2025-10-22
**Version**: 1.0

## Overview

This document describes three analysis tools for understanding walk-forward optimization results and quickly testing parameter modifications.

### Tools Available

1. **`analyze_full_period_optimization.py`** - Quick parameter exploration (6 min vs 4-6 hours)
2. **`compare_walk_forward_runs.py`** - Compare two walk-forward runs side-by-side
3. **`diagnose_walk_forward_results.py`** - Deep diagnostic analysis of single run

---

## Tool 1: Full-Period Optimization

**File**: `analyze_full_period_optimization.py`

### Purpose

Run optimization on a continuous period (default: recent 18 months) instead of 44 rolling windows.
**Use this for**:
- Quick testing during development (~6 minutes)
- Understanding parameter sensitivity across recent conditions
- Testing if new filters show promise before full walk-forward
- Comparing full-period vs walk-forward ensemble parameters

### Basic Usage

```bash
# Default: Optimize on last 18 months
python analyze_full_period_optimization.py

# Custom period length
python analyze_full_period_optimization.py --months 24

# Specific date range
python analyze_full_period_optimization.py --start-date 2023-01-01 --end-date 2024-06-30
```

### Testing Filters

```bash
# WITH intelligent filters (recommended to test first)
python analyze_full_period_optimization.py --with-filters

# WITHOUT filters (baseline comparison)
python analyze_full_period_optimization.py --no-filters
```

### Advanced Options

```bash
# Custom ensemble settings
python analyze_full_period_optimization.py \
    --months 18 \
    --ensemble-size 15 \
    --min-trades 8 \
    --with-filters
```

### Command-Line Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--months` | int | 18 | Number of recent months to analyze |
| `--start-date` | date | None | Start date (YYYY-MM-DD) |
| `--end-date` | date | None | End date (YYYY-MM-DD) |
| `--with-filters` | flag | False | Enable intelligent filters |
| `--no-filters` | flag | False | Disable filters (baseline) |
| `--ensemble-size` | int | 10 | Top-N parameter sets to ensemble |
| `--min-trades` | float | 10.0 | Minimum trades/month filter |

### Output Files

```
results/opening_range/full_period_[intelligent|baseline]_YYYYMMDD_HHMMSS/
├── multi_phase/
│   ├── phase_2a_core_params.csv         # All 17,248 combinations tested
│   ├── phase_2b_trailing_params.csv     # Trailing stop optimization
│   └── final_optimized_params.json      # Best ensemble parameters
├── trades.csv                            # All trades using ensemble params
└── parameter_analysis.csv                # Top-20 parameter summary
```

### Interpreting Results

#### 1. Final Ensemble Parameters

Shows the optimized parameter set:
```
Final Ensemble Parameters:
  Range Candles: 3
  Entry Offset: 2.45
  Stop Loss: 45
  Risk/Reward: 2.10
  Volatility Filter: medium
  Volume Threshold: 1.42
  Trend Filter: True
  Trailing Type: percentage
```

**Action**: Compare these to walk-forward ensemble parameters. Large differences suggest parameter instability.

#### 2. Performance Metrics

```
Performance Metrics:
  Sharpe Ratio: 0.850
  Total Trades: 387
  Total PnL: 3,245.50
  Win Rate: 38.50%
  Profit Factor: 1.25
  Max Drawdown: -1,200.00
```

**Key metric**: Sharpe Ratio
- **< 0**: Strategy loses money, don't trade
- **0-0.3**: Weak edge, needs improvement
- **0.3-0.5**: Marginal edge, risky
- **> 0.5**: Strong edge, tradeable

#### 3. Top-10 Parameter Sets

```
Top-10 Parameter Sets (Before Ensemble Averaging):
  #1: Sharpe 1.850 | RC:3 EO:2.5 SL:45 RR:2.0
  #2: Sharpe 1.780 | RC:4 EO:2.0 SL:50 RR:1.5
  ...
```

**Use this to**:
- See if top sets cluster around similar values (good = stability)
- Identify if parameters are hitting grid boundaries (need to expand grid)
- Check variability in Sharpe (high variability = overfitting risk)

### Typical Workflow

#### Step 1: Quick Test with Filters

```bash
# Test if filters help on recent 18 months
python analyze_full_period_optimization.py --with-filters
```

**If Sharpe > 0.5**: Filters look promising → proceed to full walk-forward
**If Sharpe < 0.3**: Filters don't help → try different filters or abandon

#### Step 2: Compare to Baseline

```bash
# Run without filters
python analyze_full_period_optimization.py --no-filters

# Compare results
# Check if --with-filters Sharpe > --no-filters Sharpe
```

**If filters improve Sharpe by > 0.2**: Clear benefit
**If filters improve Sharpe by < 0.1**: Marginal benefit, may not hold OOS

#### Step 3: Full Walk-Forward Validation

```bash
# If full-period results look good, validate with walk-forward
python run_walk_forward_intelligent_filters.py
```

### Runtime Expectations

| Dataset Size | Runtime |
|--------------|---------|
| 12 months (~250 days) | ~5 minutes |
| 18 months (~375 days) | ~6-7 minutes |
| 24 months (~500 days) | ~8-9 minutes |

---

## Tool 2: Walk-Forward Comparison

**File**: `compare_walk_forward_runs.py`

### Purpose

Compare two walk-forward runs side-by-side to identify:
- Performance differences (better/worse)
- Window-by-window changes
- Parameter stability differences
- Whether changes are significant

### Basic Usage

```bash
# Compare baseline vs new run
python compare_walk_forward_runs.py \
    --baseline results/opening_range/walk_forward_unfiltered_ensemble_20251021_074044 \
    --new results/opening_range/walk_forward_unfiltered_ensemble_20251022_075737
```

### Advanced Options

```bash
# With detailed window-by-window comparison
python compare_walk_forward_runs.py \
    --baseline <baseline_dir> \
    --new <new_dir> \
    --detailed

# Save report to file (strips color codes)
python compare_walk_forward_runs.py \
    --baseline <baseline_dir> \
    --new <new_dir> \
    --output comparison_report.txt
```

### Command-Line Arguments

| Argument | Type | Description |
|----------|------|-------------|
| `--baseline` | path | Path to baseline walk-forward results directory |
| `--new` | path | Path to new walk-forward results directory |
| `--detailed` | flag | Show detailed window-by-window comparison |
| `--output` | path | Save report to file (optional) |

### Understanding the Output

#### 1. Aggregate Metrics Comparison

```
AGGREGATE METRICS COMPARISON
================================================================================

Out-of-Sample Performance:
  Average OOS Sharpe:
    Baseline: 0.105
    New:      ↓ -0.110 (-0.215, -204.8%)  # RED = worse

  Median OOS Sharpe:
    Baseline: -0.269
    New:      ↑ -0.180 (+0.089, +33.1%)   # GREEN = better
```

**Color coding**:
- 🟢 Green arrows (↑): Improvement
- 🔴 Red arrows (↓): Degradation
- ⚪ White arrows (→): No change

**Interpretation**:
- Average OOS Sharpe is primary metric
- Median OOS Sharpe shows robustness (less affected by outliers)
- Look at BOTH - if average positive but median negative, a few lucky windows are skewing results

#### 2. Degradation (Overfitting)

```
Degradation (Overfitting):
  Average Degradation:
    Baseline: 54.1%
    New:      ↑ 287.8% (+233.7%)  # RED because higher = worse
```

**Interpretation**:
- Degradation = (Train_Sharpe - Test_Sharpe) / Train_Sharpe
- < 30%: Low overfitting ✅
- 30-70%: Moderate overfitting ⚠️
- > 70%: High overfitting ❌

#### 3. Window Distribution

```
Window Distribution:
  Positive OOS Sharpe:
    Baseline: 23/44 (52.3%)
    New:      20/44 (45.5%)
```

**Interpretation**:
- Want >50% of windows positive (random walk = 50%)
- If <50%, strategy has no edge

#### 4. Top 5 Improvements/Degradations (--detailed flag)

```
Top 5 Improvements (New > Baseline):
  Window  5 (21/04/2022): +2.257 → +1.078 (-1.179)
  Window 12 (19/12/2022): +0.450 → +0.890 (+0.440)
  ...

Top 5 Degradations (New < Baseline):
  Window  3 (18/02/2022): +6.362 → +6.842 (+0.480)
  Window  7 (22/06/2022): -5.031 → -4.867 (+0.164)
  ...
```

**Use this to**:
- Identify specific windows to investigate
- Check if degradations are concentrated in specific market conditions
- Verify improvements are spread across multiple windows

#### 5. Assessment & Recommendations

```
ASSESSMENT & RECOMMENDATIONS
================================================================================

Overall Verdict:
  ✗ SIGNIFICANT DEGRADATION
  New strategy shows meaningfully worse out-of-sample performance

Key Observations:
  • Average OOS Sharpe is NEGATIVE (-0.110) - strategy loses money
  • High degradation (288%) - severe overfitting
  • Degradation increased significantly (+234pp) - new approach more overfit

Recommendations:
  1. Investigate why new approach performs worse
     - Check if parameter grid expansion affected ensemble selection
     - Compare parameter distributions between runs
     - Verify data consistency (same CSV files?)
  2. If testing filters, try full-period optimization first
     - Run: python analyze_full_period_optimization.py --with-filters
     - Check if filters improve Sharpe on recent 18 months
  3. Consider reverting to baseline approach if filters don't help
```

**Action items**: Follow the recommendations in order

### Common Comparison Scenarios

#### Scenario 1: Testing New Filters

**Baseline**: `walk_forward_unfiltered_ensemble_YYYYMMDD_HHMMSS`
**New**: `walk_forward_intelligent_filters_YYYYMMDD_HHMMSS`

**What to check**:
- Did avg OOS Sharpe improve by > 0.2? → Filters working
- Did degradation decrease? → Filters reducing overfitting
- Are more windows positive? → Filters adding robustness

#### Scenario 2: Reproducibility Check

**Baseline**: `walk_forward_unfiltered_ensemble_20251021_074044`
**New**: `walk_forward_unfiltered_ensemble_20251022_075737`

**What to check**:
- Results should be nearly identical
- Small differences (< 0.05 Sharpe) are normal due to ensemble averaging randomness
- Large differences suggest:
  - Data changed (CSV files updated)
  - Code bug introduced
  - Parameter grid changed

#### Scenario 3: Parameter Grid Adjustment

**Baseline**: Original parameter ranges
**New**: Expanded or contracted ranges

**What to check**:
- Did expanding grid find better parameters?
- Are optimal parameters still at boundaries?
- Did ensemble stability improve/degrade?

---

## Tool 3: Result Diagnostics

**File**: `diagnose_walk_forward_results.py`

### Purpose

Deep analysis of a SINGLE walk-forward run to identify:
- Why performance is poor
- Which windows are problematic
- Parameter instability patterns
- Overfitting indicators
- Specific recommendations

### Basic Usage

```bash
# Basic diagnosis
python diagnose_walk_forward_results.py \
    --results-dir results/opening_range/walk_forward_unfiltered_ensemble_20251022_075737
```

### Advanced Options

```bash
# Save report to Markdown file
python diagnose_walk_forward_results.py \
    --results-dir <results_dir> \
    --output diagnostic_report.md

# View in browser after generating
python diagnose_walk_forward_results.py \
    --results-dir <results_dir> \
    --output diagnostic.md
# Then open diagnostic.md in VS Code or browser
```

### Command-Line Arguments

| Argument | Type | Description |
|----------|------|-------------|
| `--results-dir` | path | Path to walk-forward results directory |
| `--detailed` | flag | Include extended analysis (reserved for future) |
| `--output` | path | Save report to Markdown file |

### Understanding the Report

#### Section 1: Overall Health Check

```markdown
## 1. Overall Health Check

**Status:** ❌ **FAIL** - Strategy not tradeable
**Explanation:** Strategy shows no reliable edge out-of-sample

### Key Metrics

| Metric | Value | Interpretation |
|--------|-------|----------------|
| Avg OOS Sharpe | -0.110 | ❌ Negative |
| Median OOS Sharpe | -0.180 | ❌ Negative |
| Std Dev OOS Sharpe | 2.850 | ⚠️ High volatility |
| Avg Degradation | 287.8% | ❌ High overfitting |
| Positive Windows | 20/44 (45%) | ❌ Minority |
| Strong Windows (Sharpe>0.5) | 8/44 (18%) | Weak |
```

**Interpretation guide**:

| Status | Criteria | Action |
|--------|----------|--------|
| ✅ PASS | Sharpe > 0.5, Degradation < 50% | Strategy tradeable, proceed with validation |
| ⚠️ CAUTION | Sharpe > 0, Median > 0 | Marginal performance, needs improvement |
| ❌ FAIL | Sharpe ≤ 0 OR Median ≤ 0 | Strategy has no edge, redesign required |

#### Section 2: Problem Window Identification

```markdown
## 2. Problem Window Identification

⚠️ **4 problem categories identified**

### ❌ Extreme Negative OOS Sharpe (< -2.0): 3 windows

- **Window 5** (21/04/2022): Sharpe -2.978
- **Window 7** (22/06/2022): Sharpe -4.867
- **Window 41** (22/04/2025): Sharpe -4.268

### ⚠️ Extreme Degradation (> 200%): 15 windows

These windows show severe overfitting - train performance much better than test.

- **Window 1** (21/12/2021): Train Sharpe -0.120 → Test Sharpe 1.694 (1510% degradation)
- **Window 2** (20/01/2022): Train Sharpe 0.991 → Test Sharpe 2.957 (-198% degradation)
- ...
```

**Use this to**:
- Investigate specific windows with problems
- Check if problems correlate with market conditions (high volatility, trending vs ranging)
- Identify if certain date ranges are consistently problematic

#### Section 3: Parameter Stability Analysis

```markdown
## 3. Parameter Stability Analysis

### Continuous Parameters

| Parameter | Mean | Std Dev | CV | Min | Max | Stability |
|-----------|------|---------|----|----|-----|-----------|
| range_candles | 3.25 | 0.85 | 0.262 | 2.0 | 5.0 | ⚠️ Moderate variation |
| entry_offset | 2.68 | 0.92 | 0.343 | 1.0 | 5.0 | ❌ High variation |
| stop_loss | 47.50 | 12.30 | 0.259 | 25.0 | 80.0 | ⚠️ Moderate variation |
| risk_reward_ratio | 2.15 | 0.68 | 0.316 | 1.0 | 4.0 | ❌ High variation |

### Categorical Parameters

**volatility_filter:**
- ✅ `none`: 24/44 windows (55%)
-    `medium`: 20/44 windows (45%)

**trend_filter:**
- ✅ `False`: 26/44 windows (59%)
-    `True`: 18/44 windows (41%)
```

**Interpretation**:

**Coefficient of Variation (CV)** = Std Dev / Mean
- CV < 0.1: Very stable ✅ (parameters consistent across windows)
- CV 0.1-0.3: Moderate variation ⚠️ (some regime dependency)
- CV > 0.3: High variation ❌ (parameters highly regime-dependent)

**High CV suggests**:
- Strategy performance is regime-dependent
- Parameters optimized for specific conditions don't generalize
- Consider splitting analysis by market regime

**Categorical distribution**:
- If one value dominates (>70%), that's the "true" optimal value
- If split 50/50, parameter choice is unstable (random)
- Middle ground (60/40) suggests mild regime dependency

#### Section 4: Recommendations

Provides specific, prioritized action items based on the diagnosis. Examples:

**For failing strategy (Sharpe < 0)**:
1. Add/adjust filters
2. Test on smaller period first
3. Investigate parameter grid
4. Consider different strategy approach

**For weak strategy (0 < Sharpe < 0.3)**:
1. Test intelligent filters
2. Investigate high-degradation windows
3. Reduce overfitting
4. Address parameter instability

**For promising strategy (Sharpe > 0.5)**:
1. Validate on additional periods
2. Paper trading
3. Fine-tune parameters
4. Risk management

---

## Workflow: Using All Three Tools Together

### Initial Problem: Walk-Forward Results Are Poor

You ran a walk-forward analysis and got disappointing results. Here's the systematic workflow:

#### Step 1: Diagnose the Problem

```bash
python diagnose_walk_forward_results.py \
    --results-dir results/opening_range/walk_forward_unfiltered_ensemble_YYYYMMDD_HHMMSS \
    --output diagnostic.md
```

**Read the report to understand**:
- Is it negative, weak, or just marginal?
- Which windows are problematic?
- Are parameters stable or highly variable?
- What are the specific recommendations?

#### Step 2: Quick Test Solution

Based on diagnosis, test potential fix quickly:

```bash
# If recommendation is "try filters"
python analyze_full_period_optimization.py --months 18 --with-filters

# If recommendation is "expand parameter grid"
# (modify optimizer code, then)
python analyze_full_period_optimization.py --months 18
```

**Check if Sharpe improves** on full-period before committing to 4-6 hour walk-forward.

#### Step 3: Compare to Baseline

If you have an older run to compare against:

```bash
python compare_walk_forward_runs.py \
    --baseline results/opening_range/walk_forward_OLD \
    --new results/opening_range/walk_forward_NEW \
    --detailed \
    --output comparison.txt
```

**Understand**:
- Why did performance change?
- Which windows improved/degraded?
- Is parameter stability better or worse?

#### Step 4: Full Walk-Forward Validation

If full-period results look promising:

```bash
python run_walk_forward_intelligent_filters.py
```

Then repeat Step 1 (diagnose) and Step 3 (compare) on new results.

---

## Common Issues & Solutions

### Issue 1: "Results haven't improved"

**Symptoms**:
- New walk-forward run has similar or worse Sharpe than baseline
- Expected filters to help but they didn't

**Diagnosis**:
```bash
# Compare the two runs
python compare_walk_forward_runs.py \
    --baseline results/opening_range/walk_forward_baseline \
    --new results/opening_range/walk_forward_new \
    --detailed
```

**Likely causes**:
1. **Parameter grid expansion changed ensemble** - Even with filters disabled, expanding from 2,156 to 17,248 combinations changes which sets rank in top-10
2. **Filters not actually improving edge** - Test on full-period first to verify filters help
3. **Data changed** - Check if CSV files were updated between runs

**Solutions**:
- Run full-period optimization with filters: `python analyze_full_period_optimization.py --with-filters`
- If filters don't improve full-period Sharpe, they won't improve walk-forward
- Verify data consistency (check CSV file timestamps)

### Issue 2: "High parameter instability"

**Symptoms**:
- Parameter stability report shows high CV (> 0.3)
- Optimal parameters vary wildly across windows

**Diagnosis**:
```bash
python diagnose_walk_forward_results.py \
    --results-dir results/opening_range/walk_forward_YYYYMMDD_HHMMSS \
    --output diagnostic.md

# Check Section 3: Parameter Stability Analysis
```

**Solutions**:
1. **Regime-based analysis** - Split windows by volatility regime, optimize separately
2. **Increase min_trades filter** - More trades = more stable parameter selection
3. **Larger ensemble** - Average over top-15 or top-20 instead of top-10
4. **Constrain parameter grid** - If parameters hit boundaries, expand; if scattered, contract

### Issue 3: "Strategy profitable in-sample but fails OOS"

**Symptoms**:
- High train Sharpe (> 1.0)
- Low/negative test Sharpe
- High degradation (> 100%)

**Diagnosis**:
```bash
python diagnose_walk_forward_results.py \
    --results-dir results/opening_range/walk_forward_YYYYMMDD_HHMMSS
```

**Likely causes**:
1. **Severe overfitting** - Parameters too tightly optimized to training data
2. **Data snooping** - Look-ahead bias still present (unlikely after timezone fix)
3. **Small sample size** - Not enough trades for reliable optimization

**Solutions**:
1. **Add filters to reduce overfitting** - Volume, trend, volatility regime filters
2. **Increase min_trades filter** - From 10 to 15 or 20 trades/month
3. **Larger training period** - Use 18-month train instead of 12-month
4. **Reduce parameter grid** - Test fewer combinations to reduce overfitting risk

---

## Quick Reference: Tool Selection Guide

| **Goal** | **Tool to Use** | **Runtime** |
|----------|-----------------|-------------|
| Test if filters help quickly | `analyze_full_period_optimization.py --with-filters` | 6 min |
| Understand why results are poor | `diagnose_walk_forward_results.py` | < 1 min |
| Compare two walk-forward runs | `compare_walk_forward_runs.py` | < 1 min |
| Test parameter grid changes | `analyze_full_period_optimization.py` | 6 min |
| Validate strategy robustness | `run_walk_forward_intelligent_filters.py` | 4-6 hours |
| Check specific time period | `analyze_full_period_optimization.py --start-date ... --end-date ...` | 6 min |

---

## Output Directory Structure

### Full-Period Optimization

```
results/opening_range/full_period_[intelligent|baseline]_YYYYMMDD_HHMMSS/
├── multi_phase/
│   ├── phase_2a_core_params.csv         # All combinations (17,248 rows)
│   ├── phase_2b_trailing_params.csv     # Trailing stop tests (~30 rows)
│   └── final_optimized_params.json      # Best ensemble params
├── trades.csv                            # All trades (300-500 trades typically)
└── parameter_analysis.csv                # Top-20 summary
```

### Comparison Report

```
comparison_report.txt (if --output specified)
- Aggregate metrics comparison
- Window-by-window details (if --detailed)
- Assessment & recommendations
```

### Diagnostic Report

```
diagnostic_report.md (if --output specified)
- Overall health check
- Problem window identification
- Parameter stability analysis
- Specific recommendations
```

---

## Best Practices

### 1. Always Start with Full-Period

Before running 4-6 hour walk-forward:
```bash
python analyze_full_period_optimization.py --with-filters
```

If Sharpe < 0.3, don't waste 6 hours on walk-forward - iterate faster.

### 2. Compare Before/After Every Change

After modifying code:
```bash
python compare_walk_forward_runs.py \
    --baseline results/opening_range/walk_forward_before \
    --new results/opening_range/walk_forward_after \
    --detailed
```

This verifies changes have the intended effect.

### 3. Document Your Findings

Save diagnostic reports for future reference:
```bash
python diagnose_walk_forward_results.py \
    --results-dir results/opening_range/walk_forward_YYYYMMDD_HHMMSS \
    --output docs/diagnostics/run_YYYYMMDD.md
```

Build a library of what works and what doesn't.

### 4. Use --detailed Sparingly

The `--detailed` flag generates LOTS of output. Use it when:
- Investigating specific windows
- Understanding pattern of improvements/degradations
- Writing reports

For quick checks, omit `--detailed`.

---

## Troubleshooting

### Tool fails with "Window summary not found"

**Cause**: Results directory doesn't contain required files

**Solution**: Check directory structure:
```bash
ls results/opening_range/walk_forward_YYYYMMDD_HHMMSS/aggregate/
# Should contain: window_summary.csv, walk_forward_summary.json
```

### Colors not displaying in terminal

**Cause**: Terminal doesn't support ANSI color codes (Windows CMD)

**Solution**:
- Use PowerShell instead of CMD
- Or save to file: `--output report.txt`

### Comparison shows huge differences but data is the same

**Cause**: Parameter grid changed (e.g., added filter parameters)

**Solution**: This is expected. Compare:
1. Baseline with old grid (2,156 combinations)
2. New with old grid (2,156 combinations) - should be nearly identical
3. New with new grid (17,248 combinations) - may differ significantly

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-10-22 | Initial documentation |

---

**End of Document**
