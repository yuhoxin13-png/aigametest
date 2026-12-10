========================================
  AI Game Coach - 即時螢幕分析桌面應用程式
========================================

【方法一：一鍵打包成獨立 .exe（最推薦）】
1. 確認電腦已安裝 Python 3.10 以上（安裝時務必勾選 "Add python.exe to PATH"）。
2. 直接雙擊 `build_exe.bat`。
3. 等待約 1~2 分鐘，完成後會自動打開 `dist` 資料夾，裡面就是獨立的 `AI_Game_Coach.exe`！

【方法二：不打包直接執行】
- 直接雙擊 `start.bat` 即可啟動。

【方法三：電腦完全不想裝 Python（用 GitHub 雲端免費編譯 .exe）】
1. 在 GitHub 建立一個新 Repository，將本資料夾所有檔案（包含 `.github` 資料夾）上傳。
2. 點選上方分頁「Actions」→ 選擇「Build Windows EXE」→ 點擊「Run workflow」。
3. 等約 2 分鐘跑完後，點進去即可直接下載編譯好的 `AI_Game_Coach.exe`。

【取得免費 Gemini API Key】
前往 https://aistudio.google.com/apikey 建立 API Key，貼入程式中即可使用。
