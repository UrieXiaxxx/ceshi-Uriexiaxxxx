@echo off
chcp 65001 >nul
echo ========================================
echo 创建定时同步任务
echo 每天凌晨1:00执行门店和员工数据同步
echo ========================================

set PYTHON_EXE=C:\Users\xiaqingyu\AppData\Local\Python\pythoncore-3.14-64\python.exe
set SYNC_SCRIPT=D:\ai2603\doc-reader-system\backend\sync_scheduled.py
set LOG_DIR=D:\ai2603\doc-reader-system\backend\logs

:: 创建日志目录
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

:: 创建定时任务
schtasks /create /tn "DocReader_SyncData" /tr "\"%PYTHON_EXE%\" \"%SYNC_SCRIPT%\" >> \"%LOG_DIR%\sync_%%date:~0,10%%.log\" 2>&1" /sc daily /st 01:00 /f

if %errorlevel% equ 0 (
    echo.
    echo [成功] 定时任务已创建！
    echo.
    echo 任务名称: DocReader_SyncData
    echo 执行时间: 每天 01:00
    echo 脚本路径: %SYNC_SCRIPT%
    echo 日志目录: %LOG_DIR%
    echo.
    echo 使用以下命令管理任务:
    echo   查看任务: schtasks /query /tn "DocReader_SyncData"
    echo   手动运行: schtasks /run /tn "DocReader_SyncData"
    echo   删除任务: schtasks /delete /tn "DocReader_SyncData" /f
) else (
    echo.
    echo [失败] 创建定时任务失败，请以管理员身份运行此脚本
)

echo.
pause