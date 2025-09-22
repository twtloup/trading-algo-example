import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
from typing import Dict, List

class DataQualityValidator:
    def __init__(self):
        self.quality_issues = []

    def validate_market_data(self, data_df: pd.DataFrame) -> Dict:
        """
        Comprehensive data quality validation
        """
        issues = []

        # Check for missing data
        missing_data = self._check_missing_data(data_df)
        if missing_data:
            issues.extend(missing_data)

        # Check for price anomalies
        price_anomalies = self._check_price_anomalies(data_df)
        if price_anomalies:
            issues.extend(price_anomalies)

        # Check for gaps in time series
        time_gaps = self._check_time_gaps(data_df)
        if time_gaps:
            issues.extend(time_gaps)

        # Check bid-ask spread validity
        spread_issues = self._check_bid_ask_spreads(data_df)
        if spread_issues:
            issues.extend(spread_issues)

        return {
            'is_valid': len(issues) == 0,
            'issues': issues,
            'quality_score': self._calculate_quality_score(issues)
        }

    def _check_missing_data(self, data_df: pd.DataFrame) -> List[str]:
        """Check for missing values in critical columns"""
        issues = []
        critical_columns = ['Open', 'High', 'Low', 'Close', 'Volume']

        for col in critical_columns:
            if col in data_df.columns:
                null_count = data_df[col].isnull().sum()
                if null_count > 0:
                    issues.append(f"Missing data in {col}: {null_count} records")

        return issues

    def _check_price_anomalies(self, data_df: pd.DataFrame) -> List[str]:
        """Check for unrealistic price movements"""
        issues = []

        if 'Close' in data_df.columns:
            returns = data_df['Close'].pct_change()

            # Check for extreme returns (>20% in 5 minutes)
            extreme_returns = returns[abs(returns) > 0.20]
            if len(extreme_returns) > 0:
                issues.append(f"Extreme price movements detected: {len(extreme_returns)} instances")

            # Check for zero prices
            zero_prices = data_df[data_df['Close'] <= 0]
            if len(zero_prices) > 0:
                issues.append(f"Zero or negative prices detected: {len(zero_prices)} instances")

        return issues

    def _check_time_gaps(self, data_df: pd.DataFrame) -> List[str]:
        """Check for unexpected gaps in time series"""
        issues = []

        if 'Gmt time' in data_df.columns:
            time_series = pd.to_datetime(data_df['Gmt time'])
            time_diffs = time_series.diff()

            # Expected 5-minute intervals
            expected_interval = timedelta(minutes=5)

            # Find gaps larger than 1 hour (outside market hours)
            large_gaps = time_diffs[time_diffs > timedelta(hours=1)]
            if len(large_gaps) > 100:  # Too many gaps
                issues.append(f"Excessive time gaps detected: {len(large_gaps)} instances")

        return issues

    def _check_bid_ask_spreads(self, data_df: pd.DataFrame) -> List[str]:
        """Validate bid-ask spread reasonableness"""
        issues = []

        # This would require both bid and ask data
        # Implementation depends on your data structure

        return issues

    def _calculate_quality_score(self, issues: List[str]) -> float:
        """Calculate overall data quality score (0-100)"""
        if not issues:
            return 100.0

        # Penalty per issue type
        penalty = len(issues) * 10
        return max(0, 100 - penalty)