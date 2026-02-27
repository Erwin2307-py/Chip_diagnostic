@echo off
REM NovoScreen - Create User Container
REM Creates a new isolated container for each user

echo ================================================================================
echo NOVOSCREEN - CREATE USER CONTAINER
echo ================================================================================
echo.

REM Check if user ID provided
if "%1"=="" (
    echo Creating container with auto-generated user ID...
    python multi_user_container_manager.py create
) else (
    echo Creating container for user: %1
    python multi_user_container_manager.py create %1
)

echo.
pause
