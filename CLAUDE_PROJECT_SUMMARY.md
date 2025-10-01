# Kraut Gap DAX Trading Strategy - Project Summary

**Last Updated:** 2025-09-30
**Project Status:** Walk-Forward Validation Complete - Strategy FAILED validation testing

---

## Executive Summary

This project implements a gap-trading strategy on the DAX index with comprehensive backtesting and validation framework. **Critical Finding:** Walk-forward analysis revealed the strategy is **overfit and unprofitable** on out-of-sample data, despite appearing profitable during in-sample optimization.

### Validation Results (September 2025):
- **Average In-Sample Sharpe:** 0.438 (appears profitable during training)
- **Average Out-of-Sample Sharpe:** -1.027 (unprofitable on unseen data)
- **Performance Degradation:** +335% (catastrophic collapse)
- **Verdict:** **FAIL** - Strategy not recommended for live trading

All three walk-forward windows showed consistent pattern: profitable during training, losses during out-of-sample testing. This confirms classic overfitting with no genuine predictive edge.

---

## Current Implementation Status

### Core Backtesting Engine ✅ COMPLETE
**Location:** `src/kraut_gap/optimization/enhanced_optimizer.py`

**Features:**
- Smart data loading (24.8% efficiency - trading hours only)
- Vectorized strategy execution (5-10x speedup via NumPy/Numba)
- Risk management integration
- Statistical validation suite (5 tests)
- Bayesian parameter optimization (Optuna TPESampler)

**Critical Bug Fixed (Sept 2025):** Entry trigger logic was checking if first candle triggered entry, but entry_trigger was calculated as `first_candle + offset` (mathematically impossible: asking "is X >= X+2?"). Now scans ALL candles during the day for entry trigger. This bug caused zero trades to execute despite 115 qualifying gaps in test data.

### Walk-Forward Optimization Framework ✅ COMPLETE

**Implementation Date:** September 30, 2025

A comprehensive validation framework preventing overfitting through multiple independent validation techniques:

#### 1. Walk-Forward Analyzer
**File:** `src/kraut_gap/optimization/walk_forward_optimizer.py` (680 lines)

**Features:**
- Time-based train/test splits with strict temporal separation
- No data leakage: test data never used during optimization
- Progressive parameter optimization across expanding windows
- Performance degradation tracking
- Parameter stability assessment (Coefficient of Variation)

**Configuration:**
- Train period: 2 years
- Test period: 1 year
- Window type: Expanding
- Optimization trials: 50 Bayesian trials per window

**Windows Created:**
- Window 1: Train 2021-2022 (514 days) → Test 2023 (251 days)
- Window 2: Train 2022-2023 (504 days) → Test 2024 (251 days)
- Window 3: Train 2023-2024 (502 days) → Test 2025 (166 days)

#### 2. Time-Based Cross-Validation
**File:** `src/kraut_gap/optimization/time_based_cv.py` (650 lines)

**Features:**
- Multiple overlapping train/test splits
- Temporal ordering preserved (no shuffling)
- Consistency assessment across different market regimes
- Independent validation of walk-forward results

**Configuration:**
- Number of splits: 5
- Test period: 6 months per split
- Minimum train period: 12 months
- Overlap: 3 months between splits

#### 3. Parameter Stability Analyzer
**File:** `src/kraut_gap/optimization/stability_analyzer.py` (550 lines)

**Features:**
- Coefficient of Variation (CV) calculation per parameter
- Parameter drift detection using linear trend analysis (Mann-Kendall test)
- Correlation matrix for parameter relationships
- Stability grading system (A/B/C/D/F)
- Recommended parameter ranges (mean ± 1 std)

**Stability Thresholds:**
- Grade A (Excellent): CV < 0.10
- Grade B (Good): CV < 0.20
- Grade C (Acceptable): CV < 0.30
- Grade D (Poor): CV < 0.50
- Grade F (Very Unstable): CV >= 0.50

#### 4. Monte Carlo Validator
**File:** `src/kraut_gap/optimization/monte_carlo_validator.py` (600 lines)

**Tests:**
- **Trade Sequence Permutation** (1000 iterations): Tests if performance is due to strategy logic or lucky sequencing
- **Parameter Perturbation** (±5%, 100 iterations): Tests sensitivity to small parameter changes
- **Bootstrap Resampling** (500 iterations): Estimates confidence intervals for performance metrics

**Purpose:** Determines if results are statistically significant or could be attributed to randomness.

#### 5. Comprehensive Reporter
**File:** `src/kraut_gap/optimization/walk_forward_reporter.py` (450 lines)

