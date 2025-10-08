# Opening Range Optimization Results Summary

**Date:** 2025-10-03
**Results Directory:** `results/opening_range/opening_range_results_20251003_085810`

---

## Executive Summary

The optimization tested **2,090 parameter combinations** across 3 phases, but **all results were negative**. The "best" parameters minimize losses rather than maximize profits.

### Final "Optimized" Parameters
| Parameter | Value | Notes |
|-----------|-------|-------|
| **Range Candles** | 4 | Number of 5-min candles to define opening range (20 minutes) |
| **Entry Offset** | 5.0 points | Distance beyond range to trigger entry |
| **Stop Loss** | 60 points | Initial stop loss distance |
| **Risk/Reward Ratio** | 4.0 | Target profit is 4x the risk |
| **Trailing Type** | percentage | Use percentage-based trailing stop |
| **Trailing Activation** | 0.5 | Activate trail after 50% of target reached |
| **Trailing Percentage** | 1.25% | Trail at 1.25% of price |
| **Gap Threshold** | 5 points | Only trade when gap > 5 points |
| **Gap Enforcement** | skip | Skip days with insufficient gap |

### Final Performance (Still Negative)
| Metric | Value | Assessment |
|--------|-------|------------|
| **Total Trades** | 573 | - |
| **Total P&L** | **-€2,671.58** | **LOSING** |
| **Sharpe Ratio** | **-0.86** | **Negative risk-adjusted return** |
| **Win Rate** | **32.8%** | **Less than 1 in 3 trades win** |
| **Profit Factor** | **0.88** | **Loses €0.12 for every €1.00 won** |
| **Max Drawdown** | **-€3,855.44** | **Significant losses** |
| **Avg P&L/Trade** | **-€4.66** | **Loses €4.66 per trade on average** |

---

## Multi-Phase Optimization Progression

### Phase 1: Grid Search Foundation
*Not shown in detail - established baseline*

### Phase 2a: Core Parameters (2,044 combinations)

**What was optimized:**
- `range_candles`: 2, 3, 4, 5
- `entry_offset`: 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0
- `stop_loss`: 25, 35, 45, 55, 60, 70, 80, 90 *(inferred)*
- `risk_reward_ratio`: 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0

**Fixed parameters:**
- `trailing_type`: none (no trailing)
- `gap_threshold`: 0 (all trades)
- `gap_enforcement`: track_only

**Results:**
- **Best**: -€6,211 (RR=4.0, range=4, offset=5.0, SL=60)
- **Worst**: -€16,524 (RR=1.0, range=2, offset=2.0, SL=25)
- **Range**: €10,313 difference

**Key Finding:** Higher risk/reward ratios (4.0) performed "best" (lost least), suggesting the strategy needs large wins to compensate for many small losses.

---

### Phase 2b: Trailing Stop Optimization (34 combinations)

**What was optimized:**
- `trailing_type`: none, percentage, fixed_distance
- `trailing_activation`: 0.5, 1.0, 1.5
- `trailing_percentage`: 0.5%, 0.75%, 1.0%, 1.25%, 1.5%
- `trailing_distance`: 15, 20, 25, 30, 35, 40 points

**Fixed parameters (from Phase 2a):**
- `range_candles`: 4
- `entry_offset`: 5.0
- `stop_loss`: 60
- `risk_reward_ratio`: 4.0
- `gap_threshold`: 0
- `gap_enforcement`: track_only

**Results:**
- **Best**: -€5,936 (percentage trailing, 0.5 activation, 1.25% trail)
- **Worst**: -€16,612 (fixed_distance trailing, 0.5 activation, 40 points)
- **Range**: €10,676 difference

**Key Finding:** Percentage trailing (1.25%) IMPROVED results by €275 vs no trailing. Tight trailing (early activation + small percentage) performed better than aggressive trailing.

---

### Phase 2c: Gap Filter Optimization (12 combinations)

**What was optimized:**
- `gap_threshold`: 0, 5, 10, 15, 20, 25 points
- `gap_enforcement`: skip, track_only

**Fixed parameters (from Phase 2b):**
- `range_candles`: 4
- `entry_offset`: 5.0
- `stop_loss`: 60
- `risk_reward_ratio`: 4.0
- `trailing_type`: percentage
- `trailing_activation`: 0.5
- `trailing_percentage`: 1.25%

**Results:**
- **Best**: -€2,672 (gap_threshold=5, gap_enforcement=skip)
- **Worst**: -€5,936 (gap_threshold=0, gap_enforcement=track_only)
- **Range**: €3,264 difference

**Key Finding:** **BIGGEST IMPROVEMENT!** Filtering for gap > 5 points and SKIPPING low-gap days improved results by €3,264 (55% reduction in losses). This suggests the strategy only works (or loses less) on higher-volatility gap days.

---

