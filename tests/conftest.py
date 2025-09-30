"""
Test configuration and fixtures for pytest
"""

import sys
import os
import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from kraut_gap.optimization.enhanced_optimizer import OptimizationConfig, EnhancedKrautGapOptimizer
from kraut_gap.risk.advanced_risk_manager import AdvancedRiskManager, RiskLimits, RiskMetrics


@pytest.fixture
def sample_config():
    """Sample optimization configuration for testing"""
    return OptimizationConfig(
        sample_mode=True,
        sample_months=1,
        max_workers=1,
        n_trials=5,
        create_results_dir=False,
        enable_progress_tracking=False,
        profiling_enabled=False
    )


@pytest.fixture
def sample_trading_data():
    """Generate sample trading data for testing"""
    np.random.seed(42)
    dates = pd.date_range('2024-01-01 08:00:00', periods=288, freq='5T', tz='UTC')  # One day of 5-min candles

    # Generate realistic OHLC data
    base_price = 15000
    data = []

    for i, timestamp in enumerate(dates):
        # Create realistic price movement
        volatility = 0.002
        drift = 0.0001

        if i == 0:
            open_price = base_price
        else:
            open_price = data[i-1]['Close']

        # Random price movement
        high = open_price * (1 + abs(np.random.normal(0, volatility)))
        low = open_price * (1 - abs(np.random.normal(0, volatility)))
        close = open_price + np.random.normal(drift, volatility) * open_price

        # Ensure OHLC relationship
        high = max(high, open_price, close)
        low = min(low, open_price, close)

        data.append({
            'Gmt time': timestamp,
            'Open': round(open_price, 2),
            'High': round(high, 2),
            'Low': round(low, 2),
            'Close': round(close, 2),
            'Volume': np.random.randint(100, 1000)
        })

    return pd.DataFrame(data)


@pytest.fixture
def sample_returns():
    """Generate sample return series for risk testing"""
    np.random.seed(42)
    # Generate slightly positive returns with realistic volatility
    returns = np.random.normal(0.0005, 0.02, 250)  # Daily returns for ~1 year
    return returns


@pytest.fixture
def sample_risk_limits():
    """Sample risk limits for testing"""
    return RiskLimits(
        max_position_size=0.25,
        max_kelly_fraction=0.20,
        max_drawdown=0.15,
        max_var_95=0.05,
        risk_budget=0.10
    )


@pytest.fixture
def sample_risk_manager(sample_risk_limits):
    """Sample risk manager instance for testing"""
    return AdvancedRiskManager(
        initial_capital=100000,
        risk_limits=sample_risk_limits
    )


@pytest.fixture
def sample_trades():
    """Generate sample trade results for testing"""
    np.random.seed(42)
    trades = []

    for i in range(50):
        # Generate realistic trade outcomes
        entry_price = 15000 + np.random.normal(0, 100)

        # 60% win rate with asymmetric returns
        if np.random.random() < 0.6:  # Winning trade
            exit_price = entry_price + np.random.exponential(20)
        else:  # Losing trade
            exit_price = entry_price - np.random.exponential(15)

        pnl = exit_price - entry_price

        trade = {
            'trade_date': datetime(2024, 1, 1) + timedelta(days=i),
            'entry_price': round(entry_price, 2),
            'exit_price': round(exit_price, 2),
            'pnl': round(pnl, 2),
            'gap_size': np.random.uniform(15, 50),
            'entry_time': '08:05',
            'exit_time': np.random.choice(['09:30', '11:00', '16:30']),
            'exit_reason': np.random.choice(['target_hit', 'stop_loss', 'timeout'])
        }
        trades.append(trade)

    return trades


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Setup test environment"""
    # Ensure clean test environment
    import warnings
    warnings.filterwarnings("ignore", category=UserWarning)

    # Set up logging for tests
    import logging
    logging.getLogger().setLevel(logging.WARNING)  # Reduce test noise


class TestDataHelper:
    """Helper class for generating test data"""

    @staticmethod
    def create_gap_scenario(gap_size=20, data_points=100):
        """Create a specific gap trading scenario"""
        # Implementation would create specific price patterns
        # for testing gap trading logic
        pass

    @staticmethod
    def create_market_hours_data():
        """Create data that spans proper market hours"""
        # Implementation would create data within trading hours
        pass


@pytest.fixture
def test_data_helper():
    """Provide test data helper"""
    return TestDataHelper()