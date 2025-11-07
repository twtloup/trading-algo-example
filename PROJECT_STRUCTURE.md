# DAX Trading Project - Multi-Strategy Architecture

## 📋 Overview

**Showcase Repository:** This project demonstrates a professional algorithmic trading framework with comprehensive optimization, validation, and backtesting capabilities. The codebase showcases software engineering best practices for quantitative finance applications, with sanitized parameters for portfolio demonstration purposes.

This project implements multiple DAX trading strategies, each self-contained with its own optimization pipeline while sharing common infrastructure.

## 🎯 Strategy Implementations

### 1. **Kraut Gap Trading** (`src/kraut_gap/`)
**Type:** Gap-based mean reversion strategy
**Status:** Production-ready with full optimization framework

**Key Features:**
- Overnight gap trading strategy
- 11 AM rule implementation
- Bayesian optimization with Optuna
- Walk-forward analysis
- Statistical validation (permutation testing)
- Advanced risk management

**Results Location:** `results/kraut_gap/`
**Documentation:** `docs/kraut_gap/`

**Main Components:**
```
src/kraut_gap/
├── optimization/
│   ├── enhanced_optimizer.py          # Main optimizer
│   ├── walk_forward_optimizer.py      # Time-based validation
│   ├── monte_carlo_validator.py       # Statistical validation
│   └── stability_analyzer.py          # Parameter stability
├── risk/
│   ├── advanced_risk_manager.py       # Position sizing & risk
│   └── statistical_validator.py       # Advanced statistics
└── [core, data, strategies, utils...]
```

### 2. **Opening Range Breakout** (`src/opening_range/`)
**Type:** Intraday range breakout with trailing stops
**Status:** Framework complete, optimization in progress

**Key Features:**
- Multiple range formation periods (2-5 candles)
- Comprehensive trailing stop mechanisms:
  - Fixed distance trailing
  - Percentage-based trailing
  - No trailing (fixed target/stop)
- Gap filter validation
- 4-phase optimization approach
- Separate BID/ASK price simulation

**Results Location:** `results/opening_range/`
**Documentation:** `docs/opening_range/`

**Main Components:**
```
src/opening_range/
├── core/
│   ├── data_processor.py              ✅ DAX data loading & preprocessing
│   ├── trailing_stop_manager.py       ✅ Trailing stop logic (3 types)
│   └── strategy_logic.py              ✅ Range & entry calculations
├── optimization/
│   ├── constraints.py                 ✅ Mathematical constraint validator
│   ├── opening_range_optimizer.py     🚧 4-phase optimizer (TO DO)
│   ├── walk_forward_optimizer.py      🚧 Time-based validation (TO DO)
│   └── permutation_testing.py         🚧 Statistical validation (TO DO)
├── visualization/
│   └── visualizer.py                  🚧 Charts & analysis (TO DO)
└── utils/
    └── helpers.py                     ✅ Utility functions
```

**4-Phase Optimization Approach:**
1. **Phase 2A**: Core parameters (range, entry, stop, RR ratio) - ~2,156 combinations
2. **Phase 2B**: Trailing stop parameters - ~360 combinations
3. **Phase 2C**: Gap filter validation - 12 combinations
4. **Phase 2D**: Combined optimization - ~200-300 combinations

## 📁 Project Structure

```
dax-trading-project-4/
│
├── src/                                    # Source code (strategies)
│   ├── kraut_gap/                         # Strategy 1: Gap Trading
│   └── opening_range/                     # Strategy 2: Range Breakout
│
├── results/                                # Optimization results
│   ├── kraut_gap/                         # Kraut Gap results
│   │   ├── enhanced_optimization_results_*/
│   │   └── walk_forward_results_*/
│   └── opening_range/                     # Opening Range results
│       └── opening_range_results_*/
│
├── docs/                                   # Documentation
│   ├── kraut_gap/                         # Kraut Gap docs
│   │   ├── OPTIMIZATION_GUIDE.md
│   │   └── STRATEGY_SPEC.md
│   └── opening_range/                     # Opening Range docs
│       ├── IMPLEMENTATION_STATUS.md       ✅ Implementation guide
│       └── OPENING_RANGE_GUIDE.md         🚧 User guide (TO DO)
│
├── dukas_copy/                             # Shared market data
│   ├── DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv
│   └── DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv
│
├── debug/                                  # Development tools
│   ├── mathematical_constraint_validator.py
│   ├── permutation_testing.py
│   └── [various testing utilities]
│
├── utilities/                              # Shared utilities
│   └── run_walk_forward.py
│
├── Archive/                                # Historical code
│   └── old_optimizers/
│
├── run_kraut_gap_optimization.py          # Kraut Gap runner
├── run_opening_range_optimization.py      🚧 Opening Range runner (TO DO)
├── PROJECT_STRUCTURE.md                   # This file
└── [config files, requirements.txt, etc.]
```

