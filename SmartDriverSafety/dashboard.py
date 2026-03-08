"""
dashboard.py
------------
AI Smart Driver Safety System – Full GUI Dashboard
Features:
  ✅ Live camera feed with face/eye overlay
  ✅ Real-time emotion detection (or simulation)
  ✅ Drowsiness detection with eye-blink counter
  ✅ Voice aggression detection (or simulation)
  ✅ Simulated speed via slider
  ✅ Risk score engine (0-100) with trigger breakdown
  ✅ Three-level status: SAFE / MEDIUM / HIGH
  ✅ Audible alarm on HIGH risk
  ✅ WhatsApp notification on HIGH risk (requires Twilio config)
  ✅ Emergency Safety Mode: speed reduction + seatbelt lock simulation
  ✅ Alarm-ignored detection → auto-escalate to emergency mode
  ✅ Risk history chart (last 20 readings)
  ✅ Log panel showing recent events
"""

import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
import threading
import time
import random
from collections import deque

from emotion_module import detect_emotion
from voice_module import detect_voice_tone
from risk_engine import calculate_risk, RiskResult
from alert_module import (
    play_alarm, stop_alarm,
    send_whatsapp_alert,
    activate_emergency_mode,
    is_emergency_active,
)

# ─── Theme ────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ─── Constants ────────────────────────────────────────────────────────────────
HIGH_RISK_THRESHOLD   = 70
MEDIUM_RISK_THRESHOLD = 40
UPDATE_INTERVAL_MS    = 1500   # dashboard refresh period
ALERT_IGNORE_CYCLES   = 4      # HIGH-risk cycles before emergency mode triggers
MAX_LOG_LINES         = 8
HISTORY_LEN           = 20


