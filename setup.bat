@echo off
echo ============================================================
echo  InfraInsight - Automated Setup
echo ============================================================

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install Python 3.12 from python.org
    pause
    exit /b 1
)
echo [OK] Python found

:: Use Python 3.12 specifically if available
set PYTHON=python
where python | findstr "Python312" >nul 2>&1
if not errorlevel 1 (
    for /f "tokens=*" %%i in ('where python ^| findstr "Python312"') do set PYTHON=%%i
)

:: Create virtual environment
echo [1/7] Creating virtual environment...
%PYTHON% -m venv .venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
echo [OK] Virtual environment created

:: Activate and install
echo [2/7] Installing dependencies (this may take 2-3 minutes)...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Dependency installation failed
    pause
    exit /b 1
)
echo [OK] Dependencies installed

:: Create required directories
echo [3/7] Creating directories...
if not exist "data\raw"       mkdir "data\raw"
if not exist "data\processed" mkdir "data\processed"
if not exist "models"         mkdir "models"
if not exist "reports"        mkdir "reports"
if not exist "screenshots"    mkdir "screenshots"
echo [OK] Directories ready

:: Run pipeline
echo [4/7] Running analytics pipeline (dataset + cleaning + ML)...
python run_pipeline.py
if errorlevel 1 (
    echo ERROR: Pipeline failed. Check output above.
    pause
    exit /b 1
)
echo [OK] Pipeline complete

:: Run tests
echo [5/7] Running tests...
python -m pytest tests/ -v --tb=short 2>&1
echo [OK] Tests complete

:: Verify key files
echo [6/7] Verifying generated files...
if not exist "data\raw\infrastructure_metrics.csv" echo WARNING: metrics CSV missing
if not exist "data\processed\cleaned_metrics.csv"  echo WARNING: cleaned CSV missing
if not exist "models\isolation_forest.pkl"          echo WARNING: model file missing
echo [OK] File verification done

echo.
echo ============================================================
echo  Setup Complete!
echo  Run the dashboard: run.bat
echo  Or manually:       streamlit run app.py
echo  Dashboard URL:     http://localhost:8501
echo ============================================================
pause