## 🔧 Shared Resources

### Market Data
**Location:** `dukas_copy/`
- **BID Data:** `DEU.IDXEUR_Candlestick_5_M_BID_2021-2025.csv`
- **ASK Data:** `DEU.IDXEUR_Candlestick_5_M_ASK_2021-2025.csv`
- **Coverage:** 2021-2025, 5-minute candles
- **Size:** ~385,000+ records

**Both strategies use the same data source:**
- Kraut Gap: Uses overnight gaps and intraday price action
- Opening Range: Uses first N candles for range formation

### Common Tools
- Risk management modules (can be shared)
- Statistical validation frameworks
- Visualization utilities
- Performance metric calculations

## 📊 Results Organization

### Kraut Gap Results
```
results/kraut_gap/
├── enhanced_optimization_results_YYYYMMDD_HHMMSS/
│   ├── optimization_results.json
│   ├── trades/
│   │   └── final_trades.csv
│   └── [performance metrics, charts]
└── walk_forward_results_YYYYMMDD_HHMMSS/
    ├── walk_forward_summary.json
    ├── parameter_evolution.csv
    └── trades/
```

### Opening Range Results (Expected)
```
results/opening_range/
└── opening_range_results_YYYYMMDD_HHMMSS/
    ├── individual_params/
    │   └── [10 parameter CSV files]
    ├── multi_phase/
    │   ├── phase_2a_core_params.csv
    │   ├── phase_2b_trailing_params.csv
    │   ├── phase_2c_gap_filter.csv
    │   ├── phase_2d_combined.csv
    │   └── final_optimized_params.json
    ├── trades/
    │   ├── final_optimized_trades.csv
    │   └── final_performance_metrics.csv
    ├── walk_forward/
    │   ├── walk_forward_core_only.csv
    │   ├── walk_forward_with_trailing.csv
    │   ├── walk_forward_full_strategy.csv
    │   └── parameter_stability.csv
    ├── validation/
    │   ├── permutation_test_results.json
    │   └── permutation_summary.csv
    └── visualizations/
        └── [6+ PNG files]
```

## 🚀 Running Strategies

### Kraut Gap Optimization
```bash
python run_kraut_gap_optimization.py
```

### Opening Range Optimization (When Complete)
```bash
python run_opening_range_optimization.py

# Or Windows:
run_opening_range_optimization.bat
```

## 🎯 Design Principles

### 1. Strategy Separation
- Each strategy is a self-contained Python package
- No cross-contamination between strategy code
- Clear namespace separation (`kraut_gap.` vs `opening_range.`)

### 2. Code Reusability
- Shared utilities can be imported across strategies
- Common risk management tools available to all
- Same data source (dukas_copy/) for consistency

### 3. Results Organization
- Strategy results stored in dedicated subdirectories
- Easy to compare performance across strategies
- Historical results preserved for analysis

### 4. Scalability
Future strategies follow the same pattern:
```
src/
├── kraut_gap/           # Strategy 1
├── opening_range/       # Strategy 2
├── mean_reversion/      # Strategy 3 (future)
└── momentum_breakout/   # Strategy 4 (future)
```

## 📝 Development Workflow

### Adding a New Strategy
1. Create package: `src/new_strategy/`
2. Implement core logic in `core/`
3. Build optimizer in `optimization/`
4. Add visualization in `visualization/`
5. Create runner: `run_new_strategy_optimization.py`
6. Document in `docs/new_strategy/`

### Testing a Strategy
1. Use sample data first (3-6 months)
2. Validate on full dataset
3. Run walk-forward analysis
4. Perform permutation testing
5. Generate visualizations

