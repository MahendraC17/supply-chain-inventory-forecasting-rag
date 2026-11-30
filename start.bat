REM REDUNDANT: run.py already starts Docker
@echo off
setlocal

echo       NORTHSTAR - STARTUP

docker desktop start
if errorlevel 1 (
    echo ERROR: Could not start Docker Desktop.
    exit /b 1)


:WAIT_DOCKER
docker info >nul 2>&1
if errorlevel 1 (
    timeout /t 2 /nobreak >nul
    goto WAIT_DOCKER)

echo Docker Engine is ready.


docker compose up -d
if errorlevel 1 (
    echo ERROR: Could not start PostgreSQL.
    exit /b 1)

echo.
echo NorthStar infrastructure started.

docker compose ps

endlocal
