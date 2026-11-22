import cv2
import time
import csv
import os

from datetime import datetime
from collections import deque

from src.gesture_recognition import GestureRecognizer
from src.gesture_stabilizer import GestureStabilizer
from src.command_manager import CommandManager
from src.voice_recognition import VoiceRecognition
from src.application_manager import ApplicationManager
from src.browser_controller import BrowserController
from src.mouse_controller import MouseController
from src.word_controller import WordController
from src.powerpoint_controller import PowerPointController
from src.email_controller import EmailController


# Conexões do esqueleto da mão (índices do modelo MediaPipe).
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]


def draw_text(frame, text, position, color=(255, 255, 255), scale=0.5):
    cv2.putText(
        frame, text, position, cv2.FONT_HERSHEY_SIMPLEX,
        scale, color, 1, cv2.LINE_AA
    )


def draw_hand_landmarks(frame, landmarks):
    if landmarks is None:
        return

    height, width = frame.shape[:2]
    points = [
        (int(point.x * width), int(point.y * height))
        for point in landmarks
    ]

    for start, end in HAND_CONNECTIONS:
        cv2.line(frame, points[start], points[end], (0, 200, 0), 2)

    for index, point in enumerate(points):
        radius = 6 if index == 8 else 3
        color = (0, 255, 255) if index == 8 else (255, 255, 255)
        cv2.circle(frame, point, radius, color, -1)


def draw_panel(
    frame, recognition, stable_result, fps, event_count,
    last_event, event_history, current_context, last_command,
    system_mode, active_application, mouse_active
):
    cv2.rectangle(frame, (10, 10), (365, 465), (30, 30, 30), -1)
    draw_text(frame, "GestuOS | MODELO GOOGLE", (25, 38), (0, 255, 0), 0.62)
    draw_text(frame, f"FPS: {fps:.1f}", (25, 72), (0, 255, 0), 0.6)

    detected = recognition["gesture"] if recognition else "UNKNOWN"
    google_name = recognition["google_gesture"] if recognition else "None"
    confidence = recognition["confidence"] if recognition else 0.0
    hand_detected = recognition["hand_detected"] if recognition else False

    hand_color = (0, 255, 0) if hand_detected else (0, 0, 255)
    draw_text(frame, f"MAO DETECTADA: {'SIM' if hand_detected else 'NAO'}", (25, 110), hand_color, 0.55)
    draw_text(frame, f"Google: {google_name}", (25, 145), (255, 255, 0), 0.52)
    draw_text(frame, f"Gesto GestuOS: {detected}", (25, 175), (255, 255, 0), 0.48)
    draw_text(frame, f"Confianca: {confidence:.2f}", (25, 205))
    draw_text(frame, f"Ponteiro: {'ATIVO' if mouse_active else 'INATIVO'}", (25, 235), (0, 255, 0) if mouse_active else (150, 150, 150))
    draw_text(frame, f"Candidato: {stable_result['candidate'] or 'Nenhum'}", (25, 275))
    draw_text(frame, f"Estabilizacao: {stable_result['count']}/5", (25, 305))
    draw_text(frame, f"GESTO ATIVO: {stable_result['active_gesture'] or 'Nenhum'}", (25, 340), (0, 255, 0), 0.48)
    draw_text(frame, f"Eventos: {event_count}", (390, 35), (255, 255, 255), 0.6)
    draw_text(frame, f"Ultimo: {last_event or 'Nenhum'}", (390, 65), (0, 255, 255))
    draw_text(frame, "HISTORICO DE EVENTOS", (390, 110), (255, 255, 0))

    for index, gesture in enumerate(event_history):
        draw_text(frame, f"{index + 1}. {gesture}", (390, 140 + index * 28))

    draw_text(frame, "GERENCIADOR DE COMANDOS", (390, 310), (255, 255, 0))
    draw_text(frame, f"Contexto: {current_context}", (390, 340), (0, 255, 255))
    command_name = (
        last_command["command"]
        if last_command and last_command.get("recognized")
        else "Sem comando mapeado"
    )
    draw_text(frame, f"Comando: {command_name}", (390, 370), (0, 255, 0))
    draw_text(frame, f"Aplicacao: {active_application or 'Nenhuma'}", (390, 405), (0, 255, 0))
    draw_text(frame, f"Modo: {system_mode}", (390, 430), (0, 255, 255), 0.45)
    draw_text(frame, "Indicador: mover | ESC: sair", (390, 455), (200, 200, 200), 0.38)