**Outputs:**
- Executive summary (Markdown)
- Integrated analysis across all validation components
- Final trading recommendation with overall scoring (0-100)
- CSV/JSON exports for further analysis
- Parameter evolution tracking
- Window-by-window detailed results

---

## Walk-Forward Validation Results - September 2025

### Performance Summary by Window:

| Window | Period | Train Sharpe | Train Trades | Test Sharpe | Test Trades | Degradation |
|--------|--------|--------------|--------------|-------------|-------------|-------------|
| 1 | 2021-2022 → 2023 | **+0.735** | 203 | **-0.810** | 84 | +210% |
| 2 | 2022-2023 → 2024 | **+0.093** | 197 | **-0.703** | 88 | +853% |
| 3 | 2023-2024 → 2025 | **+0.485** | 147 | **-1.569** | 75 | +424% |
| **Avg** | | **+0.438** | 182 | **-1.027** | 82 | **+335%** |

### Parameter Instability Detected:

| Parameter | Window 1 | Window 2 | Window 3 | CV Score | Status |
|-----------|----------|----------|----------|----------|--------|
| gap_threshold | 40 | 37 | 50 | 0.16 | ✅ Stable |
| entry_offset | 0.53 | 6.54 | 2.99 | 0.90 | ❌ **UNSTABLE** |
| target_offset | 0.84 | -4.94 | 0.73 | -2.95 | ❌ **HIGHLY UNSTABLE** |
| initial_stop_loss | 48 | 28 | 30 | 0.31 | ✅ Acceptable |

### Critical Findings:

1. **Consistent Out-of-Sample Losses:** All three forward periods showed negative Sharpe ratios
2. **Massive Degradation:** Average 335% performance collapse from training to testing
3. **Parameter Instability:** `target_offset` parameter varies wildly (-4.94 to +0.84), indicating no stable optimal value exists
4. **Classic Overfitting Pattern:** Good training performance masking complete lack of genuine predictive edge

### Interpretation:

The strategy **curve-fits** to historical data but has **no predictive power** on unseen data. The Bayesian optimizer finds parameters that work well on training data, but these parameters fail catastrophically when applied to future periods.

**Key Insight:** This is exactly what proper walk-forward validation is designed to detect - distinguishing between genuine edge and statistical noise/overfitting.

---

## Data Infrastructure

### Market Data Specifications
- **Source:** Dukascopy 5-minute candle data (2021-2025)
- **Location:** `dukas_copy/` directory
- **Files:**
  - `DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv` (121,849 rows)
  - `DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv` (121,849 rows)
- **Columns:** Gmt time, Open, High, Low, Close, Volume
- **Timezone:** GMT (automatically converted to UK local time for strategy execution)
- **Coverage:** 1,183 trading days

### Data Processing
- **Smart Loading:** Only loads trading hours (08:00-16:30 UK time) = 24.8% efficiency
- **Gap Calculations:** Uses last available weekday close (handles weekends/holidays correctly)
- **Market Opening:** Determined by 08:00 UK time opening price
- **Market Closing:** Determined by 16:25-16:30 UK time candle close
- **11:00 AM Rule:** Applied at 11:00 AM UK local time (BST/GMT aware)

---

## Usage

### Run Walk-Forward Analysis
```bash
python run_walk_forward.py
```

**Output Location:** `walk_forward_results_YYYYMMDD_HHMMSS/`

**Generated Files:**
- `walk_forward_summary.json` - Complete results with all metrics
- `parameter_evolution.csv` - Parameter values across windows
- Detailed window-by-window analysis

### Run Time-Based Cross-Validation
```bash
python src/kraut_gap/optimization/time_based_cv.py
```

### Run Parameter Stability Analysis
```python
from kraut_gap.optimization.stability_analyzer import ParameterStabilityAnalyzer
from kraut_gap.optimization.walk_forward_optimizer import WalkForwardOptimizer

# Run walk-forward first
wf_optimizer = WalkForwardOptimizer()
wf_results = wf_optimizer.run_walk_forward_analysis()

# Analyze stability
analyzer = ParameterStabilityAnalyzer()
stability_results = analyzer.analyze_from_walk_forward(wf_results.windows)
analyzer.print_summary(stability_results)
```

---

## Critical Lessons Learned

### The Value of Proper Validation

This project successfully demonstrated that the walk-forward framework works as intended - it **correctly identified an overfit strategy** and prevented potential trading losses.

