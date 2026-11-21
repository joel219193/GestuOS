import time
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp


class GestureRecognizer:
    """Reconhecimento exclusivo pelo modelo oficial MediaPipe Gesture Recognizer."""

    MODEL_URL = (
        "https://storage.googleapis.com/mediapipe-models/"
        "gesture_recognizer/gesture_recognizer/float16/1/"
        "gesture_recognizer.task"
    )

    GOOGLE_TO_GESTUOS = {
        "Open_Palm": "OPEN_HAND",
        "Closed_Fist": "CLOSED_FIST",
        "Thumb_Up": "THUMBS_UP",
        "Thumb_Down": "THUMBS_DOWN",
        "Pointing_Up": "POINTING_UP",
        "Victory": "VICTORY",
        "ILoveYou": "I_LOVE_YOU",
    }

    def __init__(self, score_threshold=0.35):
        self.score_threshold = score_threshold
        self._last_timestamp_ms = 0
        self.model_path = (
            Path(__file__).resolve().parent.parent
            / "models"
            / "gesture_recognizer.task"
        )
        self._ensure_model()
        self._initialize_google_recognizer()
        print("GestureRecognizer inicializado: somente modelo Google.")

    def _ensure_model(self):
        if self.model_path.exists() and self.model_path.stat().st_size > 1_000_000:
            return

        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.model_path.with_suffix(".download")
        print("Baixando modelo oficial de reconhecimento de gestos do MediaPipe...")

        try:
            request = urllib.request.Request(
                self.MODEL_URL,
                headers={"User-Agent": "GestuOS/1.0"}
            )
            with urllib.request.urlopen(request, timeout=90) as response:
                data = response.read()

            if len(data) < 1_000_000:
                raise RuntimeError("O arquivo do modelo recebido parece incompleto.")

            temporary_path.write_bytes(data)
            temporary_path.replace(self.model_path)
            print(f"Modelo salvo em: {self.model_path}")
        except Exception as error:
            if temporary_path.exists():
                temporary_path.unlink()
            raise RuntimeError(
                "Não foi possível baixar o modelo do MediaPipe. "
                "Verifique a conexão com a internet. "
                f"Detalhe: {error}"
            ) from error

    def _initialize_google_recognizer(self):
        # O buffer evita o problema de interpretação de caminhos absolutos no Windows.
        model_buffer = self.model_path.read_bytes()
        base_options = mp.tasks.BaseOptions(model_asset_buffer=model_buffer)
        options = mp.tasks.vision.GestureRecognizerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.google_recognizer = (
            mp.tasks.vision.GestureRecognizer.create_from_options(options)
        )

    def recognize(self, frame):
        """Retorna gesto, confiança e landmarks produzidos pelo próprio modelo."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        timestamp_ms = int(time.monotonic() * 1000)
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        result = self.google_recognizer.recognize_for_video(
            mp_image,
            timestamp_ms
        )

        landmarks = result.hand_landmarks[0] if result.hand_landmarks else None
        raw_gesture = "None"
        confidence = 0.0

        if result.gestures and result.gestures[0]:
            category = result.gestures[0][0]
            raw_gesture = category.category_name or "None"
            confidence = float(category.score)

        gesture = "UNKNOWN"
        if confidence >= self.score_threshold:
            gesture = self.GOOGLE_TO_GESTUOS.get(raw_gesture, "UNKNOWN")

        return {
            "gesture": gesture,
            "google_gesture": raw_gesture,
            "confidence": confidence,
            "landmarks": landmarks,
            "hand_detected": landmarks is not None,
        }

    def close(self):
        recognizer = getattr(self, "google_recognizer", None)
        if recognizer is not None:
            recognizer.close()
            self.google_recognizer = None