def create_metrics_file():
    folder = os.path.join("data", "resultados")
    os.makedirs(folder, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(folder, f"gestuos_metrics_{timestamp}.csv")
    file = open(filepath, mode="w", newline="", encoding="utf-8")
    writer = csv.writer(file)
    writer.writerow([
        "timestamp", "fps", "hand_detected", "google_gesture",
        "detected_gesture", "confidence", "candidate_gesture",
        "candidate_count", "active_gesture", "event", "context",
        "command", "command_recognized", "mouse_active"
    ])
    print(f"Arquivo de metricas: {filepath}")
    return file, writer


def main():
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        print("Erro: nao foi possivel acessar a webcam.")
        return

    recognizer = GestureRecognizer(score_threshold=0.35)
    stabilizer = GestureStabilizer(stable_frames=5, release_frames=5)
    command_manager = CommandManager(default_context="global")
    voice_recognition = VoiceRecognition(
        language="pt-BR", sample_rate=16000, recording_seconds=4
    )
    application_manager = ApplicationManager()
    browser_controller = BrowserController()
    mouse_controller = MouseController(smoothing=0.28, margin=0.08)
    word_controller = WordController()
    powerpoint_controller = PowerPointController()
    email_controller = EmailController()

    # O modelo Google é a única fonte de classificação dos gestos.
    current_context = command_manager.get_context()
    last_command = None
    system_mode = "NORMAL"
    awaiting_neutral_after_voice = False
    gesture_to_release = None
    neutral_frames = 0
    event_count = 0
    last_event = None
    event_history = deque(maxlen=5)
    previous_time = time.perf_counter()
    metrics_file, metrics_writer = create_metrics_file()

    print("\nGestuOS iniciado com reconhecimento exclusivo do modelo Google.")
    print("Mao fechada: trocar aplicacao por voz.")
    print("Indicador apontado: mover o ponteiro do mouse.")
    print("Navegador: V=clique esquerdo; joinha para baixo=clique direito;")
    print("mao aberta=avancar pagina; joinha para cima=informar pagina por voz.")
    print("Word: joinha para cima=ditar; joinha para baixo=comandos de voz;")
    print("mao aberta=salvar; V=novo paragrafo.")
    print("PowerPoint: mao aberta=proximo slide; V=slide anterior;")
    print("joinha para cima=iniciar apresentacao; joinha para baixo=comandos de voz.")
    print("PowerPoint por voz: sair da apresentacao, iniciar apresentacao,")
    print("proximo slide, slide anterior, pausar apresentacao, tela preta e tela branca.")
    print("Pressione ESC para encerrar o GestuOS.\n")

    try:
        while True:
            success, frame = camera.read()
            if not success:
                print("Erro na captura da imagem.")
                break

            frame = cv2.flip(frame, 1)
            recognition = recognizer.recognize(frame)
            landmarks = recognition["landmarks"]
            hand_detected = recognition["hand_detected"]
            google_gesture = recognition["google_gesture"]
            detected_gesture = recognition["gesture"]

            # O ponteiro acompanha a ponta do indicador somente enquanto
            # o modelo Google identifica Pointing_Up.
            mouse_active = (
                hand_detected
                and google_gesture == "Pointing_Up"
                and detected_gesture == "POINTING_UP"
            )
            if mouse_active:
                mouse_controller.move_from_landmarks(landmarks)
                stable_result = stabilizer.update("UNKNOWN")
            elif awaiting_neutral_after_voice:
                if detected_gesture != gesture_to_release:
                    neutral_frames += 1
                else:
                    neutral_frames = 0

                stable_result = stabilizer.update("UNKNOWN")
                if neutral_frames >= 5:
                    awaiting_neutral_after_voice = False
                    gesture_to_release = None
                    neutral_frames = 0
                    system_mode = "NORMAL"
                    print("Gestos liberados. Sistema em modo normal.")
            else:
                stable_result = stabilizer.update(
                    detected_gesture if hand_detected else "UNKNOWN"
                )

            if stable_result["event"] and not awaiting_neutral_after_voice:
                event_count += 1
                last_event = stable_result["event"]
                event_history.appendleft(last_event)
                print(f"Evento #{event_count}: {last_event}")

                if last_event == "CLOSED_FIST":
                    system_mode = "TROCA_APLICACAO"
                    awaiting_neutral_after_voice = True
                    gesture_to_release = "CLOSED_FIST"
                    neutral_frames = 0
                    stabilizer.reset()

                    spoken_command = voice_recognition.listen()
                    activation = application_manager.activate_from_voice(spoken_command)
                    if activation["success"]:
                        current_context = activation["context"]
                        command_manager.set_context(current_context)
                        print(activation["message"])
                        if current_context == "email":
                            launch_result = {"success": True, "message": "E-mail selecionado. Use o joinha para baixo para redigir e enviar."}
                        else:
                            launch_result = application_manager.launch_active_application()
                        print(launch_result["message"])
                        last_command = {
                            "command": "ACTIVATE_APPLICATION",
                            "recognized": launch_result["success"],
                            "command_context": "global"
                        }
                    else:
                        print(activation["message"])
                        last_command = {
                            "command": None,
                            "recognized": False,
                            "command_context": None
                        }

                elif last_event == "THUMBS_UP" and current_context == "browser":
                    system_mode = "OUVINDO_PAGINA"
                    stabilizer.reset()
                    spoken_destination = voice_recognition.listen(
                        prompt=(
                            "Diga o endereço do site ou o que deseja pesquisar. "
                            "Exemplo: youtube.com ou notícias de tecnologia."
                        ),
                        recording_seconds=6
                    )
                    navigation_result = browser_controller.open_page_from_voice(
                        spoken_destination
                    )
                    print(navigation_result["message"])
                    last_command = {
                        "command": "OPEN_PAGE_BY_VOICE",
                        "recognized": navigation_result["success"],
                        "command_context": "browser"
                    }
                    awaiting_neutral_after_voice = True
                    gesture_to_release = "THUMBS_UP"
                    neutral_frames = 0

                elif current_context == "browser" and last_event in ("THUMBS_DOWN", "VICTORY", "OPEN_HAND", "I_LOVE_YOU"):
                    browser_actions = {
                        "VICTORY": "LEFT_CLICK",
                        "THUMBS_DOWN": "RIGHT_CLICK",
                        "OPEN_HAND": "FORWARD",
                        "I_LOVE_YOU": "SCROLL_DOWN",
                    }
                    action = browser_actions[last_event]
                    action_result = browser_controller.execute(action)
                    print(action_result["message"])
                    last_command = {
                        "command": action,
                        "recognized": action_result["success"],
                        "command_context": "browser"
                    }

                elif current_context == "text_editor" and last_event == "THUMBS_UP":
                    system_mode = "DITANDO_NO_WORD"
                    stabilizer.reset()
                    spoken_text = voice_recognition.listen(
                        prompt=(
                            "Dite o texto. Para pontuação, diga: vírgula, "
                            "ponto final, dois pontos, ponto e vírgula ou "
                            "novo parágrafo."
                        ),
                        until_silence=True
                    )
                    dictation_result = word_controller.insert_dictation(spoken_text)
                    print(dictation_result["message"])
                    last_command = {
                        "command": "DICTATE_TEXT",
                        "recognized": dictation_result["success"],
                        "command_context": "text_editor"
                    }
                    awaiting_neutral_after_voice = True
                    gesture_to_release = "THUMBS_UP"
                    neutral_frames = 0

                elif current_context == "text_editor" and last_event == "THUMBS_DOWN":
                    system_mode = "COMANDOS_DE_VOZ_WORD"
                    stabilizer.reset()
                    spoken_command = voice_recognition.listen(
                        prompt=(
                            "Diga um comando. Exemplos: salvar documento, fechar Word, "
                            "enter, novo paragrafo, nova linha, desfazer, refazer, copiar, "
                            "recortar, colar, selecionar tudo, imprimir, localizar, "
                            "negrito, italico ou sublinhado."
                        ),
                        until_silence=True
                    )
                    command_result = word_controller.execute_voice_command(spoken_command)
                    print(command_result["message"])
                    last_command = {
                        "command": "WORD_VOICE_SHORTCUT",
                        "recognized": command_result["success"],
                        "command_context": "text_editor"
                    }
                    awaiting_neutral_after_voice = True
                    gesture_to_release = "THUMBS_DOWN"
                    neutral_frames = 0

                elif current_context == "text_editor" and last_event == "OPEN_HAND":
                    save_result = word_controller.save_document()
                    print(save_result["message"])
                    last_command = {
                        "command": "SAVE_DOCUMENT",
                        "recognized": save_result["success"],
                        "command_context": "text_editor"
                    }

                elif current_context == "text_editor" and last_event == "VICTORY":
                    paragraph_result = word_controller.new_paragraph()
                    print(paragraph_result["message"])
                    last_command = {
                        "command": "NEW_PARAGRAPH",
                        "recognized": paragraph_result["success"],
                        "command_context": "text_editor"
                    }

                elif current_context == "email" and last_event == "THUMBS_DOWN":
                    system_mode = "REDACTANDO_EMAIL"
                    stabilizer.reset()

                    spoken_recipient = voice_recognition.listen(
                        prompt="Diga o endereço de e-mail do destinatário. Exemplo: nome arroba gmail ponto com.",
                        until_silence=True
                    )
                    print(f"Voz original do destinatário: {spoken_recipient!r}")
                    recipient = email_controller.normalize_recipient(spoken_recipient)
                    print(f"E-mail normalizado: {recipient!r}")

                    if not recipient:
                        print("Destinatário não reconhecido. Operação cancelada.")
                        compose_result = {"success": False, "message": "Destinatário não reconhecido."}
                    else:
                        spoken_subject = voice_recognition.listen(
                            prompt="Diga o assunto do e-mail.", until_silence=True
                        )
                        spoken_body = voice_recognition.listen(
                            prompt="Diga o conteúdo da mensagem.", until_silence=True
                        )

                        if not spoken_subject or not spoken_body:
                            compose_result = {"success": False, "message": "Assunto ou mensagem não reconhecidos. E-mail não enviado."}
                        else:
                            print("\nREVISÃO DO E-MAIL")
                            print(f"Para: {recipient}")
                            print(f"Assunto: {spoken_subject}")
                            print(f"Mensagem: {spoken_body}")
                            confirmation = voice_recognition.listen(
                                prompt="Para enviar, diga confirmar envio. Para cancelar, diga cancelar.",
                                until_silence=True
                            )
                            normalized_confirmation = (confirmation or "").lower().strip()
                            if any(term in normalized_confirmation for term in ("confirmar envio", "confirmo", "pode enviar", "enviar")) and not any(term in normalized_confirmation for term in ("não enviar", "nao enviar", "cancelar")):
                                compose_result = email_controller.send_email(
                                    recipient, spoken_subject, spoken_body
                                )
                            else:
                                compose_result = {"success": False, "message": "Envio cancelado pelo usuário."}

                    print(compose_result["message"])
                    last_command = {
                        "command": "SEND_EMAIL",
                        "recognized": compose_result["success"],
                        "command_context": "email"
                    }
                    awaiting_neutral_after_voice = True
                    gesture_to_release = "THUMBS_DOWN"
                    neutral_frames = 0

                elif current_context == "powerpoint" and last_event == "THUMBS_DOWN":
                    system_mode = "COMANDOS_DE_VOZ_POWERPOINT"
                    stabilizer.reset()
                    spoken_command = voice_recognition.listen(
                        prompt=(
                            "Diga um comando: sair da apresentação, iniciar apresentação, "
                            "próximo slide, slide anterior, pausar apresentação, "
                            "tela preta ou tela branca."
                        ),
                        until_silence=True
                    )
                    command_result = powerpoint_controller.execute_voice_command(
                        spoken_command
                    )
                    print(command_result["message"])
                    last_command = {
                        "command": "POWERPOINT_VOICE_COMMAND",
                        "recognized": command_result["success"],
                        "command_context": "powerpoint"
                    }
                    awaiting_neutral_after_voice = True
                    gesture_to_release = "THUMBS_DOWN"
                    neutral_frames = 0

                elif current_context == "powerpoint" and last_event in (
                    "OPEN_HAND", "VICTORY", "THUMBS_UP"
                ):
                    powerpoint_gestures = {
                        "OPEN_HAND": "NEXT_SLIDE",
                        "VICTORY": "PREVIOUS_SLIDE",
                        "THUMBS_UP": "START_SLIDESHOW",
                    }
                    action = powerpoint_gestures[last_event]
                    action_result = powerpoint_controller.execute(action)
                    print(action_result["message"])
                    last_command = {
                        "command": action,
                        "recognized": action_result["success"],
                        "command_context": "powerpoint"
                    }

                else:
                    last_command = {
                        "command": None,
                        "recognized": False,
                        "command_context": current_context
                    }
                    print(f"Gesto {last_event} reconhecido, sem acao neste contexto.")

            current_time = time.perf_counter()
            elapsed = current_time - previous_time
            fps = 1 / elapsed if elapsed > 0 else 0
            previous_time = current_time

            metrics_writer.writerow([
                datetime.now().isoformat(timespec="milliseconds"),
                round(fps, 2),
                hand_detected,
                google_gesture,
                detected_gesture,
                round(recognition["confidence"], 3),
                stable_result["candidate"],
                stable_result["count"],
                stable_result["active_gesture"],
                stable_result["event"],
                current_context,
                last_command["command"] if last_command else "",
                last_command["recognized"] if last_command else False,
                mouse_active
            ])

            draw_hand_landmarks(frame, landmarks)
            draw_panel(
                frame, recognition, stable_result, fps, event_count,
                last_event, event_history, current_context, last_command,
                system_mode, application_manager.get_active_application(),
                mouse_active
            )
            cv2.imshow("GestuOS - Monitoramento", frame)

            if cv2.waitKey(1) & 0xFF == 27:
                break

    finally:
        camera.release()
        recognizer.close()
        metrics_file.close()
        cv2.destroyAllWindows()
        print("\nGestuOS finalizado.")
        print(f"Total de eventos: {event_count}")
        print("Metricas salvas em CSV.")


if __name__ == "__main__":
    main()