## 📈 Performance Metrics

Both strategies track:
- **Sharpe Ratio** (primary optimization metric)
- Total P&L
- Win Rate
- Profit Factor
- Maximum Drawdown
- Calmar Ratio
- Sortino Ratio
- Trade frequency and average trade duration

## 🔍 Strategy Comparison

| Feature | Kraut Gap | Opening Range |
|---------|-----------|---------------|
| **Type** | Mean Reversion | Breakout |
| **Timeframe** | Overnight gap + intraday | Intraday only |
| **Entry Logic** | Gap size + offset | Range break + offset |
| **Exit Logic** | Fixed target/stop + 11AM rule | Target/stop + trailing + EOD |
| **Key Innovation** | Time-based exit modification | Comprehensive trailing stops |
| **Optimization** | Bayesian (Optuna) | 4-phase grid/Bayesian hybrid |
| **Status** | ✅ Complete | 🚧 Framework complete, optimizer in progress |

## 🛠️ Technical Stack

### Core Libraries
- **Data Processing:** pandas, numpy
- **Optimization:** optuna (Bayesian), itertools (grid)
- **Validation:** scipy (statistics), scikit-learn
- **Visualization:** matplotlib, seaborn
- **Performance:** numba (JIT compilation), multiprocessing

### Key Technologies
- Python 3.8+
- Timezone handling: pytz
- Memory management: psutil
- Statistical testing: permutation tests, block bootstrap
- Walk-forward validation: expanding/rolling windows

## 📚 Documentation

### Kraut Gap
- `docs/kraut_gap/OPTIMIZATION_GUIDE.md` - Optimization methodology
- `docs/kraut_gap/STRATEGY_SPEC.md` - Strategy specification

### Opening Range
- `docs/opening_range/IMPLEMENTATION_STATUS.md` ✅ - Current implementation status
- `docs/opening_range/OPENING_RANGE_GUIDE.md` 🚧 - User guide (to be created)

### General
- `PROJECT_STRUCTURE.md` (this file) - Project overview
- `README.md` - Getting started guide

## ✅ Implementation Status

### Completed
- ✅ Kraut Gap strategy (full pipeline)
- ✅ Opening Range data processor
- ✅ Opening Range constraint validator
- ✅ Opening Range trailing stop manager (key innovation)
- ✅ Opening Range strategy logic
- ✅ Project structure and organization
- ✅ Results directory organization

### In Progress
- 🚧 Opening Range main optimizer (4-phase approach)

### To Do
- ⏳ Opening Range walk-forward analyzer
- ⏳ Opening Range permutation testing
- ⏳ Opening Range visualization module
- ⏳ Opening Range runner scripts
- ⏳ Opening Range user documentation

## 🎯 Next Steps

1. **Complete Opening Range Optimizer** - Implement 4-phase optimization
2. **Test on Sample Data** - Validate with 3-6 months
3. **Run Full Optimization** - Process 3+ years of data
4. **Validation Suite** - Walk-forward + permutation testing
5. **Visualization** - Generate comprehensive charts
6. **Documentation** - Complete user guide

## 📞 Support

For questions or contributions:
1. Check `docs/` for strategy-specific guides
2. Review `IMPLEMENTATION_STATUS.md` for current progress
3. Examine existing Kraut Gap code as reference patterns

---

## 📌 Showcase Notice

**This is a portfolio showcase repository demonstrating technical capabilities:**

✅ **Included:** Software architecture, validation methodology, framework design, technical implementation
❌ **Excluded:** Real market data, actual performance results, optimized parameter values, proprietary strategy insights

**Parameters shown:** Example/sanitized values for demonstration purposes only
**Performance data:** Excluded or replaced with dummy data in examples directory
**Market data:** Not included - see [DATA_GUIDE.md](docs/DATA_GUIDE.md) for acquisition instructions

This repository demonstrates competency in:
- Quantitative system architecture and design
- Backtesting engine development with performance optimization
- Statistical validation methodology (walk-forward, Monte Carlo)
- Risk management implementation
- Clean code practices and documentation
- Data engineering for time-series analysis

---

**Last Updated:** 2025-10-02
**Version:** 2.0 (Multi-Strategy Architecture - Showcase Edition)
