@echo off
REM Opening Range Gap-Filtered Optimization Runner (Windows)
REM
REM This runs the gap-filtered optimization with STRICT conditional filtering:
REM - LONG trades: Only UP or FLAT gaps
REM - SHORT trades: Only FLAT gaps
REM
REM Usage:
REM   run_opening_range_gap_filtered.bat              Full optimization
REM   run_opening_range_gap_filtered.bat --sample     Quick test (6 months)

echo ================================================================================
echo OPENING RANGE GAP-FILTERED OPTIMIZATION
echo ================================================================================
echo.
echo Strategy: STRICT gap-based conditional filtering
echo   LONG trades:  Only UP or FLAT gaps
echo   SHORT trades: Only FLAT gaps
echo   Range periods: 10-60 minutes (2, 3, 4, 5, 6, 12 candles)
echo.
echo This will test 6,468 parameter combinations
echo Estimated runtime: 1-2 hours (full dataset)
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+ and add to PATH.
    pause
    exit /b 1
)

REM Run optimization
echo Starting optimization...
echo.
python run_opening_range_gap_filtered.py %*

REM Check result
if errorlevel 1 (
    echo.
    echo ERROR: Optimization failed. Check gap_filtered_optimization.log for details.
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo OPTIMIZATION COMPLETE
echo ================================================================================
echo.
echo Results have been saved to the results directory.
echo Check gap_filtered_optimization.log for full details.
echo.
echo To analyze results, run:
echo   python analyze_opening_range_detailed.py
echo.
pause
