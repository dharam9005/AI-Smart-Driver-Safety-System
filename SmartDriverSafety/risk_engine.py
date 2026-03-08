"""
risk_engine.py
--------------
Calculates a 0-100 risk score from four input signals:
  - emotion   : str  (e.g. "Angry", "Neutral", "Happy" …)
  - speed     : int  km/h
  - voice_tone: str  ("Calm" | "Normal" | "Aggressive")
  - is_drowsy : bool

Risk levels:
  0  – 39  → SAFE
  40 – 69  → MEDIUM RISK  (warning issued)
  70 – 100 → HIGH RISK    (alarm + emergency mode)
"""

from dataclasses import dataclass

SPEED_LIMIT = 80  # km/h


@dataclass
class RiskResult:
    score: int
    level: str          # "SAFE" | "MEDIUM" | "HIGH"
    triggers: list      # list of strings explaining what caused the risk


def calculate_risk(
    emotion: str,
    speed: int,
    voice_tone: str,
    is_drowsy: bool = False,
) -> RiskResult:
    score = 0
    triggers = []

    # ── Emotion weight ──────────────────────────────────────────────────────
    emotion_weights = {
        "Angry":    40,
        "Fear":     25,
        "Disgust":  15,
        "Sad":      10,
        "Surprise":  5,
        "Neutral":   0,
        "Happy":     0,
        "No Face":   5,
    }
    emotion_score = emotion_weights.get(emotion, 0)
    if emotion_score > 0:
        score += emotion_score
        triggers.append(f"Emotion: {emotion} (+{emotion_score})")

    # ── Speed weight ────────────────────────────────────────────────────────
    if speed >= 120:
        score += 40
        triggers.append(f"Critical overspeed {speed} km/h (+40)")
    elif speed >= 100:
        score += 30
        triggers.append(f"Overspeed {speed} km/h (+30)")
    elif speed >= SPEED_LIMIT:
        score += 15
        triggers.append(f"Above limit {speed} km/h (+15)")

    # ── Voice aggression weight ─────────────────────────────────────────────
    voice_weights = {"Aggressive": 25, "Normal": 5, "Calm": 0}
    voice_score = voice_weights.get(voice_tone, 0)
    if voice_score > 0:
        score += voice_score
        triggers.append(f"Voice: {voice_tone} (+{voice_score})")

    # ── Drowsiness weight ───────────────────────────────────────────────────
    if is_drowsy:
        score += 35
        triggers.append("Drowsiness detected (+35)")

    # Clamp to [0, 100]
    score = min(score, 100)

    # ── Level ───────────────────────────────────────────────────────────────
    if score >= 70:
        level = "HIGH"
    elif score >= 40:
        level = "MEDIUM"
    else:
        level = "SAFE"

    return RiskResult(score=score, level=level, triggers=triggers)
