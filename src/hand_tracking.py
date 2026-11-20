import cv2
import mediapipe as mp
import time


class HandTracker:

    def __init__(
        self,
        max_hands=1,
        detection_confidence=0.7,
        tracking_confidence=0.7
    ):

        # Inicialização do MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence
        )

        print("HandTracker inicializado.")

    def process_frame(self, frame):

        inicio_total = time.perf_counter()

        # Conversão de BGR para RGB
        image_rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # Processamento da imagem pelo MediaPipe
        inicio_inferencia = time.perf_counter()

        results = self.hands.process(image_rgb)

        fim_inferencia = time.perf_counter()

        # Tempo gasto somente na inferência
        inference_ms = (
            fim_inferencia - inicio_inferencia
        ) * 1000

        # Desenho dos landmarks
        if results.multi_hand_landmarks:

            for hand_landmarks in results.multi_hand_landmarks:

                self.mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS
                )

        fim_total = time.perf_counter()

        # Tempo total do processamento
        processing_ms = (
            fim_total - inicio_total
        ) * 1000

        return frame, results, inference_ms, processing_ms

    def close(self):

        self.hands.close()

        print("HandTracker finalizado.")