**What appeared to be a profitable strategy (Sharpe 0.438 in-sample) was revealed to be unprofitable (Sharpe -1.027 out-of-sample) through rigorous validation.**

### DO ✅:
- **Always use walk-forward analysis** before considering any strategy for live trading
- **Check parameter stability** - wildly varying parameters indicate no genuine edge exists
- **Expect performance degradation** - if out-of-sample matches in-sample, be suspicious (possible data leakage)
- **Focus on risk-adjusted metrics** (Sharpe, Sortino, Calmar) not just total returns
- **Run multiple validation techniques** to confirm findings independently

### DON'T ❌:
- **Never optimize and test on same data** - guaranteed overfitting, meaningless results
- **Don't trust in-sample performance** - it's always optimistically biased
- **Don't ignore parameter instability** - CV > 0.5 means parameters are regime-dependent
- **Don't trade strategies with negative out-of-sample results** - even if "close to breakeven"
- **Don't add more parameters to "fix" poor results** - more parameters = more ways to overfit

---

## Next Steps for Strategy Development

Given the validation failure, consider these approaches:

### 1. Fundamental Strategy Redesign
- Current gap-mean-reversion hypothesis may be fundamentally flawed for DAX
- Test **gap continuation** vs gap reversal approaches
- Analyze if gaps have any predictive power at all (run statistical tests on raw gaps)

### 2. Feature Engineering
- Add **market regime filters** (VIX level, trend strength, volatility)
- Incorporate **time-of-day patterns** (European open, US open overlap)
- Add **volume/liquidity confirmations** (reject trades on low volume gaps)
- Test **sentiment indicators** or related market correlations

### 3. Simplify Parameter Space
- Reduce degrees of freedom to prevent curve-fitting
- Use **fixed parameters based on market microstructure** (tick size, spread)
- Focus on robust, regime-invariant rules
- Consider **non-optimized, rules-based approach** first

### 4. Alternative Strategies
- Test completely different approaches on same data infrastructure
- **Momentum strategies** vs mean-reversion
- **Breakout strategies** vs gap strategies
- **Volatility-based** entries vs price-based entries

### 5. Statistical Analysis
Before building new strategies, analyze the raw data:
- Do DAX gaps actually mean-revert? (statistical test)
- Is there autocorrelation in gap sizes?
- Do gaps cluster in certain market regimes?
- What's the distribution of gap outcomes (continuation vs reversal)?

---

## Framework Value

**The validation infrastructure created has MORE value than the strategy itself.**

The walk-forward optimization framework (`walk_forward_optimizer.py`, `time_based_cv.py`, `stability_analyzer.py`, `monte_carlo_validator.py`) can be applied to evaluate **any future strategy ideas** with statistical rigor, preventing costly mistakes from trading overfit strategies.

### Reusable Components:
- ✅ Data loading and preprocessing infrastructure
- ✅ Vectorized backtesting engine
- ✅ Walk-forward validation framework
- ✅ Parameter stability analysis
- ✅ Monte Carlo robustness testing
- ✅ Comprehensive reporting system

These components provide a **professional-grade validation pipeline** that can be applied to any trading strategy hypothesis, not just gap trading.

---

## Repository Structure

```
dax-trading-project-4/
├── src/kraut_gap/
│   └── optimization/
│       ├── enhanced_optimizer.py        # Core backtesting engine
│       ├── walk_forward_optimizer.py    # Walk-forward analysis
│       ├── time_based_cv.py             # Cross-validation
│       ├── stability_analyzer.py        # Parameter stability
│       ├── monte_carlo_validator.py     # Robustness testing
│       └── walk_forward_reporter.py     # Comprehensive reporting
├── run_walk_forward.py                   # Main execution script
├── run_optimization.py                   # Original optimization script
├── dukas_copy/                          # Market data (Dukascopy)
│   ├── DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv
│   └── DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv
├── walk_forward_results_*/              # Walk-forward test results
└── strategy_info/                       # Original strategy documentation
```

---

## Conclusion

**The Kraut Gap strategy, as currently implemented, is NOT viable for live trading.**

Walk-forward validation revealed:
- ❌ Negative out-of-sample performance (-1.027 Sharpe)
- ❌ Massive performance degradation (+335%)
- ❌ Unstable parameters across time periods
- ❌ Consistent losses in all three forward test windows

However, the project achieved its true goal: **building a robust validation framework** that correctly identified an overfit strategy before any capital was risked. This framework can now be used to rigorously evaluate future trading strategy ideas, saving time and money by filtering out false positives early in development.

**The validation infrastructure is the real deliverable of this project.**
