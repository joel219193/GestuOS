import cv2
import time
import sys

from pathlib import Path

# Adiciona a raiz do projeto ao caminho de importação
ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR))

from src.hand_tracking import HandTracker


# Configurações da câmera
LARGURA = 640
ALTURA = 480

# Inicialização da webcam
camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA)

if not camera.isOpened():

    print("Erro ao abrir a webcam.")
    exit()


# Inicialização do rastreador
tracker = HandTracker(
    max_hands=1,
    detection_confidence=0.7,
    tracking_confidence=0.7
)


# Variáveis de desempenho
contador_frames = 0
fps = 0

tempo_inicio = time.perf_counter()

inference_ms = 0
processing_ms = 0

print("GestuOS - Hand Tracking iniciado.")
print("Pressione ESC para encerrar.")


try:

    while True:

        # Captura da imagem
        sucesso, frame = camera.read()

        if not sucesso:

            print("Falha na captura da câmera.")
            break

        # Espelhamento horizontal
        frame = cv2.flip(frame, 1)

        # Processamento da mão
        frame, results, inference_ms, processing_ms = (
            tracker.process_frame(frame)
        )

        # Quantidade de mãos identificadas
        quantidade_maos = 0

        if results.multi_hand_landmarks:

            quantidade_maos = len(
                results.multi_hand_landmarks
            )

        # Cálculo do FPS
        contador_frames += 1

        tempo_atual = time.perf_counter()

        intervalo = tempo_atual - tempo_inicio

        if intervalo >= 1:

            fps = contador_frames / intervalo

            contador_frames = 0

            tempo_inicio = tempo_atual

        # Informações na tela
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
            f"Maos detectadas: {quantidade_maos}",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Inferencia: {inference_ms:.2f} ms",
            (10, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Processamento: {processing_ms:.2f} ms",
            (10, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )

        # Exibição da imagem
        cv2.imshow(
            "GestuOS - Hand Tracking",
            frame
        )

        # Encerramento com ESC
        if cv2.waitKey(1) & 0xFF == 27:

            break


finally:

    # Liberação dos recursos
    camera.release()

    tracker.close()

    cv2.destroyAllWindows()

    print("Teste encerrado.")