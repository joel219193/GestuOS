import cv2
import time
import sys

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR))

from src.hand_tracking import HandTracker
from src.gesture_recognition import GestureRecognizer


# Configurações da câmera
LARGURA = 640
ALTURA = 480

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA)

if not camera.isOpened():

    print("Erro ao abrir a webcam.")
    exit()


# Inicialização dos módulos
tracker = HandTracker(
    max_hands=1,
    detection_confidence=0.7,
    tracking_confidence=0.7
)

recognizer = GestureRecognizer(
    pinch_threshold=0.35
)


# Variáveis de desempenho
contador_frames = 0
fps = 0

tempo_inicio = time.perf_counter()

gesto_atual = "NONE"


print("GestuOS - Gesture Recognition iniciado.")
print("Pressione ESC para encerrar.")


try:

    while True:

        sucesso, frame = camera.read()

        if not sucesso:
            break

        frame = cv2.flip(frame, 1)

        frame, results, inference_ms, processing_ms = (
            tracker.process_frame(frame)
        )

        quantidade_maos = 0
        gesto_atual = "NONE"

        if results.multi_hand_landmarks:

            quantidade_maos = len(
                results.multi_hand_landmarks
            )

            # Utiliza a primeira mão detectada
            hand_landmarks = results.multi_hand_landmarks[0]

            # Reconhecimento do gesto
            resultado = recognizer.recognize(
                hand_landmarks,
                frame.shape
            )

            gesto_atual = resultado["gesture"]

        # Cálculo do FPS
        contador_frames += 1

        tempo_atual = time.perf_counter()

        intervalo = tempo_atual - tempo_inicio

        if intervalo >= 1:

            fps = contador_frames / intervalo

            contador_frames = 0

            tempo_inicio = tempo_atual

        # Exibição das informações
        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Maos: {quantidade_maos}",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Gesto: {gesto_atual}",
            (10, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Inferencia: {inference_ms:.2f} ms",
            (10, 130),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Processamento: {processing_ms:.2f} ms",
            (10, 160),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        cv2.imshow(
            "GestuOS - Gesture Recognition",
            frame
        )

        if cv2.waitKey(1) & 0xFF == 27:
            break


finally:

    camera.release()

    tracker.close()

    cv2.destroyAllWindows()

    print("GestuOS finalizado.")