@echo off
chcp 65001 >nul
echo 正在檢查並安裝必要套件...
pip install -r requirements.txt
echo 啟動 AI Game Coach...
python ai_game_coach.py
pause
