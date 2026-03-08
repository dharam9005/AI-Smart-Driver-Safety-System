# 🚗 AI-Based Smart Driver Safety System

A real-time driver monitoring system that uses computer vision, audio analysis, and AI to detect dangerous driving conditions and trigger safety responses.

---

## Features

| Module | What it does |
|--------|-------------|
| **Emotion Detection** | Detects 7 emotions (Angry, Fear, Sad, Happy…) from camera using MTCNN + Keras |
| **Drowsiness Detection** | Monitors eye closure with Haar cascades + frame counter |
| **Voice Aggression** | Measures microphone RMS amplitude → Calm / Normal / Aggressive |
| **Speed Monitoring** | Slider-controlled simulation (replace with OBD-II / GPS for production) |
| **Risk Engine** | Weighted 0–100 score with three levels: SAFE / MEDIUM / HIGH |
| **Audible Alarm** | Cross-platform sound (pygame → playsound → winsound → beep) |
| **WhatsApp Alert** | Twilio-powered notification to emergency contact |
| **Emergency Mode** | Simulated gradual speed reduction + seatbelt lock on ignored alerts |
| **Risk History Chart** | 20-reading bar chart with colour-coded thresholds |
| **Event Log** | Timestamped on-screen activity log |

---

## Risk Score Breakdown

| Factor | Weight |
|--------|--------|
| Angry emotion | +40 |
| Fear emotion | +25 |
| Disgust emotion | +15 |
| Sad emotion | +10 |
| Critical overspeed (≥120 km/h) | +40 |
| Overspeed (≥100 km/h) | +30 |
| Above limit (≥80 km/h) | +15 |
| Aggressive voice | +25 |
| Drowsiness detected | +35 |

- **0–39** → SAFE ✅  
- **40–69** → MEDIUM RISK ⚠️ (warning issued)  
- **70–100** → HIGH RISK 🚨 (alarm + WhatsApp + escalation)

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2a. Launch GUI dashboard (recommended)
python app.py

# 2b. Run CLI-only demo
python main.py
```

---

## WhatsApp / SMS Alerts (Twilio)

Set these environment variables before running:

```bash
set TWILIO_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
set TWILIO_TOKEN=your_auth_token
set TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
set EMERGENCY_CONTACT=whatsapp:+91XXXXXXXXXX
```

Without these, the system logs what it *would* send and continues normally.

---

## Emotion Model

Place your pre-trained Keras model at `emotion_model.h5` in the project directory.  
The model should accept **64×64 greyscale** images and output 7-class softmax scores for:  
`[Angry, Disgust, Fear, Happy, Sad, Surprise, Neutral]`

If the file is absent, the system runs in **simulation mode** automatically.

---

## Emergency Safety Mode

When the driver ignores HIGH-RISK alerts for **4 consecutive cycles** (~6 seconds):

1. 📲 WhatsApp alert sent to emergency contact  
2. 🔒 Seatbelt locked (simulated)  
3. 🛑 Vehicle speed gradually reduced to 30 km/h (simulated)  

The speed slider on the dashboard updates in real time to reflect the simulated deceleration.

---

## File Structure

```
SmartDriverSafety/
├── app.py              ← GUI launcher
├── main.py             ← CLI demo
├── dashboard.py        ← Full GUI dashboard
├── emotion_module.py   ← Emotion + drowsiness detection
├── voice_module.py     ← Voice aggression detection
├── speed_module.py     ← Speed provider (simulation / real)
├── risk_engine.py      ← Risk scoring engine
├── alert_module.py     ← Alarm, WhatsApp, emergency mode
├── requirements.txt    ← Python dependencies
└── beep.wav            ← Alarm sound file
```

---

## Future Enhancements

- [ ] OBD-II / GPS integration for real vehicle speed
- [ ] Head-pose estimation for distraction detection
- [ ] Cloud dashboard (live fleet monitoring)
- [ ] Offline SMS fallback via local GSM module
