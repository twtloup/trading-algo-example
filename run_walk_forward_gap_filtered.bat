@echo off
REM Walk-Forward Analysis for Gap-Filtered Opening Range Strategy
REM
REM This runs time-based walk-forward validation to prevent overfitting
REM Tests the gap-filtered strategy across multiple time windows
REM
REM Usage:
REM   run_walk_forward_gap_filtered.bat              Full analysis (default settings)
REM   run_walk_forward_gap_filtered.bat --sample     Quick test (24 months of data)

echo ================================================================================
echo WALK-FORWARD ANALYSIS - GAP-FILTERED OPENING RANGE STRATEGY
echo ================================================================================
echo.
echo Strategy: STRICT gap-based conditional filtering
echo   LONG trades:  Only UP or FLAT gaps
echo   SHORT trades: Only FLAT gaps
echo.
echo Walk-Forward Configuration:
echo   Training period: 12 months
echo   Test period: 1 month
echo   Window type: Rolling (roll forward 1 month each window)
echo.
echo This will test the strategy across multiple time periods to ensure:
echo   1. Parameters are stable across market conditions
echo   2. Performance is consistent out-of-sample
echo   3. No overfitting to specific historical periods
echo.
echo Estimated runtime: 1-3 hours (full dataset)
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+ and add to PATH.
    pause
    exit /b 1
)

REM Run walk-forward analysis
echo Starting walk-forward analysis...
echo.
python run_walk_forward_gap_filtered.py %*

REM Check result
if errorlevel 1 (
    echo.
    echo ERROR: Walk-forward analysis failed. Check log file for details.
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo WALK-FORWARD ANALYSIS COMPLETE
echo ================================================================================
echo.
echo Results have been saved to the results directory.
echo Check the log file for full details.
echo.
echo To analyze results:
echo   1. Review the walk_forward_full_strategy.csv file
echo   2. Check walk_forward_full_strategy_summary.json for aggregate metrics
echo   3. Examine individual window results in window_N/ subdirectories
echo.
pause
