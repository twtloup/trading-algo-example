@echo off
echo ================================================================
echo Kraut Gap Strategy Optimization Launcher
echo ================================================================
echo.
echo This will start the parameter optimization for your DAX strategy.
echo Make sure you have your 5-minute tick data in the dukas_copy folder.
echo.
pause
echo.
echo Starting optimization...
python run_optimization.py
echo.
echo Optimization complete! Check the results folder for outputs.
pause