@echo off
setlocal enabledelayedexpansion
REM AVERT Platform - Easy Startup Script for Windows
REM This script does everything automatically!

echo ============================================================
echo   AVERT Platform - Automated Startup
echo ============================================================
echo.

REM Find Python executable
set PYTHON_CMD=python
python --version >nul 2>&1
if errorlevel 1 (
    set PYTHON_CMD=python3
    python3 --version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python is not installed or not in PATH
        echo.
        echo Please install Python 3.9+ from:
        echo https://www.python.org/downloads/
        echo Make sure to check "Add Python to PATH" during installation
        echo.
        pause
        exit /b 1
    )
)
echo    Found Python: %PYTHON_CMD%
%PYTHON_CMD% --version
echo.

REM Check if Docker is installed (optional - can skip if not needed)
docker --version >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Docker is not installed or not in PATH
    echo    You can install it later, but PostgreSQL won't start automatically
    echo    For now, continuing without Docker check...
    set DOCKER_AVAILABLE=0
) else (
    set DOCKER_AVAILABLE=1
    echo [1/5] Checking Docker...
    docker ps >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] Docker is not running. Starting PostgreSQL might fail.
        echo    Please start Docker Desktop if you want to use Docker PostgreSQL.
        echo    Continuing anyway...
    ) else (
        echo    OK: Docker is running
    )
    echo.
    
    if !DOCKER_AVAILABLE!==1 (
        echo [2/5] Starting PostgreSQL container...
        docker-compose up -d
        if errorlevel 1 (
            echo [WARNING] Failed to start PostgreSQL container
            echo    This might be okay if PostgreSQL is already running or you're using a different setup
            echo    Continuing anyway...
        ) else (
            echo    OK: PostgreSQL container started
        )
        echo.
        
        echo [3/5] Waiting for database to be ready...
        timeout /t 10 /nobreak >nul
        echo    OK: Database should be ready
        echo.
    )
)

echo [4/5] Setting up Python environment...
if not exist "venv" (
    echo    Creating virtual environment...
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        echo    Trying with --clear flag...
        %PYTHON_CMD% -m venv venv --clear
        if errorlevel 1 (
            echo [ERROR] Still failed. Please check Python installation.
            pause
            exit /b 1
        )
    )
    echo    OK: Virtual environment created
) else (
    echo    OK: Virtual environment already exists
)
echo.

echo    Activating virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    if errorlevel 1 (
        echo [ERROR] Failed to activate virtual environment
        echo    Trying to recreate virtual environment...
        rmdir /s /q venv 2>nul
        %PYTHON_CMD% -m venv venv
        call venv\Scripts\activate.bat
        if errorlevel 1 (
            echo [ERROR] Still failed. Please check Python installation.
            pause
            exit /b 1
        )
    )
) else (
    echo [ERROR] Virtual environment scripts not found
    echo    Recreating virtual environment...
    rmdir /s /q venv 2>nul
    %PYTHON_CMD% -m venv venv
    call venv\Scripts\activate.bat
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
)
echo    OK: Virtual environment activated
echo.

REM Find pip
set PIP_CMD=pip
pip --version >nul 2>&1
if errorlevel 1 (
    set PIP_CMD=python -m pip
)

echo    Installing/updating dependencies...
echo    This may take a few minutes on first run...
%PIP_CMD% install --upgrade pip >nul 2>&1
%PIP_CMD% install -r requirements.txt
if errorlevel 1 (
    echo [WARNING] Some dependencies failed to install
    echo    Trying to install individually...
    %PIP_CMD% install fastapi uvicorn sqlalchemy psycopg2-binary geoalchemy2 pydantic python-multipart
    if errorlevel 1 (
        echo [ERROR] Critical dependencies failed to install
        echo    Please check your internet connection and try again
        echo    Or install manually: pip install -r requirements.txt
        pause
        exit /b 1
    )
)

REM Ensure WebSocket support is installed
echo    Ensuring WebSocket support...
%PIP_CMD% install websockets --quiet >nul 2>&1
%PIP_CMD% install 'uvicorn[standard]' --quiet >nul 2>&1
echo    OK: Dependencies installed
echo.

echo [5/5] Initializing database...
%PYTHON_CMD% backend\init_sample_data.py
if errorlevel 1 (
    echo [WARNING] Database initialization had issues
    echo    This might be okay if database is already set up
    echo    Continuing anyway...
)
echo.

echo ============================================================
echo   Starting AVERT Platform...
echo ============================================================
echo.
echo   Dashboard will be available at: http://localhost:8000
echo   API Documentation: http://localhost:8000/docs
echo.
echo   Press CTRL+C to stop the server
echo ============================================================
echo.

%PYTHON_CMD% run.py

if errorlevel 1 (
    echo.
    echo [ERROR] Application failed to start
    echo.
    echo Troubleshooting:
    echo 1. Make sure Docker PostgreSQL is running: docker-compose up -d
    echo 2. Check if port 8000 is available
    echo 3. Check terminal output above for specific errors
    echo.
)

pause

