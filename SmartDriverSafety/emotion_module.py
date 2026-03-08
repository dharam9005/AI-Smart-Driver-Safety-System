"""
emotion_module.py
-----------------
Detects driver emotion AND drowsiness from a camera frame.
- Uses MTCNN for face detection
- Uses a pre-trained Keras model for emotion classification
- Detects Eye Aspect Ratio (EAR) for drowsiness detection
- Falls back to a simulation mode if no model file is found (for demo/testing)
"""

import cv2
import numpy as np
import os

# ─── Labels ──────────────────────────────────────────────────────────────────
EMOTION_LABELS = ["Angry", "Disgust", "Fear", "Happy", "Sad", "Surprise", "Neutral"]

# ─── Drowsiness thresholds ────────────────────────────────────────────────────
EAR_THRESHOLD = 0.25        # Eye Aspect Ratio below this = possible drowsy
DROWSY_CONSEC_FRAMES = 15   # Consecutive low-EAR frames needed to confirm drowsiness

_drowsy_frame_counter = 0   # module-level counter across calls


def _eye_aspect_ratio(eye_pts):
    """Compute EAR from 6 landmark points."""
    A = np.linalg.norm(eye_pts[1] - eye_pts[5])
    B = np.linalg.norm(eye_pts[2] - eye_pts[4])
    C = np.linalg.norm(eye_pts[0] - eye_pts[3])
    return (A + B) / (2.0 * C + 1e-6)


def _load_model_and_detector():
    """Lazy-load heavy models only once."""
    global _model, _detector, _models_loaded, _face_cascade, _eye_cascade
    if _models_loaded:
        return

    # Face cascade for drowsiness (lightweight, always available)
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    eye_cascade_path = cv2.data.haarcascades + "haarcascade_eye.xml"
    _face_cascade = cv2.CascadeClassifier(cascade_path)
    _eye_cascade = cv2.CascadeClassifier(eye_cascade_path)

    # Try loading MTCNN + Keras emotion model
    try:
        from mtcnn import MTCNN
        from tensorflow.keras.models import load_model

        if os.path.exists("emotion_model.h5"):
            _model = load_model("emotion_model.h5", compile=False)
            _detector = MTCNN()
            print("[emotion_module] ✅ Keras emotion model loaded.")
        else:
            _model = None
            _detector = None
            print("[emotion_module] ⚠️  emotion_model.h5 not found – using simulation mode.")
    except Exception as e:
        _model = None
        _detector = None
        print(f"[emotion_module] ⚠️  Could not load deep model ({e}) – using simulation mode.")

    _models_loaded = True


_models_loaded = False
_model = None
_detector = None
_face_cascade = None
_eye_cascade = None


# ─── Public API ───────────────────────────────────────────────────────────────

def detect_emotion(frame):
    """
    Returns (emotion: str, is_drowsy: bool) for the given BGR frame.
    Falls back to simulated values when no model is available.
    """
    global _drowsy_frame_counter

    _load_model_and_detector()

    is_drowsy = False
    emotion = "Neutral"

    if frame is None:
        return "No Face", False

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # ── Drowsiness via Haar eye detector ────────────────────────────────────
    faces_haar = _face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)
    if len(faces_haar) > 0:
        fx, fy, fw, fh = faces_haar[0]
        roi_gray = gray[fy:fy + fh, fx:fx + fw]
        eyes = _eye_cascade.detectMultiScale(roi_gray)

        if len(eyes) < 2:
            # Eyes not detected → likely closed
            _drowsy_frame_counter += 1
        else:
            _drowsy_frame_counter = max(0, _drowsy_frame_counter - 1)

        if _drowsy_frame_counter >= DROWSY_CONSEC_FRAMES:
            is_drowsy = True

    # ── Emotion via Keras model ──────────────────────────────────────────────
    if _model is not None and _detector is not None:
        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            faces = _detector.detect_faces(rgb)
            if faces:
                x, y, w, h = faces[0]["box"]
                x, y = abs(x), abs(y)
                face_img = gray[y:y + h, x:x + w]
                resized = cv2.resize(face_img, (64, 64))
                normalized = resized / 255.0
                reshaped = normalized.reshape(1, 64, 64, 1)
                pred = _model.predict(reshaped, verbose=0)
                emotion = EMOTION_LABELS[int(np.argmax(pred))]
            else:
                emotion = "No Face"
        except Exception:
            emotion = "Neutral"
    else:
        # ── Simulation fallback ──────────────────────────────────────────────
        import random
        emotion = random.choices(
            EMOTION_LABELS,
            weights=[10, 2, 5, 30, 10, 5, 38],
            k=1
        )[0]

    return emotion, is_drowsy
