@echo off
REM NovoScreen - Cleanup Stopped User Containers

echo ================================================================================
echo NOVOSCREEN - CLEANUP STOPPED CONTAINERS
echo ================================================================================
echo.
echo This will remove all stopped user containers.
echo Running containers will NOT be affected.
echo.
pause

python multi_user_container_manager.py cleanup

echo.
pause
