@echo off
chcp 65001 >nul
echo ========================================
echo   AI Game Coach 一鍵打包 .exe 工具
echo ========================================
echo.
python --version >nul 2>&1
if errorlevel 1 (
    echo [錯誤] 找不到 Python！請先前往 https://www.python.org/downloads/ 安裝 Python，
    echo 安裝時請務必勾選底部的「Add python.exe to PATH」。
    pause
    exit /b 1
)

echo [1/3] 正在安裝必要套件...
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

echo.
echo [2/3] 正在編譯打包為獨立的 AI_Game_Coach.exe（約需 1~2 分鐘，請稍候）...
pyinstaller --noconfirm --onefile --windowed ^
    --name "AI_Game_Coach" ^
    --collect-all customtkinter ^
    --collect-all google.genai ^
    ai_game_coach.py

echo.
if exist "dist\AI_Game_Coach.exe" (
    echo [3/3] 打包成功！
    echo 請開啟 dist 資料夾，直接雙擊 AI_Game_Coach.exe 即可使用。
    explorer dist
) else (
    echo [錯誤] 打包過程發生問題，請查看上方錯誤訊息。
)
pause
