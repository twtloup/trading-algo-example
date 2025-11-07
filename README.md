# DAX Trading Algorithm Framework

> **Note:** This is a showcase repository demonstrating software engineering capabilities for quantitative trading systems. Strategy parameters have been sanitized and performance data excluded to protect proprietary research.

## 🎯 Project Overview

A professional-grade algorithmic trading framework for backtesting and validating DAX index strategies, featuring:

- **Robust Validation Pipeline:** Walk-forward analysis, parameter stability testing, and Monte Carlo validation
- **Production-Ready Architecture:** Modular, scalable codebase supporting multiple strategy implementations
- **Statistical Rigor:** Comprehensive testing framework designed to detect overfitting before live trading
- **Performance Optimization:** Vectorized operations with NumPy/Numba for efficient backtesting

## 🏗️ Architecture Highlights

### Multi-Strategy Design

The framework supports multiple trading strategies through a shared infrastructure:

```
src/
├── kraut_gap/          # Strategy 1: Gap-based trading
├── opening_range/      # Strategy 2: Range breakout trading
└── [extensible...]     # Additional strategies follow same pattern
```

### Key Technical Features

✅ **Modular Strategy System** - Clean separation between strategy logic and execution framework
✅ **Advanced Backtesting Engine** - Vectorized operations for speed, realistic order execution simulation
✅ **Walk-Forward Validation** - Time-based train/test splits preventing data leakage
✅ **Parameter Stability Analysis** - Detects regime-dependent overfitting
✅ **Monte Carlo Robustness Testing** - Statistical significance validation
✅ **Comprehensive Reporting** - Automated generation of analysis reports and visualizations

## 🔬 Validation Methodology

### Why This Matters

**The validation framework successfully prevented deployment of an overfit strategy**, demonstrating proper statistical rigor in quantitative research.

### Validation Components

1. **Walk-Forward Analysis** (`walk_forward_optimizer.py`)
   - Expanding/rolling window validation
   - Temporal train/test separation
   - Performance degradation tracking
   - Zero data leakage guarantee

2. **Parameter Stability Testing** (`stability_analyzer.py`)
   - Coefficient of variation tracking
   - Trend detection (Mann-Kendall test)
   - Parameter correlation analysis
   - Stability grading system

3. **Monte Carlo Validation** (`monte_carlo_validator.py`)
   - Trade sequence permutation testing
   - Parameter sensitivity analysis
   - Bootstrap confidence intervals

4. **Time-Based Cross-Validation** (`time_based_cv.py`)
   - Multiple overlapping validation periods
   - Market regime consistency testing
   - Independent verification of walk-forward results

## 🛠️ Technical Stack

### Core Technologies
- **Python 3.8+** - Primary development language
- **pandas/numpy** - Data processing and vectorized operations
- **Optuna** - Bayesian hyperparameter optimization (TPE sampler)
- **numba** - JIT compilation for performance-critical sections
- **scipy/scikit-learn** - Statistical testing and validation
- **matplotlib/seaborn** - Visualization and reporting

### Data Infrastructure
- **Source:** Dukascopy 5-minute OHLCV candle data (2021-2025)
- **Format:** CSV with GMT timestamps
- **Processing:** Automated timezone handling (GMT → UK local time with BST/GMT awareness)
- **Smart Loading:** Filters to trading hours only (24.8% efficiency gain)

## 📊 Framework Capabilities

### Backtesting Engine Features

```python
# Example: Vectorized strategy execution
- Risk management integration (position sizing, stop-loss, take-profit)
- Realistic order execution (BID/ASK spread simulation)
- Timezone-aware market open/close handling
- Configurable trading rules (time-based exits, trailing stops)
```

### Optimization Approaches

1. **Bayesian Optimization** (Optuna TPE)
   - Efficient hyperparameter search
   - Adaptive sampling based on previous trials
   - Early stopping for poor parameter sets

2. **Grid Search** (Constrained)
   - Comprehensive parameter space coverage
   - Mathematical constraint validation
   - Multi-phase optimization strategy

### Performance Metrics Tracked

- Sharpe Ratio (primary optimization target)
- Sortino Ratio (downside-focused)
- Calmar Ratio (drawdown-adjusted)
- Maximum Drawdown
- Win Rate & Profit Factor
- Trade frequency and duration statistics

## 🚀 Getting Started

### Prerequisites

```bash
# Clone repository
git clone https://github.com/twtloup/trading-algo-example.git
cd trading-algo-example

# Install dependencies
pip install -r requirements.txt
```

### Data Acquisition

This framework requires 5-minute OHLCV candle data for the DAX index (DEU.IDXEUR).

