"""
main.py
-------
CLI entry point for the AI Smart Driver Safety System.
Run this for a terminal-based demo without a camera.
For the full GUI dashboard, run: python dashboard.py
"""

import time
from emotion_module import detect_emotion
from voice_module import detect_voice_tone
from speed_module import get_current_speed
from risk_engine import calculate_risk
from alert_module import play_alarm, stop_alarm, send_whatsapp_alert, activate_emergency_mode

print("=" * 60)
print("🚗  AI Smart Driver Safety System  –  CLI Mode")
print("=" * 60)
print("Tip: Run  python dashboard.py  for the full GUI.\n")

HIGH_RISK_THRESHOLD = 70
ALERT_IGNORE_CYCLES = 3

consecutive_high = 0

try:
    while True:

        print("\n🔍 Monitoring Driver Behaviour …")

        emotion, is_drowsy = detect_emotion(None)   # None → simulation mode
        voice_tone         = detect_voice_tone()
        speed              = get_current_speed()
        result             = calculate_risk(emotion, speed, voice_tone, is_drowsy)

        print(f"  😐 Emotion   : {emotion}")
        print(f"  😴 Drowsy    : {'YES ⚠️' if is_drowsy else 'No'}")
        print(f"  🎤 Voice     : {voice_tone}")
        print(f"  🚗 Speed     : {speed} km/h")
        print(f"  ⚠️  Risk      : {result.score}/100  [{result.level}]")
        if result.triggers:
            print(f"  🔍 Triggers  : {', '.join(result.triggers)}")

        if result.level == "HIGH":
            consecutive_high += 1
            print(f"\n  🚨 HIGH RISK DETECTED! (consecutive: {consecutive_high})")
            play_alarm()
            send_whatsapp_alert(
                f"🚨 HIGH RISK: {', '.join(result.triggers)} | Speed: {speed} km/h"
            )
            if consecutive_high >= ALERT_IGNORE_CYCLES:
                print("  🚨 Driver ignoring warnings – activating Emergency Mode!")
                activate_emergency_mode(current_speed=speed)
                consecutive_high = 0
        else:
            consecutive_high = 0
            stop_alarm()

        time.sleep(3)

except KeyboardInterrupt:
    print("\n\n👋 System stopped by user.")