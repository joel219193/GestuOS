import cv2
import time
import csv
import os

from datetime import datetime
from collections import deque

from src.hand_tracking import HandTracker
from src.gesture_recognition import GestureRecognizer
from src.gesture_stabilizer import GestureStabilizer


def draw_text(frame, text, position, color=(255, 255, 255), scale=0.5):

    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        1,
        cv2.LINE_AA
    )


def draw_panel(
    frame,
    recognition,
    stable_result,
    hand_detected,
    inference_ms,
    processing_ms,
    fps,
    event_count,
    last_event,
    event_history
):

    # Painel lateral
    cv2.rectangle(
        frame,
        (10, 10),
        (365, 465),
        (30, 30, 30),
        -1
    )

    # Título e desempenho
    draw_text(frame, "GestuOS | MONITORAMENTO", (25, 38), (0, 255, 0), 0.65)

    draw_text(
        frame,
        f"FPS: {fps:.1f}",
        (25, 72),
        (0, 255, 0),
        0.6
    )

    draw_text(
        frame,
        f"Inferencia: {inference_ms:.2f} ms",
        (25, 100)
    )

    draw_text(
        frame,
        f"Processamento: {processing_ms:.2f} ms",
        (25, 125)
    )

    # Detecção da mão
    hand_color = (0, 255, 0) if hand_detected else (0, 0, 255)

    draw_text(
        frame,
        f"MAO DETECTADA: {'SIM' if hand_detected else 'NAO'}",
        (25, 160),
        hand_color,
        0.6
    )

    # Indicadores dos dedos
    draw_text(
        frame,
        "ESTADO DOS DEDOS",
        (25, 195),
        (255, 255, 0)
    )

    if recognition:

        fingers = recognition["fingers"]

        finger_names = [
            ("Polegar", "thumb"),
            ("Indicador", "index"),
            ("Medio", "middle"),
            ("Anelar", "ring"),
            ("Mindinho", "pinky")
        ]

        positions = [
            (25, 225),
            (185, 225),
            (25, 250),
            (185, 250),
            (25, 275)
        ]

        for (label, key), position in zip(finger_names, positions):

            extended = fingers[key]

            color = (0, 255, 0) if extended else (150, 150, 150)

            status = "ABERTO" if extended else "FECHADO"

            draw_text(
                frame,
                f"{label}: {status}",
                position,
                color
            )

    else:

        draw_text(
            frame,
            "Aguardando mao...",
            (25, 225),
            (150, 150, 150)
        )

    # Reconhecimento
    detected = recognition["gesture"] if recognition else "UNKNOWN"

    draw_text(
        frame,
        f"Detectado: {detected}",
        (25, 315),
        (255, 255, 0),
        0.55
    )

    # Estabilização
    candidate = stable_result["candidate"]
    count = stable_result["count"]

    draw_text(
        frame,
        f"Candidato: {candidate or 'Nenhum'}",
        (25, 345)
    )

    draw_text(
        frame,
        f"Estabilizacao: {count}/5",
        (25, 370)
    )

    # Barra de progresso
    bar_x = 25
    bar_y = 380
    bar_width = 300
    bar_height = 12

    cv2.rectangle(
        frame,
        (bar_x, bar_y),
        (bar_x + bar_width, bar_y + bar_height),
        (100, 100, 100),
        1
    )

    progress = min(count / 5, 1.0)

    cv2.rectangle(
        frame,
        (bar_x, bar_y),
        (bar_x + int(bar_width * progress), bar_y + bar_height),
        (0, 255, 0),
        -1
    )

    # Eventos
    active = stable_result["active_gesture"] or "Nenhum"

    draw_text(
        frame,
        f"GESTO ATIVO: {active}",
        (25, 420),
        (0, 255, 0),
        0.55
    )

    draw_text(
        frame,
        f"Eventos: {event_count}",
        (390, 35),
        (255, 255, 255),
        0.6
    )

    draw_text(
        frame,
        f"Ultimo: {last_event or 'Nenhum'}",
        (390, 65),
        (0, 255, 255)
    )

    draw_text(
        frame,
        "HISTORICO DE EVENTOS",
        (390, 110),
        (255, 255, 0)
    )

    for index, gesture in enumerate(event_history):

        draw_text(
            frame,
            f"{index + 1}. {gesture}",
            (390, 140 + index * 28),
            (255, 255, 255)
        )

    draw_text(
        frame,
        "ESC: Encerrar",
        (390, 450),
        (200, 200, 200)
    )


