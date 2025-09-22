# DAX Trading Project 4 - Kraut Gap Strategy

A comprehensive backtesting and optimization framework for the "Kraut Gap" DAX index trading strategy.

## Overview

This project implements and analyzes a gap-trading strategy on the German DAX index, focusing on gaps between market close and open prices. The strategy trades in the opposite direction of gaps ≥15 points, with sophisticated entry/exit rules and dynamic stop-loss adjustments.

## Key Features

- **Multi-timeframe Analysis**: 2022-2025 historical data with 5-minute granularity
- **Realistic Execution**: Separate bid/ask data for accurate trade simulation
- **Market Hours Compliance**: UK trading hours with BST/GMT timezone handling
- **Holiday Awareness**: German market holiday filtering
- **Advanced Stop Management**: 11:00 AM rule-based stop loss adjustments
- **Comprehensive Analytics**: Performance metrics, charts, and trade-by-trade analysis

## Strategy Components

The core strategy rules are documented in the `strategy_info/` folder. Key parameters include:

- **Gap Threshold**: 15+ point gaps trigger trades
- **Direction**: Counter-trend (trade opposite to gap direction)
- **Entry**: 2 points beyond first 5-minute candle extremes
- **Target**: 2 points before gap closure
- **Stop Loss**: Dynamic 52/22 point system with 11AM adjustments

## Project Structure

```
├── .claude/                 # Claude Code configuration and instructions
├── dukas_copy/             # Historical bid/ask price data (2022-2025)
├── strategy_info/          # Strategy documentation and rules
├── Archive/                # Historical versions and old results
├── kraut_gap_corrected.py  # Main strategy implementation
├── *.py                    # Strategy variations and analysis scripts
└── *_results.csv           # Backtest results and analysis
```

## Usage

1. **Run Main Strategy**: `python kraut_gap_corrected.py`
2. **View Results**: Check generated CSV files and PNG charts
3. **Strategy Variants**: Explore different rule implementations in other .py files

## Optimization Framework

The project includes a systematic optimization framework covering:

- Parameter sensitivity analysis
- Walk-forward validation
- Risk-adjusted performance metrics
- Market regime analysis

See `.claude/CLAUDE.md` for detailed optimization guidelines.

## Data Requirements

- **Source**: Dukascopy historical data
- **Format**: 5-minute candlestick data (GMT timezone)
- **Instruments**: DAX index bid/ask prices
- **Period**: 2022-2025 (expandable)

## Performance Highlights

Current backtest results show comprehensive trade analysis with:
- Individual trade tracking
- Risk-adjusted performance metrics
- Visual performance charts
- Gap type analysis (overnight vs weekend/holiday)

## Development

This is an active research project focused on systematic strategy development and optimization. The codebase emphasizes:

- Statistical rigor in backtesting
- Realistic market simulation
- Comprehensive performance analysis
- Systematic optimization approaches

---

*Note: This is a research and educational project. Past performance does not guarantee future results.*