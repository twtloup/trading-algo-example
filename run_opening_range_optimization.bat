@echo off
REM Opening Range Breakout Strategy - Windows Batch Runner
REM
REM Usage:
REM   run_opening_range_optimization.bat                  - Full optimization
REM   run_opening_range_optimization.bat --sample         - Sample mode (6 months)
REM   run_opening_range_optimization.bat --skip-validation - Skip validation

echo ================================================================================
echo OPENING RANGE BREAKOUT STRATEGY OPTIMIZATION
echo ================================================================================
echo.

python run_opening_range_optimization.py %*

echo.
echo ================================================================================
echo OPTIMIZATION COMPLETE
echo ================================================================================
echo.
echo Press any key to exit...
pause >nul