def create_metrics_file():

    folder = os.path.join(
        "data",
        "resultados"
    )

    os.makedirs(folder, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename = f"gestuos_metrics_{timestamp}.csv"

    filepath = os.path.join(folder, filename)

    file = open(
        filepath,
        mode="w",
        newline="",
        encoding="utf-8"
    )

    writer = csv.writer(file)

    writer.writerow([
        "timestamp",
        "fps",
        "inference_ms",
        "processing_ms",
        "hand_detected",
        "detected_gesture",
        "candidate_gesture",
        "candidate_count",
        "active_gesture",
        "event"
    ])

    print(f"Arquivo de metricas: {filepath}")

    return file, writer


def main():

    camera = cv2.VideoCapture(0)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():

        print("Erro: nao foi possivel acessar a webcam.")
        return

    tracker = HandTracker()
    recognizer = GestureRecognizer()

    stabilizer = GestureStabilizer(
        stable_frames=5,
        release_frames=5
    )

    event_count = 0
    last_event = None

    event_history = deque(maxlen=5)

    previous_time = time.perf_counter()

    metrics_file, metrics_writer = create_metrics_file()

    print("\nGestuOS iniciado.")
    print("Pressione ESC para encerrar.\n")

    try:

        while True:

            success, frame = camera.read()

            if not success:

                print("Erro na captura da imagem.")
                break

            frame = cv2.flip(frame, 1)

            frame, results, inference_ms, processing_ms = (
                tracker.process_frame(frame)
            )

            recognition = None
            detected_gesture = "UNKNOWN"

            hand_detected = bool(results.multi_hand_landmarks)

            if hand_detected:

                hand_landmarks = results.multi_hand_landmarks[0]

                recognition = recognizer.recognize(
                    hand_landmarks,
                    frame.shape
                )

                detected_gesture = recognition["gesture"]

            stable_result = stabilizer.update(
                detected_gesture
            )

            # Registro dos eventos
            if stable_result["event"]:

                event_count += 1

                last_event = stable_result["event"]

                event_history.appendleft(last_event)

                print(
                    f"Evento #{event_count}: {last_event}"
                )

            # Cálculo do FPS
            current_time = time.perf_counter()

            elapsed = current_time - previous_time

            fps = 1 / elapsed if elapsed > 0 else 0

            previous_time = current_time

            # Registro das métricas por quadro
            metrics_writer.writerow([
                datetime.now().isoformat(timespec="milliseconds"),
                round(fps, 2),
                round(inference_ms, 2),
                round(processing_ms, 2),
                hand_detected,
                detected_gesture,
                stable_result["candidate"],
                stable_result["count"],
                stable_result["active_gesture"],
                stable_result["event"]
            ])

            # Atualização do painel
            draw_panel(
                frame,
                recognition,
                stable_result,
                hand_detected,
                inference_ms,
                processing_ms,
                fps,
                event_count,
                last_event,
                event_history
            )

            cv2.imshow(
                "GestuOS - Monitoramento",
                frame
            )

            if cv2.waitKey(1) & 0xFF == 27:

                break

    finally:

        camera.release()
        tracker.close()

        metrics_file.close()

        cv2.destroyAllWindows()

        print("\nGestuOS finalizado.")
        print(f"Total de eventos: {event_count}")
        print("Metricas salvas em CSV.")


if __name__ == "__main__":

    main()