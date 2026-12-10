import json
import os
import threading
import time
from io import BytesIO

import customtkinter as ctk
import mss
from PIL import Image
from google import genai
from google.genai import types

CONFIG_FILE = "config.json"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AIGameCoachApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AI Game Coach - 即時螢幕分析教練")
        self.geometry("440x680")
        self.minsize(380, 520)

        self.is_running = False
        self.is_analyzing = False
        self.worker_thread = None
        self.client = None
        self.last_advice = ""

        self.config_data = self.load_config()
        self.monitors = self.get_monitors()

        self.build_ui()
        self.apply_saved_config()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "api_key": "",
            "game_name": "",
            "interval": 8,
            "monitor_idx": 1,
            "always_on_top": True,
            "opacity": 0.92,
            "model": "gemini-2.5-flash",
        }

    def save_config(self):
        self.config_data["api_key"] = self.api_key_entry.get().strip()
        self.config_data["game_name"] = self.game_entry.get().strip()
        self.config_data["interval"] = int(self.interval_slider.get())
        self.config_data["always_on_top"] = bool(self.topmost_var.get())
        self.config_data["opacity"] = round(float(self.opacity_slider.get()), 2)
        try:
            idx = int(self.monitor_menu.get().split(":")[0].replace("螢幕 ", ""))
            self.config_data["monitor_idx"] = idx
        except Exception:
            self.config_data["monitor_idx"] = 1

        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f, ensure_ascii=False, indent=2)

    def get_monitors(self):
        with mss.mss() as sct:
            result = []
            for i, m in enumerate(sct.monitors[1:], start=1):
                result.append(f"螢幕 {i}: {m['width']}x{m['height']}")
            return result or ["螢幕 1: 主螢幕"]

    def build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(14, 6))

        ctk.CTkLabel(
            header,
            text="AI GAME COACH",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#38BDF8",
        ).pack(side="left")

        self.status_badge = ctk.CTkLabel(
            header,
            text="● 待命中",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#94A3B8",
        )
        self.status_badge.pack(side="right")

        # Settings Card
        settings = ctk.CTkFrame(self, corner_radius=12)
        settings.pack(fill="x", padx=16, pady=6)

        # API Key
        ctk.CTkLabel(settings, text="Gemini API Key", font=ctk.CTkFont(size=12, weight="bold")).pack(
            anchor="w", padx=12, pady=(10, 2)
        )
        self.api_key_entry = ctk.CTkEntry(
            settings, placeholder_text="貼上你的 Gemini API Key (Google AI Studio 免費取得)", show="*"
        )
        self.api_key_entry.pack(fill="x", padx=12, pady=(0, 8))

        # Game Name + Monitor Row
        row1 = ctk.CTkFrame(settings, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=(0, 8))

        left_col = ctk.CTkFrame(row1, fg_color="transparent")
        left_col.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkLabel(left_col, text="目前遊戲 / 軟體", font=ctk.CTkFont(size=12)).pack(anchor="w")
        self.game_entry = ctk.CTkEntry(left_col, placeholder_text="例如：第五人格、Valorant、一般電腦操作")
        self.game_entry.pack(fill="x", pady=(2, 0))

        right_col = ctk.CTkFrame(row1, fg_color="transparent")
        right_col.pack(side="right", fill="x", expand=True, padx=(6, 0))
        ctk.CTkLabel(right_col, text="監控螢幕", font=ctk.CTkFont(size=12)).pack(anchor="w")
        self.monitor_menu = ctk.CTkOptionMenu(right_col, values=self.monitors)
        self.monitor_menu.pack(fill="x", pady=(2, 0))

        # Interval Slider
        interval_row = ctk.CTkFrame(settings, fg_color="transparent")
        interval_row.pack(fill="x", padx=12, pady=(0, 6))
        self.interval_label = ctk.CTkLabel(interval_row, text="自動分析頻率：每 8 秒", font=ctk.CTkFont(size=12))
        self.interval_label.pack(side="left")
        self.interval_slider = ctk.CTkSlider(
            interval_row, from_=3, to=30, number_of_steps=27, command=self.on_interval_change
        )
        self.interval_slider.pack(side="right", fill="x", expand=True, padx=(10, 0))

        # Overlay Controls (Always on top + Opacity)
        overlay_row = ctk.CTkFrame(settings, fg_color="transparent")
        overlay_row.pack(fill="x", padx=12, pady=(2, 10))

        self.topmost_var = ctk.BooleanVar(value=True)
        self.topmost_switch = ctk.CTkSwitch(
            overlay_row, text="視窗置頂", variable=self.topmost_var, command=self.toggle_topmost
        )
        self.topmost_switch.pack(side="left")

        self.opacity_label = ctk.CTkLabel(overlay_row, text="透明度 92%", font=ctk.CTkFont(size=12))
        self.opacity_label.pack(side="left", padx=(14, 6))
        self.opacity_slider = ctk.CTkSlider(
            overlay_row, from_=0.45, to=1.0, number_of_steps=11, width=100, command=self.on_opacity_change
        )
        self.opacity_slider.pack(side="right")

        # Action Buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=6)

        self.toggle_btn = ctk.CTkButton(
            btn_row,
            text="▶ 開始持續分析",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#0284C7",
            hover_color="#0369A1",
            command=self.toggle_monitoring,
        )
        self.toggle_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.snap_btn = ctk.CTkButton(
            btn_row,
            text="⚡ 立即分析一次",
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#334155",
            hover_color="#475569",
            command=self.analyze_once_async,
        )
        self.snap_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))

        # Live Output Area
        ctk.CTkLabel(
            self, text="即時 AI 教練分析", font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", padx=18, pady=(6, 2))

        self.output_box = ctk.CTkTextbox(
            self,
            corner_radius=12,
            font=ctk.CTkFont(size=14),
            wrap="word",
        )
        self.output_box.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        self.append_log(
            "歡迎使用 AI Game Coach 桌面版！\n"
            "1. 貼上你的 Gemini API Key\n"
            "2. 選擇要監控的螢幕與頻率\n"
            "3. 點擊「開始持續分析」，AI 就會定時觀看你的畫面並給出即時建議。\n"
            "提示：開啟「視窗置頂」並調低透明度，即可當成遊戲懸浮視窗使用。"
        )

    def apply_saved_config(self):
        self.api_key_entry.insert(0, self.config_data.get("api_key", ""))
        self.game_entry.insert(0, self.config_data.get("game_name", ""))
        interval = self.config_data.get("interval", 8)
        self.interval_slider.set(interval)
        self.on_interval_change(interval)

        topmost = self.config_data.get("always_on_top", True)
        self.topmost_var.set(topmost)
        self.toggle_topmost()

        opacity = self.config_data.get("opacity", 0.92)
        self.opacity_slider.set(opacity)
        self.on_opacity_change(opacity)

        saved_idx = self.config_data.get("monitor_idx", 1)
        if 1 <= saved_idx <= len(self.monitors):
            self.monitor_menu.set(self.monitors[saved_idx - 1])

    def on_interval_change(self, value):
        sec = int(value)
        self.interval_label.configure(text=f"自動分析頻率：每 {sec} 秒")

    def on_opacity_change(self, value):
        val = float(value)
        self.opacity_label.configure(text=f"透明度 {int(val * 100)}%")
        self.attributes("-alpha", val)

    def toggle_topmost(self):
        self.attributes("-topmost", bool(self.topmost_var.get()))

    def set_status(self, text, color):
        self.after(0, lambda: self.status_badge.configure(text=text, text_color=color))

    def append_log(self, text, clear_first=False):
        def _update():
            self.output_box.configure(state="normal")
            if clear_first:
                self.output_box.delete("1.0", "end")
            self.output_box.insert("end", text + "\n\n")
            self.output_box.see("end")
            self.output_box.configure(state="disabled")

        self.after(0, _update)

    def init_client(self):
        api_key = self.api_key_entry.get().strip()
        if not api_key:
            self.append_log("⚠️ 請先輸入 Gemini API Key！可前往 Google AI Studio 免費申請。")
            return False
        self.save_config()
        try:
            self.client = genai.Client(api_key=api_key)
            return True
        except Exception as e:
            self.append_log(f"❌ 初始化 API 失敗：{e}")
            return False

    def capture_screen_bytes(self):
        try:
            idx = int(self.monitor_menu.get().split(":")[0].replace("螢幕 ", ""))
        except Exception:
            idx = 1

        with mss.mss() as sct:
            monitor = sct.monitors[idx] if idx < len(sct.monitors) else sct.monitors[1]
            sct_img = sct.grab(monitor)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

        # Resize to max 1280px wide for fast upload & lower token cost
        max_w = 1280
        if img.width > max_w:
            ratio = max_w / img.width
            img = img.resize((max_w, int(img.height * ratio)), Image.Resampling.LANCZOS)

        buf = BytesIO()
        img.save(buf, format="JPEG", quality=75)
        return buf.getvalue()

    def run_single_analysis(self):
        if self.is_analyzing:
            return
        self.is_analyzing = True
        self.set_status("● 分析畫面中...", "#F59E0B")

        try:
            img_bytes = self.capture_screen_bytes()
            game_name = self.game_entry.get().strip() or "電腦畫面 / 遊戲"

            prompt = (
                f"你是一位即時電競與電腦操作 AI 教練。使用者目前正在進行：{game_name}。\n"
                "請根據這張最新螢幕畫面，用繁體中文給出「簡短、直接、可立刻執行」的即時建議（3 點以內，總字數控制在 120 字內）：\n"
                "1. 目前局勢/狀態判斷\n"
                "2. 下一步最佳行動或注意風險\n"
                "如果畫面沒有明顯變化或只是桌面待機，請簡短一句話帶過即可。"
            )

            response = self.client.models.generate_content(
                model=self.config_data.get("model", "gemini-2.5-flash"),
                contents=[
                    types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
                    prompt,
                ],
            )
            now_str = time.strftime("%H:%M:%S")
            text = (response.text or "（無回應）").strip()
            self.append_log(f"【{now_str}】\n{text}")
        except Exception as e:
            self.append_log(f"❌ 分析錯誤：{e}")
        finally:
            self.is_analyzing = False
            if self.is_running:
                self.set_status("● 持續監控中", "#22C55E")
            else:
                self.set_status("● 待命中", "#94A3B8")

    def analyze_once_async(self):
        if not self.init_client():
            return
        threading.Thread(target=self.run_single_analysis, daemon=True).start()

    def toggle_monitoring(self):
        if self.is_running:
            self.is_running = False
            self.toggle_btn.configure(text="▶ 開始持續分析", fg_color="#0284C7", hover_color="#0369A1")
            self.set_status("● 已停止", "#94A3B8")
            self.append_log("⏹ 已停止持續螢幕分析。")
            return

        if not self.init_client():
            return

        self.is_running = True
        self.toggle_btn.configure(text="⏹ 停止分析", fg_color="#DC2626", hover_color="#B91C1C")
        self.set_status("● 持續監控中", "#22C55E")
        self.append_log("▶ 已啟動即時螢幕監控...", clear_first=True)

        self.worker_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.worker_thread.start()

    def monitor_loop(self):
        while self.is_running:
            self.run_single_analysis()
            interval = int(self.interval_slider.get())
            for _ in range(interval * 5):
                if not self.is_running:
                    break
                time.sleep(0.2)


if __name__ == "__main__":
    app = AIGameCoachApp()
    app.mainloop()
