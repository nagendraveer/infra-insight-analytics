@echo off
echo ============================================================
echo  InfraInsight - Starting Dashboard
echo ============================================================

:: Activate virtual environment
if not exist ".venv\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found. Run setup.bat first.
    pause
    exit /b 1
)
call .venv\Scripts\activate.bat

:: Check if pipeline has been run
if not exist "data\processed\cleaned_metrics.csv" (
    echo [INFO] Processed data not found. Running pipeline first...
    python run_pipeline.py
    if errorlevel 1 (
        echo ERROR: Pipeline failed.
        pause
        exit /b 1
    )
)

if not exist "models\isolation_forest.pkl" (
    echo [INFO] Model not found. Running pipeline...
    python run_pipeline.py
)

echo [OK] All files verified
echo [INFO] Starting Streamlit dashboard...
echo [INFO] Open browser at: http://localhost:8501
echo [INFO] Press Ctrl+C to stop
echo.
streamlit run app.py
