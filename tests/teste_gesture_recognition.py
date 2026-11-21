import cv2
import time
import sys

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.hand_tracking import HandTracker
from src.gesture_recognition import GestureRecognizer


# Configurações da câmera.
LARGURA = 640
ALTURA = 480

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA)

if not camera.isOpened():
    print("Erro ao abrir a webcam.")
    raise SystemExit(1)


tracker = HandTracker(
    max_hands=1,
    detection_confidence=0.7,
    tracking_confidence=0.7
)

recognizer = GestureRecognizer(
    pinch_threshold=0.35
)


contador_frames = 0
fps = 0
tempo_inicio = time.perf_counter()

gesto_atual = "NONE"
dedos_atual = {}
distancias_atual = {}


print("GestuOS - Teste dos sete gestos")
print("Pressione ESC para encerrar.")
print("Gestos: OPEN_HAND, CLOSED_FIST, NUMBER_1 e quatro PINCH.")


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
        dedos_atual = {}
        distancias_atual = {}

        if results.multi_hand_landmarks:
            quantidade_maos = len(results.multi_hand_landmarks)

            resultado = recognizer.recognize(
                results.multi_hand_landmarks[0],
                frame.shape
            )

            gesto_atual = resultado["gesture"]
            dedos_atual = resultado["fingers"]
            distancias_atual = resultado["distances"]

        contador_frames += 1
        tempo_atual = time.perf_counter()
        intervalo = tempo_atual - tempo_inicio

        if intervalo >= 1:
            fps = contador_frames / intervalo
            contador_frames = 0
            tempo_inicio = tempo_atual

        cv2.putText(
            frame, f"FPS: {fps:.1f}", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2
        )
        cv2.putText(
            frame, f"Maos: {quantidade_maos}", (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2
        )
        cv2.putText(
            frame, f"Gesto: {gesto_atual}", (10, 100),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2
        )
        cv2.putText(
            frame, f"Inferencia: {inference_ms:.2f} ms", (10, 130),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2
        )
        cv2.putText(
            frame, f"Processamento: {processing_ms:.2f} ms", (10, 160),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2
        )

        if dedos_atual:
            dedos_texto = " ".join(
                f"{nome[:1].upper()}:{'1' if estado else '0'}"
                for nome, estado in dedos_atual.items()
            )
            cv2.putText(
                frame, dedos_texto, (10, 200),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 255, 200), 2
            )

        if distancias_atual:
            distancias_texto = (
                f"I:{distancias_atual['pinch_index']:.2f} "
                f"M:{distancias_atual['pinch_middle']:.2f} "
                f"A:{distancias_atual['pinch_ring']:.2f} "
                f"Mi:{distancias_atual['pinch_pinky']:.2f}"
            )
            cv2.putText(
                frame, distancias_texto, (10, 230),
                cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 200, 255), 2
            )

        cv2.imshow("GestuOS - Gesture Recognition", frame)

        if cv2.waitKey(1) & 0xFF == 27:
            break

finally:
    camera.release()
    tracker.close()
    cv2.destroyAllWindows()
    print("GestuOS finalizado.")
