"""
voice_module.py
---------------
Detects driver voice aggression by analysing microphone amplitude.
- Real mode  : captures 1-second audio with sounddevice and computes RMS
- Simulation : returns a weighted-random tone for demo/testing
"""

import numpy as np

SAMPLE_RATE = 44100
DURATION = 1          # seconds – short enough to not block the UI loop
AGGRESSION_THRESHOLD = 45  # RMS threshold (tune to your microphone)


def detect_voice_tone() -> str:
    """
    Returns one of: "Calm" | "Normal" | "Aggressive"
    """
    try:
        import sounddevice as sd

        recording = sd.rec(
            int(DURATION * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
        )
        sd.wait()

        rms = float(np.sqrt(np.mean(recording ** 2)) * 1000)

        if rms > AGGRESSION_THRESHOLD:
            return "Aggressive"
        elif rms > AGGRESSION_THRESHOLD * 0.5:
            return "Normal"
        else:
            return "Calm"

    except Exception:
        # No microphone / sounddevice not installed → weighted simulation
        import random
        return random.choices(
            ["Calm", "Normal", "Aggressive"],
            weights=[50, 35, 15],
            k=1,
        )[0]
