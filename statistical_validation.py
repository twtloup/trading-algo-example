import numpy as np
from scipy import stats
import pandas as pd
from typing import Dict, List, Tuple

class StatisticalValidator:
    def __init__(self, min_trades=30, significance_level=0.05):
        self.min_trades = min_trades
        self.alpha = significance_level

    def validate_sample_size(self, trades: List) -> bool:
        """Ensure minimum sample size for statistical significance"""
        if len(trades) < self.min_trades:
            raise ValueError(f"Insufficient trades: {len(trades)} < {self.min_trades}")
        return True

    def sharpe_ratio_confidence_interval(self, returns: np.array) -> Tuple[float, float, float]:
        """Calculate Sharpe ratio with confidence intervals"""
        if len(returns) < self.min_trades:
            return np.nan, np.nan, np.nan

        sharpe = np.mean(returns) / np.std(returns, ddof=1) * np.sqrt(252) if np.std(returns) > 0 else 0

        # Bootstrap confidence interval
        n_bootstrap = 1000
        bootstrap_sharpes = []

        for _ in range(n_bootstrap):
            sample = np.random.choice(returns, size=len(returns), replace=True)
            if np.std(sample) > 0:
                boot_sharpe = np.mean(sample) / np.std(sample, ddof=1) * np.sqrt(252)
                bootstrap_sharpes.append(boot_sharpe)

        ci_lower = np.percentile(bootstrap_sharpes, 2.5)
        ci_upper = np.percentile(bootstrap_sharpes, 97.5)

        return sharpe, ci_lower, ci_upper

    def multiple_testing_correction(self, p_values: List[float], method='bonferroni') -> List[float]:
        """Apply multiple testing correction"""
        if method == 'bonferroni':
            return [min(p * len(p_values), 1.0) for p in p_values]
        elif method == 'fdr':
            # Benjamini-Hochberg procedure
            sorted_pvals = sorted(enumerate(p_values), key=lambda x: x[1])
            n = len(p_values)
            corrected = [0] * n

            for i, (orig_idx, p) in enumerate(sorted_pvals):
                corrected[orig_idx] = min(p * n / (i + 1), 1.0)

            return corrected

    def regime_stability_test(self, period_returns: List[np.array]) -> Dict:
        """Test for parameter stability across regimes"""
        if len(period_returns) < 3:
            return {'stable': True, 'p_value': 1.0}

        # Kruskal-Wallis test for equal medians across periods
        try:
            h_stat, p_value = stats.kruskal(*period_returns)
            return {
                'stable': p_value > self.alpha,
                'p_value': p_value,
                'h_statistic': h_stat
            }
        except:
            return {'stable': True, 'p_value': 1.0}