## Parameter Evolution Flowchart

```
START: 2,044 combinations
│
├─ Phase 2a: Core Parameters
│  ├─ Tested: range_candles, entry_offset, stop_loss, risk_reward_ratio
│  ├─ Best: range=4, offset=5.0, SL=60, RR=4.0
│  └─ Result: -€6,211 (baseline)
│
├─ Phase 2b: Trailing Stop
│  ├─ Fixed: Phase 2a winners
│  ├─ Tested: trailing_type, activation, percentage/distance
│  ├─ Best: percentage, 0.5 activation, 1.25%
│  └─ Result: -€5,936 (+€275 improvement)
│
└─ Phase 2c: Gap Filter
   ├─ Fixed: Phase 2a + 2b winners
   ├─ Tested: gap_threshold, gap_enforcement
   ├─ Best: threshold=5, enforcement=skip
   └─ Result: -€2,672 (+€3,264 improvement!)

FINAL: -€2,671.58 (still negative, but 57% better than Phase 2a)
```

---

## Critical Analysis

### What the Optimizer Did
1. **Phase 2a**: Found parameters that lose the LEAST among core variations
   - Wider stops (60) beat tight stops (25)
   - Higher RR (4.0) beat lower RR (1.0)
   - Longer opening range (4 candles = 20min) won

2. **Phase 2b**: Added trailing stops to protect partial profits
   - Small improvement (€275)
   - Percentage-based beat fixed-distance
   - Early activation (0.5) beat late activation (1.5)

3. **Phase 2c**: Found strategy only "works" on specific market conditions
   - **MAJOR improvement by FILTERING trades** (€3,264)
   - Gap > 5 points means higher initial volatility
   - "skip" enforcement means NO TRADE if gap < 5 points
   - Reduced trades from 1,176 → 573 (halved trade count)

### Why All Results Are Negative

Possible issues:
1. **Strategy Logic Flaw**: Opening range breakout may not be predictive for DAX
2. **Data Period Mismatch**: Test period may have been range-bound/choppy
3. **Commission/Slippage**: Not accounting for real trading costs
4. **Parameter Ranges**: May need to test completely different values
5. **Market Regime**: DAX may not exhibit clean opening range patterns

### Validation Status

**⚠️ WARNING**: The permutation test results show "N/A" for all fields, suggesting:
- Validation did not complete successfully, OR
- The JSON file is malformed/incomplete

Without proper validation, we cannot confirm:
- Whether the parameters are overfit
- Whether performance is statistically significant
- Whether the strategy has predictive power

---

## Recommendations

### 1. Investigate Strategy Logic (HIGH PRIORITY)
- [ ] Review opening range calculation in `src/opening_range/strategy.py`
- [ ] Check entry/exit logic is correctly implemented
- [ ] Verify stop loss and target calculations
- [ ] Look at sample trades to see failure patterns

### 2. Analyze Trade Log (HIGH PRIORITY)
```bash
# Look at the trade details
head -50 results/opening_range/opening_range_results_20251003_085810/trades/final_optimized_trades.csv
```
- What percentage of trades hit stop loss vs target?
- Are entries being triggered correctly?
- Are trailing stops actually helping?

### 3. Check Market Conditions
- What date range was tested?
- Was the DAX trending or range-bound during this period?
- Do losing trades cluster in specific time periods?

### 4. Consider Alternative Approaches
- Test on different date ranges
- Try reverse signals (fade the breakout)
- Add time filters (only trade first 2 hours)
- Require minimum gap SIZE (currently using gap >5, try >10 or >15)

### 5. Fix Validation
- Check why permutation test has "N/A" values
- Re-run validation to confirm statistical significance

---

## Next Steps

1. **Run this analysis script** to review trades:
   ```bash
   python analyze_opening_range_results.py
   ```

2. **Examine individual trades**:
   ```bash
   # Open in Excel or view with pandas
   code results/opening_range/opening_range_results_20251003_085810/trades/final_optimized_trades.csv
   ```

3. **Review strategy implementation**:
   ```bash
   code src/opening_range/strategy.py
   ```

4. **Check if data is correct**:
   - Verify opening range times are correct (European market hours)
   - Ensure gap calculations use correct previous close

---

## Conclusion

The optimization **successfully identified** the "best" parameters, but **the strategy itself appears unprofitable** on the test data. The multi-phase approach correctly:
1. ✅ Narrowed down core parameters
2. ✅ Optimized trailing stops
3. ✅ Found that gap filtering helps significantly

However:
- ❌ All parameter combinations lost money
- ❌ Best result is still -€2,671 (-€4.66 per trade)
- ❌ Win rate of 32.8% is too low
- ❌ Profit factor of 0.88 means losing more than winning

**This is NOT a viable trading strategy** in its current form. Investigation into strategy logic and market conditions is required before proceeding with any live testing.
