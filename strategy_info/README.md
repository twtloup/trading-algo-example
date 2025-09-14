# Kraut Gap DAX Trading Strategy Variations

This directory contains documentation for different variations of the Kraut Gap DAX trading strategy. Each strategy targets different market conditions and applies different risk management approaches.

## Strategy Variations

### 1. Full Strategy with 11AM Rules
**File**: `kraut_gap_full_strategy_with_11am_rules.md`  
**Implementation**: `kraut_gap_corrected.py`

- **Gap Types**: All gaps (overnight, weekend, holiday)
- **11AM Rules**: Full implementation with dynamic stop loss adjustments
- **Description**: The complete strategy with all gap types and sophisticated intraday risk management

### 2. Overnight Only with 11AM Rules
**File**: `kraut_gap_overnight_only_with_11am_rules.md`  
**Implementation**: `kraut_gap_OVERNIGHT_only_with_11AM.py`

- **Gap Types**: Overnight gaps only (consecutive weekdays)
- **11AM Rules**: Full implementation with dynamic stop loss adjustments
- **Description**: Focuses on regular overnight market movements while maintaining sophisticated risk management

### 3. Overnight Only without 11AM Rules
**File**: `kraut_gap_overnight_only_no_11am_rules.md`  
**Implementation**: `kraut_gap_OVERNIGHT_only_NO_11AM.py`

- **Gap Types**: Overnight gaps only (consecutive weekdays)
- **11AM Rules**: None - fixed 52-point stop loss
- **Description**: Pure gap-fade strategy on regular overnight movements with simple risk management

### 4. All Gaps without 11AM Rules
**File**: `kraut_gap_all_gaps_no_11am_rules.md`  
**Implementation**: `kraut_gap_NO_11AM_rules.py`

- **Gap Types**: All gaps (overnight, weekend, holiday)
- **11AM Rules**: None - fixed 52-point stop loss
- **Description**: Pure gap-fade strategy across all market conditions with simple risk management

## Common Elements Across All Strategies

### Core Trading Logic
- **Gap Threshold**: 15 points minimum
- **Gap Calculation**: MID prices (BID+ASK)/2
- **Trade Direction**: Counter-trend (fade the gap)
- **Entry**: 2 points beyond first 5-minute candle extremes
- **Target**: 2 points before gap closure
- **Initial Stop Loss**: 52 points from entry

### Price Type Usage
- **Entry Triggers**: BID for SHORT, ASK for LONG
- **Exit Triggers**: ASK for SHORT, BID for LONG
- **Stop Loss Triggers**: ASK for SHORT, BID for LONG

### Market Data Requirements
- **Data Source**: Dukas Copy 5-minute candles
- **Price Types**: Separate BID and ASK data
- **Timezone**: GMT data converted to UK local time
- **Trading Hours**: 08:00-16:30 UK time

## Strategy Comparison Matrix

| Strategy | Gap Types | 11AM Rules | Risk Management | Target Use Case |
|----------|-----------|------------|-----------------|----------------|
| Full Strategy | All | Yes | Dynamic | Complete strategy testing |
| Overnight + 11AM | Overnight Only | Yes | Dynamic | Regular market focus with risk mgmt |
| Overnight Simple | Overnight Only | No | Fixed | Pure overnight gap-fade |
| All Gaps Simple | All | No | Fixed | Universal gap-fade testing |

## Results Analysis

Each strategy generates:
- Detailed trade-by-trade results CSV
- Performance charts and visualizations
- Key metrics (Sharpe ratio, win rate, P&L)
- Gap type performance breakdown
- 11AM rule effectiveness analysis (where applicable)

## File Organization

```
strategy_info/
├── README.md (this file)
├── kraut_gap_full_strategy_with_11am_rules.md
├── kraut_gap_overnight_only_with_11am_rules.md
├── kraut_gap_overnight_only_no_11am_rules.md
└── kraut_gap_all_gaps_no_11am_rules.md
```

## Usage

Each strategy document contains:
1. Complete strategy specification
2. Implementation requirements
3. Data format specifications
4. Expected output formats
5. Price type usage rules

Use these documents as reference when implementing or modifying the corresponding Python backtest files.