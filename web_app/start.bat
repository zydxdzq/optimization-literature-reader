@echo off
chcp 65001 >nul
echo ==========================================
echo    文献阅读AI助手 - 启动脚本
echo ==========================================
echo.

REM Check if running in the correct directory
if not exist "backend\main.py" (
    echo [错误] 请在 web_app 目录下运行此脚本
    pause
    exit /b 1
)

echo [1/3] 检查依赖...
pip list | findstr "fastapi" >nul
if errorlevel 1 (
    echo [提示] 正在安装依赖...
    pip install -r requirements.txt
) else (
    echo [OK] 依赖已安装
)

echo.
echo [2/3] 启动后端服务...
start "后端服务" cmd /k "cd backend && python main.py"

echo [3/3] 等待后端启动...
timeout /t 3 /nobreak >nul

echo [OK] 启动前端界面...
cd frontend
streamlit run app.py

echo.
echo ==========================================
echo 服务已启动:
echo - 后端: http://localhost:8000
echo - 前端: http://localhost:8501
echo ==========================================
pause