**Recommended Source:** [Dukascopy Historical Data](https://www.dukascopy.com/swiss/english/marketwatch/historical/)
- Download BID and ASK data separately
- Format: 5-minute candles, GMT timezone
- Period: 2021-2025 (or any multi-year period for validation)
- Place files in `dukas_copy/` directory

### Running Framework Components

```bash
# Example: Run walk-forward analysis (with your own data and parameters)
python run_walk_forward.py

# Example: Run optimization (configure parameters in script)
python run_optimization.py
```

## 📁 Project Structure

```
dax-trading-project-4/
├── src/                          # Strategy implementations
│   ├── kraut_gap/               # Gap trading strategy
│   │   ├── core/                # Core strategy logic
│   │   ├── optimization/        # Optimization & validation
│   │   ├── risk/                # Risk management
│   │   └── utils/               # Utilities
│   └── opening_range/           # Breakout strategy
│       ├── core/                # Strategy logic
│       ├── optimization/        # Optimization framework
│       └── visualization/       # Analysis charts
│
├── results/                      # Optimization outputs (example structure)
├── docs/                        # Strategy documentation
├── tests/                       # Unit and integration tests
└── requirements.txt             # Python dependencies
```

## 🎓 Key Learning Outcomes

This project demonstrates:

### Software Engineering
- ✅ Modular, maintainable architecture for complex quantitative systems
- ✅ Clean code principles and separation of concerns
- ✅ Comprehensive documentation and inline comments
- ✅ Version control best practices (Git workflow)

### Quantitative Finance
- ✅ Understanding of backtesting pitfalls (lookahead bias, survivorship bias, overfitting)
- ✅ Proper validation methodology (walk-forward, out-of-sample testing)
- ✅ Risk management implementation (position sizing, stop-loss, drawdown limits)
- ✅ Statistical rigor (permutation testing, bootstrap methods, stability analysis)

### Performance Optimization
- ✅ Vectorized operations for computational efficiency
- ✅ Memory-efficient data loading (smart filtering, chunking)
- ✅ Profiling and bottleneck identification
- ✅ JIT compilation with Numba for hot paths

### Data Engineering
- ✅ Time-series data processing (timezone handling, resampling)
- ✅ Data validation and cleaning
- ✅ Efficient file I/O and serialization
- ✅ Handling missing data and market gaps

## 🔍 Why This Framework Exists

**The primary value is the validation infrastructure, not any individual strategy.**

This framework was built to rigorously test trading hypotheses and **correctly identify overfitting** before capital is risked. The validation pipeline successfully caught a strategy that appeared profitable during optimization but failed in forward testing - exactly what it was designed to do.

### Real-World Application

The framework provides:
- **Risk Mitigation:** Prevents deployment of overfit strategies
- **Rapid Iteration:** Test new strategy ideas with statistical confidence
- **Production Readiness:** Clean architecture ready for live trading integration
- **Extensibility:** Easy to add new strategies, validation methods, or data sources

## 📈 Results Structure (Example)

The framework generates comprehensive output directories:

```
results/strategy_name_YYYYMMDD_HHMMSS/
├── optimization_results.json       # Parameter values and metrics
├── walk_forward_summary.json      # Validation results
├── parameter_evolution.csv         # Parameter stability over time
├── trades/
│   ├── final_trades.csv           # Trade-by-trade details
│   └── performance_metrics.csv    # Aggregate statistics
└── visualizations/
    ├── equity_curve.png
    ├── drawdown_analysis.png
    └── parameter_stability.png
```

## 🧪 Testing & Quality Assurance

```bash
# Run test suite
python run_tests.py

# Run validation checks
python validate_setup.py
```

## 🤝 Professional Context

This repository showcases capabilities relevant to:
- **Quantitative Research:** Strategy development, statistical validation, backtesting
- **Software Engineering:** Clean architecture, performance optimization, testing
- **Data Science:** Time-series analysis, feature engineering, statistical modeling
- **Risk Management:** Position sizing, drawdown control, validation frameworks

## 📚 Further Documentation

- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Detailed architecture overview
- [docs/DATA_GUIDE.md](docs/DATA_GUIDE.md) - Data acquisition and formatting
- Strategy-specific docs in `docs/<strategy_name>/`

## ⚖️ Disclaimer

This is a research framework for educational and demonstration purposes. Strategy logic shown uses example parameters and does not represent recommendations for live trading. Past performance (even if shown) does not guarantee future results.

## 📧 Contact

**Portfolio Showcase** - Demonstrating software engineering and quantitative research capabilities for potential employment opportunities.

For questions about the technical implementation or architecture decisions, feel free to reach out.

---

**Built with:** Python 🐍 | Pandas 📊 | Optuna 🔬 | NumPy ⚡ | Numba 🚀