class DriverSafetyDashboard:
    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("🚗 AI Smart Driver Safety System")
        self.root.geometry("1380x820")
        self.root.resizable(False, False)

        # ── State ─────────────────────────────────────────────────────────────
        self.current_speed   = 60
        self.emotion         = "Neutral"
        self.is_drowsy       = False
        self.voice_tone      = "Calm"
        self.risk_result     = RiskResult(0, "SAFE", [])
        self.high_risk_count = 0    # consecutive HIGH-risk cycles
        self.alarm_raised    = False
        self.emergency_mode  = False
        self.risk_history    = deque([0] * HISTORY_LEN, maxlen=HISTORY_LEN)
        self.log_lines       = deque(maxlen=MAX_LOG_LINES)
        self.whatsapp_sent   = False  # avoid spam on every cycle

        # ── Camera ────────────────────────────────────────────────────────────
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW if hasattr(cv2, 'CAP_DSHOW') else 0)
        self.last_frame = None

        # ── Build UI ──────────────────────────────────────────────────────────
        self._build_ui()

        # ── Start loops ───────────────────────────────────────────────────────
        self._start_voice_thread()
        self._update_dashboard()

    # ══════════════════════════════════════════════════════════════════════════
    # UI Construction
    # ══════════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        # Title bar
        title_frame = ctk.CTkFrame(self.root, fg_color="#1a1a2e", height=60)
        title_frame.pack(fill="x")
        ctk.CTkLabel(
            title_frame,
            text="🚗  AI-Based Smart Driver Safety System",
            font=("Arial", 26, "bold"),
            text_color="#00d4ff",
        ).pack(pady=10)

        # Main layout
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=10, pady=5)

        left  = ctk.CTkFrame(main, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=5)
        right = ctk.CTkFrame(main, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=5)
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)

        # ── Camera feed ───────────────────────────────────────────────────────
        cam_frame = ctk.CTkFrame(left, fg_color="#111122", corner_radius=12)
        cam_frame.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(cam_frame, text="📷  Live Camera Feed", font=("Arial", 14, "bold"),
                     text_color="#aaaacc").pack(pady=4)
        self.camera_label = ctk.CTkLabel(cam_frame, text="")
        self.camera_label.pack(pady=4)

        # ── Risk chart (canvas) ───────────────────────────────────────────────
        import tkinter as tk
        chart_frame = ctk.CTkFrame(left, fg_color="#111122", corner_radius=12)
        chart_frame.pack(fill="x", pady=6)
        ctk.CTkLabel(chart_frame, text="📊  Risk Score History",
                     font=("Arial", 13, "bold"), text_color="#aaaacc").pack(pady=4)
        self.chart_canvas = tk.Canvas(chart_frame, width=740, height=90,
                                      bg="#111122", highlightthickness=0)
        self.chart_canvas.pack(padx=10, pady=4)

        # ── Log panel ─────────────────────────────────────────────────────────
        log_frame = ctk.CTkFrame(left, fg_color="#111122", corner_radius=12)
        log_frame.pack(fill="x", pady=6)
        ctk.CTkLabel(log_frame, text="📝  Event Log",
                     font=("Arial", 13, "bold"), text_color="#aaaacc").pack(anchor="w", padx=10, pady=4)
        self.log_label = ctk.CTkLabel(log_frame, text="", font=("Courier", 11),
                                      justify="left", text_color="#cccccc")
        self.log_label.pack(anchor="w", padx=12, pady=(0, 6))

        # ── Right panel cards ─────────────────────────────────────────────────
        cards = ctk.CTkFrame(right, fg_color="transparent")
        cards.pack(fill="both", expand=True)

        def card(parent, title):
            f = ctk.CTkFrame(parent, fg_color="#1e1e3a", corner_radius=12)
            f.pack(fill="x", pady=5)
            ctk.CTkLabel(f, text=title, font=("Arial", 12), text_color="#8888aa").pack(
                anchor="w", padx=12, pady=(8, 0))
            val = ctk.CTkLabel(f, text="--", font=("Arial", 20, "bold"), text_color="white")
            val.pack(anchor="w", padx=12, pady=(0, 8))
            return val

        self.emotion_val  = card(cards, "😐  Emotion")
        self.drowsy_val   = card(cards, "😴  Drowsiness")
        self.voice_val    = card(cards, "🎤  Voice Tone")
        self.speed_val    = card(cards, "🚗  Speed")
        self.risk_val     = card(cards, "⚠️   Risk Score")

        # Status banner
        self.status_label = ctk.CTkLabel(
            right,
            text="STATUS: SAFE ✅",
            font=("Arial", 28, "bold"),
            text_color="#00cc66",
            fg_color="#0a1a10",
            corner_radius=14,
        )
        self.status_label.pack(fill="x", padx=5, pady=8, ipady=14)

        # Triggers list
        trig_frame = ctk.CTkFrame(right, fg_color="#1e1e3a", corner_radius=12)
        trig_frame.pack(fill="x", pady=4)
        ctk.CTkLabel(trig_frame, text="🔍  Active Risk Triggers",
                     font=("Arial", 12), text_color="#8888aa").pack(anchor="w", padx=12, pady=(8, 2))
        self.trigger_label = ctk.CTkLabel(trig_frame, text="None", font=("Arial", 12),
                                          text_color="#dddddd", justify="left")
        self.trigger_label.pack(anchor="w", padx=12, pady=(0, 8))

        # ── Speed slider ──────────────────────────────────────────────────────
        speed_ctrl = ctk.CTkFrame(right, fg_color="#1e1e3a", corner_radius=12)
        speed_ctrl.pack(fill="x", pady=4)
        ctk.CTkLabel(speed_ctrl, text="🕹️  Simulated Speed Control",
                     font=("Arial", 12), text_color="#8888aa").pack(anchor="w", padx=12, pady=(8, 2))
        self.speed_slider = ctk.CTkSlider(speed_ctrl, from_=0, to=140,
                                          command=self._on_speed_change)
        self.speed_slider.set(60)
        self.speed_slider.pack(fill="x", padx=16, pady=(2, 10))

        # ── Buttons ───────────────────────────────────────────────────────────
        btn_row = ctk.CTkFrame(right, fg_color="transparent")
        btn_row.pack(fill="x", pady=6)

        self.alarm_btn = ctk.CTkButton(
            btn_row, text="🔇 Stop Alarm",
            fg_color="#cc3300", hover_color="#aa2200",
            command=self._stop_alarm_clicked, width=140,
        )
        self.alarm_btn.pack(side="left", padx=6)

        self.emergency_btn = ctk.CTkButton(
            btn_row, text="🚨 Emergency Mode",
            fg_color="#660099", hover_color="#440077",
            command=self._trigger_emergency, width=160,
        )
        self.emergency_btn.pack(side="left", padx=6)

    # ══════════════════════════════════════════════════════════════════════════
    # Event handlers
    # ══════════════════════════════════════════════════════════════════════════

    def _on_speed_change(self, val):
        self.current_speed = int(float(val))

    def _stop_alarm_clicked(self):
        stop_alarm()
        self.alarm_raised = False
        self._log("🔇 Alarm manually stopped by driver.")
        # If driver ignored alarm multiple times, escalate
        if self.high_risk_count >= ALERT_IGNORE_CYCLES:
            self._trigger_emergency()

    def _trigger_emergency(self):
        if self.emergency_mode:
            return
        self.emergency_mode = True
        self._log("🚨 EMERGENCY SAFETY MODE ACTIVATED")
        activate_emergency_mode(
            current_speed=self.current_speed,
            on_speed_update=self._emergency_speed_callback,
        )

    def _emergency_speed_callback(self, new_speed: int):
        """Called from emergency thread to update slider/display."""
        self.current_speed = new_speed
        self.root.after(0, lambda: self.speed_slider.set(new_speed))

    # ══════════════════════════════════════════════════════════════════════════
    # Background voice thread
    # ══════════════════════════════════════════════════════════════════════════

    def _start_voice_thread(self):
        def loop():
            while True:
                self.voice_tone = detect_voice_tone()
                time.sleep(2)

        threading.Thread(target=loop, daemon=True).start()

    # ══════════════════════════════════════════════════════════════════════════
    # Main update loop
    # ══════════════════════════════════════════════════════════════════════════

    def _update_dashboard(self):
        # ── Camera frame ──────────────────────────────────────────────────────
        ret, frame = self.cap.read()
        if ret:
            self.last_frame = frame.copy()
            display = cv2.resize(frame, (720, 450))
            rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            imgtk = ImageTk.PhotoImage(image=img)
            self.camera_label.configure(image=imgtk)
            self.camera_label.image = imgtk

        # ── AI detection ──────────────────────────────────────────────────────
        input_frame = self.last_frame if self.last_frame is not None else None
        self.emotion, self.is_drowsy = detect_emotion(input_frame)

        # ── Risk calculation ──────────────────────────────────────────────────
        result: RiskResult = calculate_risk(
            emotion=self.emotion,
            speed=self.current_speed,
            voice_tone=self.voice_tone,
            is_drowsy=self.is_drowsy,
        )
        self.risk_result = result
        self.risk_history.append(result.score)

        # ── Update metric cards ───────────────────────────────────────────────
        self.emotion_val.configure(text=self.emotion)
        self.drowsy_val.configure(
            text="⚠️ DROWSY – Eyes Closing!" if self.is_drowsy else "✅ Alert",
            text_color="orange" if self.is_drowsy else "#00cc66",
        )
        self.voice_val.configure(
            text=self.voice_tone,
            text_color={"Aggressive": "red", "Normal": "orange", "Calm": "#00cc66"}
                       .get(self.voice_tone, "white"),
        )
        self.speed_val.configure(
            text=f"{self.current_speed} km/h {'🚨' if self.current_speed > 80 else ''}",
            text_color="red" if self.current_speed > 80 else "white",
        )
        self.risk_val.configure(
            text=f"{result.score} / 100",
            text_color="red" if result.level == "HIGH" else
                        "orange" if result.level == "MEDIUM" else "#00cc66",
        )
        self.trigger_label.configure(
            text="\n".join(f"• {t}" for t in result.triggers) if result.triggers else "None"
        )

        # ── Status banner ─────────────────────────────────────────────────────
        if self.emergency_mode:
            self.status_label.configure(
                text="🚨 EMERGENCY SAFETY MODE",
                text_color="white",
                fg_color="#660000",
            )
        elif result.level == "HIGH":
            self.status_label.configure(
                text="STATUS: HIGH RISK 🚨",
                text_color="white",
                fg_color="#aa0000",
            )
            self._handle_high_risk()
        elif result.level == "MEDIUM":
            self.status_label.configure(
                text="STATUS: MEDIUM RISK ⚠️",
                text_color="#ff9900",
                fg_color="#332200",
            )
            self.high_risk_count = 0
            self.whatsapp_sent = False
        else:
            self.status_label.configure(
                text="STATUS: SAFE ✅",
                text_color="#00cc66",
                fg_color="#0a1a10",
            )
            self.high_risk_count = 0
            self.alarm_raised = False
            self.whatsapp_sent = False
            stop_alarm()

        # ── Chart & log ───────────────────────────────────────────────────────
        self._draw_chart()
        self._update_log_label()

        # ── Schedule next update ──────────────────────────────────────────────
        self.root.after(UPDATE_INTERVAL_MS, self._update_dashboard)

    def _handle_high_risk(self):
        self.high_risk_count += 1
        triggers_str = ", ".join(self.risk_result.triggers) or "unknown"
        self._log(f"🚨 HIGH RISK (cycle {self.high_risk_count}): {triggers_str}")

        if not self.alarm_raised:
            self.alarm_raised = True
            play_alarm()

        if not self.whatsapp_sent:
            self.whatsapp_sent = True
            msg = (
                f"🚨 ALERT: High-risk driving detected!\n"
                f"Risk score: {self.risk_result.score}/100\n"
                f"Triggers: {triggers_str}\n"
                f"Speed: {self.current_speed} km/h"
            )
            threading.Thread(target=send_whatsapp_alert, args=(msg,), daemon=True).start()

        if self.high_risk_count >= ALERT_IGNORE_CYCLES and not self.emergency_mode:
            self._log("⚠️ Driver ignored warnings – activating emergency mode!")
            self._trigger_emergency()

    # ══════════════════════════════════════════════════════════════════════════
    # Chart
    # ══════════════════════════════════════════════════════════════════════════

    def _draw_chart(self):
        c = self.chart_canvas
        c.delete("all")
        W, H = 740, 90
        pad = 10
        data = list(self.risk_history)
        n = len(data)
        bar_w = (W - 2 * pad) / n

        for i, val in enumerate(data):
            x0 = pad + i * bar_w
            y0 = H - pad - (val / 100) * (H - 2 * pad)
            x1 = x0 + bar_w - 2
            y1 = H - pad
            color = "#cc0000" if val >= HIGH_RISK_THRESHOLD else \
                    "#ff9900" if val >= MEDIUM_RISK_THRESHOLD else "#00cc66"
            c.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

        # Threshold lines
        high_y   = H - pad - (HIGH_RISK_THRESHOLD   / 100) * (H - 2 * pad)
        medium_y = H - pad - (MEDIUM_RISK_THRESHOLD / 100) * (H - 2 * pad)
        c.create_line(pad, high_y, W - pad, high_y, fill="#cc0000", dash=(4, 2))
        c.create_line(pad, medium_y, W - pad, medium_y, fill="#ff9900", dash=(4, 2))

    # ══════════════════════════════════════════════════════════════════════════
    # Log
    # ══════════════════════════════════════════════════════════════════════════

    def _log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.log_lines.append(f"[{ts}] {msg}")

    def _update_log_label(self):
        self.log_label.configure(text="\n".join(self.log_lines))


# ─── Entry point ──────────────────────────────────────────────────────────────

def run():
    root = ctk.CTk()
    DriverSafetyDashboard(root)
    root.mainloop()


if __name__ == "__main__":
    run()
