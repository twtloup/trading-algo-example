# DAX Kraut Gap Trading Strategy - Complete Guide

## Table of Contents
1. [Strategy Overview](#strategy-overview)
2. [Market Basics](#market-basics)
3. [Strategy Rules](#strategy-rules)
4. [Entry Logic](#entry-logic)
5. [Exit Logic](#exit-logic)
6. [11AM Risk Management Rules](#11am-risk-management-rules)
7. [Trade Examples](#trade-examples)
8. [Risk Management](#risk-management)
9. [Market Hours & Timing](#market-hours--timing)

---

## Strategy Overview

The **Kraut Gap DAX Trading Strategy** is a mean-reversion strategy that trades against significant overnight price gaps in the DAX index futures. The core premise is that large gaps between the previous day's close and current day's open tend to partially "fill" (close) during the trading session.

### Key Concepts:
- **Gap Trading**: Exploiting price differences between market sessions
- **Mean Reversion**: Betting that extreme price movements will reverse
- **Contrarian Approach**: Trading against the gap direction
- **Risk Management**: Dynamic stop-loss adjustments at 11:00 AM UK time

---

## Market Basics

### Understanding Bid/Ask Prices

In any market, there are always two prices:

- **BID Price**: The highest price buyers are willing to pay
- **ASK Price**: The lowest price sellers are willing to accept
- **MID Price**: The average of BID and ASK prices `(BID + ASK) ÷ 2`

**Example:**
```
BID: 20,000
ASK: 20,002
MID: 20,001
Spread: 2 points
```

### Why Bid/Ask Matters for Trading

**When you BUY (go LONG):**
- You pay the ASK price (higher price)
- You sell at the BID price (lower price)
- You always pay the spread

**When you SELL (go SHORT):**
- You sell at the BID price (receive lower price)
- You cover at the ASK price (pay higher price)
- You always pay the spread

This is why our strategy uses different price feeds for entry and exit depending on trade direction.

### What is a Gap?

A **gap** occurs when the current day's opening price is significantly different from the previous trading day's closing price.

**Gap Up Example:**
```
Previous Day Close: 20,000
Current Day Open:  20,100
Gap: +100 points (upward gap)
```

**Gap Down Example:**
```
Previous Day Close: 20,000
Current Day Open:  19,900
Gap: -100 points (downward gap)
```

---

## Strategy Rules

### 1. Gap Detection and Qualification

**Gap Calculation:**
- Use MID prices for accuracy: `Gap = Current_Open_MID - Previous_Close_MID`
- **Minimum Gap Size**: 15 points (absolute value)
- **Gap Types**: 
  - Overnight gaps (normal trading days)
  - Weekend/Holiday gaps (after market closures)

### 2. Gap Closure Check (Critical Filter)

**Before entering any trade, check if the gap has already closed in the first 5-minute candle (08:00-08:05 UK):**

**For Gap Up (SHORT opportunity):**
- If ASK low ≤ `Previous_Close_MID + 2` → **Skip trade** (gap already closed)

**For Gap Down (LONG opportunity):**
- If BID high ≥ `Previous_Close_MID - 2` → **Skip trade** (gap already closed)

**Reasoning**: If the gap closes this quickly, the market momentum is too strong to fade.

### 3. Trade Direction (Contrarian)

- **Gap Up** (positive gap) → Trade **SHORT** (bet price will fall back)
- **Gap Down** (negative gap) → Trade **LONG** (bet price will rise back)

---

## Entry Logic

### Entry Timing
- **Wait for first 5-minute candle completion** (08:00-08:05 UK time)
- **Start monitoring for entry** from 08:05 onwards
- **No entry before 08:05** - this allows gap closure check to work

### Entry Price Calculation

**SHORT Trades (Gap Up scenario):**
```
Entry Level = First_Candle_Low_BID - 2 points
Entry triggered when: BID price hits entry level
```

**LONG Trades (Gap Down scenario):**
```
Entry Level = First_Candle_High_ASK + 2 points  
Entry triggered when: ASK price hits entry level
```

### Why Different Price Feeds?

**SHORT Trades use BID for entry because:**
- We're selling short, so we receive the BID price
- We want to enter when the market is weak (BID dropping)

**LONG Trades use ASK for entry because:**
- We're buying, so we pay the ASK price  
- We want to enter when the market is strong (ASK rising)

### Entry Example - SHORT Trade

```
Previous Close MID: 20,000
Current Open MID:   20,100 (Gap Up +100 points)
First Candle Low (BID): 20,080
Entry Level: 20,078 (20,080 - 2)
```

When BID price hits 20,078 → Enter SHORT position

---

## Exit Logic

### Target Exit Calculation

Our target is **2 points before the gap fully closes**:

**SHORT Trades:**
```
Target = Previous_Close_MID + 2
Exit when: ASK price ≤ target level
```

**LONG Trades:**
```  
Target = Previous_Close_MID - 2
Exit when: BID price ≥ target level
```

### Why Different Price Feeds for Exit?

**SHORT Trades use ASK for exit because:**
- We need to buy to cover our short position
- We pay the ASK price to exit
- We exit when ASK reaches our target (we can buy at target price)

**LONG Trades use BID for exit because:**
- We need to sell to close our long position
- We receive the BID price when selling
- We exit when BID reaches our target (we can sell at target price)

### Stop Loss

**Initial Stop Loss**: 52 points from entry in the unfavorable direction

**SHORT Trades:**
```
Stop Loss = Entry_Price + 52
Triggered when: ASK price ≥ stop level
```

**LONG Trades:**
```
Stop Loss = Entry_Price - 52  
Triggered when: BID price ≤ stop level
```

---

## 11AM Risk Management Rules

At exactly **11:00 AM UK time**, evaluate the trade's current status and apply dynamic risk management:

### Rule Application Based on Trade Status

#### Scenario 1: Trade Not Yet Triggered
- **Rule 1**: Tighten stop loss from 52 points to 22 points from entry

#### Scenario 2: Trade Open and In Profit

**If profit ≥ 10 points:**
- **Rule 2**: Move stop to 50% of current profit from entry
- Example: SHORT entry at 100, current price 88 (12 pts profit) → New stop = 94 (100 - 6)

**If profit ≤ 9 points:**  
- **Rule 3**: Tighten stop loss from 52 points to 22 points from entry

#### Scenario 3: Trade Open and In Loss

**If loss < 22 points:**
- **Rule 4**: Tighten stop loss from 52 points to 22 points from entry

**If loss ≥ 22 points:**
- **Rule 5**: Set stop to the extreme of the 11:00-11:05 candle
  - SHORT trades: Use candle HIGH
  - LONG trades: Use candle LOW

### P&L Calculation for 11AM Rules

Use the **opening price** of the 11:00-11:05 candle for P&L calculations:

**SHORT Trades:**
```
P&L = Entry_Price - Current_Price_at_11AM
```

**LONG Trades:**
```
P&L = Current_Price_at_11AM - Entry_Price
```

---

## Trade Examples

### Example 1: SHORT Trade (Gap Up)

**Setup:**
```
Previous Close MID: 20,000
Current Open MID:   20,150 (Gap Up +150 points)
First Candle (08:00-08:05):
  - BID Low: 20,120
  - ASK Low: 20,125
```

**Gap Closure Check:**
```
Target Level = 20,000 + 2 = 20,002
ASK Low (20,125) > Target (20,002) ✓ Gap hasn't closed → Proceed
```

**Trade Setup:**
```
Entry Level: 20,118 (20,120 - 2)
Target: 20,002 (20,000 + 2)
Initial Stop: 20,170 (20,118 + 52)
```

**Execution:**
1. Wait for BID to hit 20,118 → Enter SHORT
2. Monitor ASK for target at 20,002 → Exit if hit
3. Monitor ASK for stop at 20,170 → Exit if hit
4. Apply 11AM rules at 11:00 AM

### Example 2: LONG Trade (Gap Down)

**Setup:**
```
Previous Close MID: 20,000  
Current Open MID:   19,800 (Gap Down -200 points)
First Candle (08:00-08:05):
  - ASK High: 19,850
  - BID High: 19,845
```

**Gap Closure Check:**
```
Target Level = 20,000 - 2 = 19,998
BID High (19,845) < Target (19,998) ✓ Gap hasn't closed → Proceed
```

**Trade Setup:**
```
Entry Level: 19,852 (19,850 + 2)
Target: 19,998 (20,000 - 2)  
Initial Stop: 19,800 (19,852 - 52)
```

**Execution:**
1. Wait for ASK to hit 19,852 → Enter LONG
2. Monitor BID for target at 19,998 → Exit if hit
3. Monitor BID for stop at 19,800 → Exit if hit
4. Apply 11AM rules at 11:00 AM

---

## Risk Management

### Position Sizing
- Use consistent position sizing across all trades
- Never risk more than 1-2% of account per trade
- Calculate position size based on 52-point initial stop loss

### Trade Management Timeline
```
08:00-08:05: First candle formation + gap closure check
08:05+:      Entry monitoring begins
11:00:       Apply 11AM risk management rules  
16:30:       Market close (exit all positions)
```

### Maximum Loss Scenarios
- **Initial Risk**: 52 points per trade
- **Reduced Risk**: 22 points (after 11AM rule application)
- **Worst Case**: If 11AM Rule 5 applied, could be more than 52 points

---

## Market Hours & Timing

### Trading Schedule (UK Local Time)
- **Market Open**: 08:00 UK time
- **First Candle**: 08:00-08:05 UK time
- **Entry Period**: 08:05+ UK time
- **11AM Rules**: Exactly 11:00 AM UK time
- **Market Close**: 16:30 UK time

### Time Zone Considerations
- **Summer (BST)**: UK is GMT+1, so market opens 07:00 GMT
- **Winter (GMT)**: UK is GMT, so market opens 08:00 GMT
- **Always use UK local time** for strategy rules

### Holiday Handling
- **German Market Holidays**: No trading on German public holidays
- **Weekend Gaps**: Use Friday close for Monday gap calculations
- **Extended Closures**: Always use last available trading day's close

---

## Key Success Factors

1. **Patience**: Wait for proper gap size (≥15 points) and setup
2. **Discipline**: Never enter if gap has closed in first 5 minutes  
3. **Precision**: Use exact bid/ask prices for entry/exit as specified
4. **Timing**: Apply 11AM rules precisely at 11:00 AM
5. **Risk Management**: Always honor stop losses and position sizing

---

## Common Mistakes to Avoid

1. **Using wrong price feed** for entry/exit (e.g., using BID for LONG entry)
2. **Ignoring gap closure check** in first 5-minute candle
3. **Early entry** before 08:05 UK time
4. **Missing 11AM rule application** at exactly 11:00 AM
5. **Poor position sizing** relative to 52-point initial risk
6. **Trading on German holidays** or using stale closing prices

---

## Strategy Performance Characteristics

Based on 2025 backtest results (123 trades):
- **Win Rate**: 45.5%
- **Average Winner**: +60.99 points
- **Average Loser**: -47.29 points  
- **Profit Factor**: 1.08
- **Best Trade**: +633.55 points
- **Overnight vs Weekend Gaps**: Overnight gaps perform significantly better

The strategy shows positive expectancy with proper risk management and precise execution according to the rules outlined above.