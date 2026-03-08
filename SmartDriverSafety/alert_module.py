"""
alert_module.py
---------------
Handles all alert and notification actions:
  - Audible alarm (cross-platform: pygame → playsound → winsound → beep)
  - WhatsApp / SMS notification via Twilio (optional – configure credentials)
  - Emergency safety mode (simulated: speed reduction + seatbelt lock)

Configuration
-------------
Set these environment variables (or edit the constants below) to enable
WhatsApp alerts via Twilio:

  TWILIO_SID          – your Twilio Account SID
  TWILIO_TOKEN        – your Twilio Auth Token
  TWILIO_WHATSAPP_FROM – e.g. "whatsapp:+14155238886"
  EMERGENCY_CONTACT   – recipient phone, e.g. "whatsapp:+919876543210"
"""

import os
import threading
import time

# ─── Twilio / WhatsApp config ─────────────────────────────────────────────────
TWILIO_SID = os.getenv("TWILIO_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN", "")
TWILIO_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
EMERGENCY_CONTACT = os.getenv("EMERGENCY_CONTACT", "whatsapp:+910000000000")

# ─── Internal state ───────────────────────────────────────────────────────────
_alarm_active = threading.Event()
_emergency_mode_active = False
_simulated_speed = [100]   # mutable so emergency thread can reduce it


# ─── Audio alarm ──────────────────────────────────────────────────────────────

def _play_sound_loop(wav_path: str = "beep.wav"):
    """Inner loop that plays the alarm until _alarm_active is cleared."""
    while _alarm_active.is_set():
        _try_play(wav_path)
        time.sleep(0.1)


def _try_play(wav_path: str):
    # 1. pygame (cross-platform, preferred)
    try:
        import pygame
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        if os.path.exists(wav_path):
            sound = pygame.mixer.Sound(wav_path)
            sound.play()
            pygame.time.wait(int(sound.get_length() * 1000))
            return
    except Exception:
        pass

    # 2. playsound (simple cross-platform)
    try:
        from playsound import playsound
        if os.path.exists(wav_path):
            playsound(wav_path, block=True)
            return
    except Exception:
        pass

    # 3. winsound (Windows only)
    try:
        import winsound
        winsound.Beep(2500, 700)
        return
    except Exception:
        pass

    # 4. Console beep fallback
    print("\a", end="", flush=True)


def play_alarm(wav_path: str = "beep.wav"):
    """Start the audible alarm (non-blocking)."""
    if not _alarm_active.is_set():
        _alarm_active.set()
        t = threading.Thread(target=_play_sound_loop, args=(wav_path,), daemon=True)
        t.start()
        print("🔊 Alarm started.")


def stop_alarm():
    """Stop the audible alarm."""
    _alarm_active.clear()
    print("🔇 Alarm stopped.")


# ─── WhatsApp / SMS notification ─────────────────────────────────────────────

def send_whatsapp_alert(message: str):
    """
    Send a WhatsApp message to EMERGENCY_CONTACT via Twilio.
    Fails silently (with a console warning) if credentials are absent.
    """
    if not TWILIO_SID or not TWILIO_TOKEN:
        print(f"[alert_module] ⚠️  Twilio not configured. Would have sent:\n  → {message}")
        return

    try:
        from twilio.rest import Client
        client = Client(TWILIO_SID, TWILIO_TOKEN)
        msg = client.messages.create(
            body=message,
            from_=TWILIO_FROM,
            to=EMERGENCY_CONTACT,
        )
        print(f"[alert_module] ✅ WhatsApp alert sent: SID {msg.sid}")
    except Exception as e:
        print(f"[alert_module] ❌ WhatsApp alert failed: {e}")


# ─── Emergency Safety Mode ────────────────────────────────────────────────────

def _emergency_sequence(on_speed_update=None):
    """
    Simulated emergency response:
      1. Lock seatbelt (simulated)
      2. Gradually slow the vehicle to 30 km/h
    """
    global _emergency_mode_active
    print("\n🚨 EMERGENCY SAFETY MODE ACTIVATED")
    print("🔒 Seatbelt LOCKED")

    # Gradual speed reduction
    while _simulated_speed[0] > 30:
        _simulated_speed[0] = max(30, _simulated_speed[0] - 5)
        print(f"   🛑 Reducing speed → {_simulated_speed[0]} km/h")
        if on_speed_update:
            on_speed_update(_simulated_speed[0])
        time.sleep(0.8)

    print("✅ Vehicle stabilised at 30 km/h. Please pull over safely.")
    _emergency_mode_active = False


def activate_emergency_mode(current_speed: int = 100, on_speed_update=None):
    """
    Activate emergency safety mode (non-blocking).
    on_speed_update: optional callback(speed: int) so the dashboard can
                     reflect the simulated speed reduction in real-time.
    """
    global _emergency_mode_active, _simulated_speed
    if _emergency_mode_active:
        return  # Already running

    _emergency_mode_active = True
    _simulated_speed[0] = current_speed

    send_whatsapp_alert(
        f"🚨 EMERGENCY: Your driver is in danger! "
        f"Risk detected at speed {current_speed} km/h. "
        f"Emergency safety mode has been activated."
    )

    t = threading.Thread(
        target=_emergency_sequence,
        kwargs={"on_speed_update": on_speed_update},
        daemon=True,
    )
    t.start()


def is_emergency_active() -> bool:
    return _emergency_mode_active
