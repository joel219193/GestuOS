import cv2
import time
import csv
import os
import unicodedata
import ctypes
import sys
from ctypes import wintypes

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
from src.presentation_manager import PresentationManager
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


def get_palm_center_y(landmarks):
    """Retorna a posição vertical média da palma usando landmarks estáveis."""
    if landmarks is None or len(landmarks) <= 17:
        return None

    palm_indices = (0, 5, 9, 13, 17)
    try:
        return sum(float(landmarks[index].y) for index in palm_indices) / len(palm_indices)
    except (AttributeError, TypeError, ValueError):
        return None


def draw_panel(
    frame, recognition, stable_result, fps, event_count,
    last_event, event_history, current_context, last_command,
    system_mode, active_application, mouse_active
):
    cv2.rectangle(frame, (10, 10), (365, 465), (30, 30, 30), -1)
    draw_text(frame, "GestuOS | MODELO GOOGLE", (25, 38), (0, 255, 0), 0.62)
    draw_text(frame, f"FPS visao: {fps:.1f}", (25, 72), (0, 255, 0), 0.6)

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
    draw_text(frame, f"Estabilizacao: {stable_result['count']}/10", (25, 305))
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
        "timestamp", "fps", "loop_fps", "vision_ms", "frame_read_ms",
        "recognition_ms", "event_handling_ms", "hand_detected", "google_gesture",
        "detected_gesture", "confidence", "candidate_gesture",
        "candidate_count", "active_gesture", "event", "event_context", "context",
        "command", "command_recognized", "command_context", "mouse_active"
    ])
    print(f"Arquivo de metricas: {filepath}")
    return file, writer


def normalize_voice_confirmation(text):
    """Normaliza respostas curtas de confirmação, ignorando acentos e caixa."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFD", text.lower().strip())
    normalized = "".join(
        character for character in normalized
        if unicodedata.category(character) != "Mn"
    )
    return " ".join(normalized.strip(" .,!?").split())


def capture_confirmed_email_field(
    voice_recognition, field_label, prompt, normalizer=None, validator=None
):
    """Captura um campo e só avança após confirmação explícita do usuário.

    Retorna (valor, True) quando confirmado ou (None, False) quando cancelado.
    Dizer "corrigir" permite gravar novamente somente o campo atual.
    """
    while True:
        raw_value = voice_recognition.listen(
            prompt=prompt,
            until_silence=True
        )
        value = normalizer(raw_value) if normalizer else (raw_value or "").strip()

        if not value:
            print(f"{field_label} não reconhecido. Vamos tentar novamente.")
            continue

        if validator and not validator(value):
            print(f"{field_label} inválido: {value}")
            print("Diga novamente esse campo.")
            continue

        print(f"\n{field_label} reconhecido:")
        print(value)

        while True:
            response = voice_recognition.listen(
                prompt=(
                    "Confira o texto exibido. Diga 'confirmar' para aceitar, "
                    "'corrigir' para gravar este campo novamente ou "
                    "'cancelar' para interromper a composição do e-mail."
                ),
                until_silence=True
            )
            command = normalize_voice_confirmation(response)

            if command in ("confirmar", "confirmo", "sim", "correto", "esta correto"):
                print(f"{field_label} confirmado.")
                return value, True

            if command in ("corrigir", "repetir", "gravar novamente", "refazer"):
                print(f"Vamos corrigir {field_label.lower()}.")
                break

            if command in ("cancelar", "cancela", "desistir"):
                print("Composição do e-mail cancelada pelo usuário.")
                return None, False

            print(
                "Não entendi a confirmação. Diga confirmar, corrigir ou cancelar."
            )



def move_browser_to_secondary_monitor(timeout=10):
    """Move a janela ativa do navegador para o monitor secundário no Windows.

    Prioriza a janela que está em primeiro plano. Isso evita selecionar uma
    janela antiga do Chrome/Edge quando o navegador já estava aberto.
    """
    if sys.platform != "win32":
        return False

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    MONITORINFOF_PRIMARY = 1
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    SW_RESTORE = 9
    SW_MAXIMIZE = 3
    SWP_SHOWWINDOW = 0x0040

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", RECT),
            ("rcWork", RECT),
            ("dwFlags", wintypes.DWORD),
        ]

    # Identifica a área total do primeiro monitor que não seja o principal.
    secondary = {"rect": None}
    monitor_enum_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(RECT),
        wintypes.LPARAM,
    )

    def monitor_callback(hmonitor, _hdc, _rect_ptr, _data):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
            if not (info.dwFlags & MONITORINFOF_PRIMARY):
                secondary["rect"] = (
                    info.rcMonitor.left,
                    info.rcMonitor.top,
                    info.rcMonitor.right,
                    info.rcMonitor.bottom,
                )
                return False
        return True

    monitor_callback_ref = monitor_enum_type(monitor_callback)
    user32.EnumDisplayMonitors(None, None, monitor_callback_ref, 0)
    if secondary["rect"] is None:
        print("Monitor secundário não encontrado. O navegador ficará na tela atual.")
        return False

    browser_processes = {
        "chrome.exe", "msedge.exe", "firefox.exe",
        "brave.exe", "opera.exe", "vivaldi.exe",
    }

    def process_name_for_window(hwnd):
        process_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        if not process_id.value:
            return ""

        process_handle = kernel32.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION, False, process_id.value
        )
        if not process_handle:
            return ""

        try:
            buffer = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buffer))
            if kernel32.QueryFullProcessImageNameW(
                process_handle, 0, buffer, ctypes.byref(size)
            ):
                return os.path.basename(buffer.value).lower()
        finally:
            kernel32.CloseHandle(process_handle)
        return ""

    enum_windows_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
    )

    deadline = time.time() + timeout
    selected_hwnd = None

    while time.time() < deadline:
        windows = []

        def window_callback(hwnd, _data):
            if not user32.IsWindowVisible(hwnd):
                return True
            process_name = process_name_for_window(hwnd)
            if process_name not in browser_processes:
                return True

            rect = RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                width = max(0, rect.right - rect.left)
                height = max(0, rect.bottom - rect.top)
                area = width * height
                if area > 0:
                    windows.append((hwnd, area))
            return True

        window_callback_ref = enum_windows_type(window_callback)
        user32.EnumWindows(window_callback_ref, 0)

        if windows:
            foreground = user32.GetForegroundWindow()
            foreground_is_browser = any(hwnd == foreground for hwnd, _ in windows)
            if foreground_is_browser:
                selected_hwnd = foreground
            else:
                # Fallback: seleciona a maior janela visível do navegador.
                selected_hwnd = max(windows, key=lambda item: item[1])[0]
            break

        time.sleep(0.35)

    if not selected_hwnd:
        print("Não localizei uma janela visível do navegador para mover.")
        return False

    left, top, right, bottom = secondary["rect"]
    width = right - left
    height = bottom - top

    # Restaura, move para as coordenadas do monitor secundário e maximiza.
    user32.ShowWindow(selected_hwnd, SW_RESTORE)
    user32.SetWindowPos(
        selected_hwnd, None, left, top, width, height, SWP_SHOWWINDOW
    )
    user32.ShowWindow(selected_hwnd, SW_MAXIMIZE)
    user32.SetForegroundWindow(selected_hwnd)
    print("Navegador reposicionado e maximizado no monitor secundário.")
    return True



def move_powerpoint_to_secondary_monitor(
    timeout=18, stable_checks=4, minimum_watch_seconds=5.0
):
    """Move e mantém as janelas principais do PowerPoint no monitor secundário.

    O PowerPoint pode criar a janela inicial alguns segundos depois do processo
    (ou recriá-la após a tela de inicialização). Por isso, a rotina verifica a
    posição repetidamente, em vez de mover apenas a primeira janela encontrada.
    """
    if sys.platform != "win32":
        return False

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    # Preserva o tamanho correto dos identificadores de monitor em Windows 64 bits.
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HMONITOR

    MONITORINFOF_PRIMARY = 1
    MONITOR_DEFAULTTONEAREST = 2
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    SW_RESTORE = 9
    SW_MAXIMIZE = 3
    SWP_SHOWWINDOW = 0x0040

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", RECT),
            ("rcWork", RECT),
            ("dwFlags", wintypes.DWORD),
        ]

    # Guarda tanto o identificador quanto as coordenadas do monitor secundário.
    secondary = {"handle": None, "rect": None}
    monitor_enum_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(RECT),
        wintypes.LPARAM,
    )

    def monitor_callback(hmonitor, _hdc, _rect_ptr, _data):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
            if not (info.dwFlags & MONITORINFOF_PRIMARY):
                secondary["handle"] = hmonitor
                secondary["rect"] = (
                    info.rcMonitor.left,
                    info.rcMonitor.top,
                    info.rcMonitor.right,
                    info.rcMonitor.bottom,
                )
                return False
        return True

    monitor_callback_ref = monitor_enum_type(monitor_callback)
    user32.EnumDisplayMonitors(None, None, monitor_callback_ref, 0)
    if secondary["rect"] is None:
        print("Monitor secundário não encontrado para o PowerPoint.")
        return False

    def process_name_for_window(hwnd):
        process_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        if not process_id.value:
            return ""

        process_handle = kernel32.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION, False, process_id.value
        )
        if not process_handle:
            return ""

        try:
            buffer = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buffer))
            if kernel32.QueryFullProcessImageNameW(
                process_handle, 0, buffer, ctypes.byref(size)
            ):
                return os.path.basename(buffer.value).lower()
        finally:
            kernel32.CloseHandle(process_handle)
        return ""

    enum_windows_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
    )
    started_at = time.monotonic()
    deadline = started_at + timeout
    stable_count = 0
    moved_at_least_one = False
    last_seen_windows = []

    while time.monotonic() < deadline:
        powerpoint_windows = []

        def window_callback(hwnd, _data):
            if not user32.IsWindowVisible(hwnd):
                return True
            if process_name_for_window(hwnd) != "powerpnt.exe":
                return True

            # Ignora splash screens e janelas auxiliares muito pequenas.
            title_length = user32.GetWindowTextLengthW(hwnd)
            if title_length <= 0:
                return True

            rect = RECT()
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return True

            width = max(0, rect.right - rect.left)
            height = max(0, rect.bottom - rect.top)
            if width * height >= 50000:
                powerpoint_windows.append(hwnd)
            return True

        window_callback_ref = enum_windows_type(window_callback)
        user32.EnumWindows(window_callback_ref, 0)
        last_seen_windows = powerpoint_windows[:]

        if powerpoint_windows:
            foreground = user32.GetForegroundWindow()
            # Move primeiro a janela ativa; depois, as demais janelas principais
            # visíveis do PowerPoint, caso o Office tenha aberto mais de uma.
            ordered_windows = sorted(
                powerpoint_windows,
                key=lambda hwnd: 0 if hwnd == foreground else 1,
            )

            left, top, right, bottom = secondary["rect"]
            width = right - left
            height = bottom - top

            for hwnd in ordered_windows:
                current_monitor = user32.MonitorFromWindow(
                    hwnd, MONITOR_DEFAULTTONEAREST
                )
                if current_monitor != secondary["handle"]:
                    user32.ShowWindow(hwnd, SW_RESTORE)
                    user32.SetWindowPos(
                        hwnd, None, left, top, width, height, SWP_SHOWWINDOW
                    )
                    user32.ShowWindow(hwnd, SW_MAXIMIZE)
                    moved_at_least_one = True

            # Confirma a posição real da janela, não apenas o retorno de SetWindowPos.
            all_on_secondary = all(
                user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
                == secondary["handle"]
                for hwnd in powerpoint_windows
            )
            if all_on_secondary:
                stable_count += 1
                if (
                    stable_count >= stable_checks
                    and time.monotonic() - started_at >= minimum_watch_seconds
                ):
                    # Mantém o PowerPoint em primeiro plano sem trocar a janela
                    # escolhida durante a enumeração por uma janela antiga.
                    if foreground in powerpoint_windows:
                        user32.SetForegroundWindow(foreground)
                    else:
                        user32.SetForegroundWindow(ordered_windows[0])
                    print("PowerPoint confirmado no monitor secundário.")
                    return True
            else:
                stable_count = 0
        else:
            stable_count = 0

        time.sleep(0.4)

    # Última confirmação após o tempo de espera.
    if last_seen_windows:
        all_on_secondary = all(
            user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
            == secondary["handle"]
            for hwnd in last_seen_windows
            if user32.IsWindow(hwnd)
        )
        if all_on_secondary and moved_at_least_one:
            print("PowerPoint reposicionado no monitor secundário.")
            return True

    print("Não foi possível confirmar o PowerPoint no monitor secundário.")
    return False


def main(frame_callback=None, stop_event=None):
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        print("Erro: nao foi possivel acessar a webcam.")
        return

    recognizer = GestureRecognizer(score_threshold=0.35)
    stabilizer = GestureStabilizer(stable_frames=10, release_frames=5)
    command_manager = CommandManager(default_context="global")
    voice_recognition = VoiceRecognition(
        language="pt-BR", sample_rate=16000, recording_seconds=4
    )
    application_manager = ApplicationManager()
    browser_controller = BrowserController()
    mouse_controller = MouseController(smoothing=0.28, margin=0.08)
    word_controller = WordController()
    powerpoint_controller = PowerPointController()
    presentation_manager = PresentationManager()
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
    previous_loop_start = None
    # Estado isolado do controle de rolagem; não interfere no movimento do cursor.
    scroll_previous_y = None
    scroll_accumulator = 0.0
    metrics_file, metrics_writer = create_metrics_file()

    print("\nGestuOS iniciado com reconhecimento exclusivo do modelo Google.")
    print("Mao fechada: trocar aplicacao por voz.")
    print("Indicador apontado: mover o ponteiro do mouse.")
    print("Navegador: V=clique esquerdo; joinha para baixo=clique direito;")
    print("mao aberta + movimento vertical=rolar pagina; joinha para cima=informar pagina por voz.")
    print("Word: joinha para cima=ditar; joinha para baixo=comandos de voz;")
    print("mao aberta=salvar; V=novo paragrafo.")
    print("PowerPoint: mao aberta=proximo slide; V=slide anterior;")
    print("joinha para cima=iniciar apresentacao; joinha para baixo=comandos de voz.")
    print("PowerPoint: joinha para baixo ativa os comandos de voz.")
    print("Para abrir um arquivo: diga abrir apresentacao seguido do nome.")
    print("Demais comandos: sair, iniciar, proximo slide, slide anterior,")
    print("pausar apresentacao, tela preta ou tela branca.")
    if frame_callback is None:
        print("Pressione ESC para encerrar o GestuOS.\n")
    else:
        print("Use o botao PARAR da interface para encerrar o GestuOS.\n")

    try:
        while stop_event is None or not stop_event.is_set():
            # Cadencia real entre quadros: inclui esperas de voz e acoes externas.
            loop_start = time.perf_counter()
            if previous_loop_start is None:
                loop_fps = 0.0
            else:
                loop_elapsed = loop_start - previous_loop_start
                loop_fps = 1.0 / loop_elapsed if loop_elapsed > 0 else 0.0
            previous_loop_start = loop_start

            # Comando/evento sao registrados somente no quadro em que ocorrem.
            iteration_command = ""
            iteration_command_success = ""
            iteration_command_context = ""
            iteration_event_context = ""

            frame_read_start = time.perf_counter()
            success, frame = camera.read()
            frame_read_ms = (time.perf_counter() - frame_read_start) * 1000.0
            if not success:
                print("Erro na captura da imagem.")
                break

            vision_start = frame_read_start
            frame = cv2.flip(frame, 1)
            recognition_start = time.perf_counter()
            recognition = recognizer.recognize(frame)
            recognition_ms = (time.perf_counter() - recognition_start) * 1000.0
            vision_ms = (time.perf_counter() - vision_start) * 1000.0
            vision_fps = 1000.0 / vision_ms if vision_ms > 0 else 0.0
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

            event_handling_start = time.perf_counter()
            if stable_result["event"] and not awaiting_neutral_after_voice:
                iteration_event_context = current_context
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
                            if launch_result.get("success") and current_context == "browser":
                                # Reforça o posicionamento no monitor secundário.
                                # A janela em primeiro plano é priorizada para
                                # evitar mover uma janela antiga do navegador.
                                moved_to_secondary = move_browser_to_secondary_monitor()
                                if moved_to_secondary:
                                    launch_result["message"] += (
                                        " Navegador aberto na tela secundária."
                                    )
                                else:
                                    launch_result["message"] += (
                                        " Não foi possível confirmar o posicionamento "
                                        "na tela secundária."
                                    )
                            elif launch_result.get("success") and current_context == "powerpoint":
                                # O PowerPoint pode demorar mais para concluir a abertura.
                                # Reposiciona a janela ativa após o ApplicationManager.
                                moved_to_secondary = move_powerpoint_to_secondary_monitor(
                                    timeout=18, stable_checks=4, minimum_watch_seconds=5.0
                                )
                                if moved_to_secondary:
                                    launch_result["message"] += (
                                        " PowerPoint aberto na tela secundária."
                                    )
                                else:
                                    launch_result["message"] += (
                                        " Não foi possível confirmar o posicionamento "
                                        "do PowerPoint na tela secundária."
                                    )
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

                elif current_context == "browser" and last_event == "OPEN_HAND":
                    last_command = {
                        "command": "SCROLL_CONTROL_ACTIVE",
                        "recognized": True,
                        "command_context": "browser"
                    }
                    print("Controle de rolagem ativado: mova a mao para cima ou para baixo.")

                elif current_context == "browser" and last_event in ("THUMBS_DOWN", "VICTORY", "I_LOVE_YOU"):
                    browser_actions = {
                        "VICTORY": "LEFT_CLICK",
                        "THUMBS_DOWN": "RIGHT_CLICK",
                        "I_LOVE_YOU": "BACK",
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
                            "Dite o texto. Para pontuação, diga: vírgula, ponto, "
                            "ponto parágrafo, dois pontos, ponto e vírgula, "
                            "interrogação, exclamação, abre parênteses ou "
                            "fecha parênteses."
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
                            "recortar, colar, selecionar tudo, imprimir, substituir, "
                            "tab, negrito, italico ou sublinhado."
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

                elif current_context == "text_editor" and last_event == "I_LOVE_YOU":
                    escape_result = word_controller.press_escape()
                    print(escape_result["message"])
                    last_command = {
                        "command": "ESCAPE",
                        "recognized": escape_result["success"],
                        "command_context": "text_editor"
                    }

                elif current_context == "email" and last_event == "THUMBS_DOWN":
                    system_mode = "REDACTANDO_EMAIL"
                    stabilizer.reset()

                    # Cada campo precisa ser confirmado antes de solicitar o próximo.
                    recipient, recipient_ok = capture_confirmed_email_field(
                        voice_recognition=voice_recognition,
                        field_label="Destinatário",
                        prompt=(
                            "Diga o endereço de e-mail do destinatário. "
                            "Exemplo: nome arroba gmail ponto com."
                        ),
                        normalizer=email_controller.normalize_recipient,
                        validator=email_controller._valid_email
                    )

                    if not recipient_ok:
                        compose_result = {
                            "success": False,
                            "message": "Envio cancelado durante a confirmação do destinatário."
                        }
                    else:
                        spoken_subject, subject_ok = capture_confirmed_email_field(
                            voice_recognition=voice_recognition,
                            field_label="Assunto",
                            prompt="Diga o assunto do e-mail."
                        )

                        if not subject_ok:
                            compose_result = {
                                "success": False,
                                "message": "Envio cancelado durante a confirmação do assunto."
                            }
                        else:
                            spoken_body, body_ok = capture_confirmed_email_field(
                                voice_recognition=voice_recognition,
                                field_label="Mensagem",
                                prompt=(
                                "Diga o conteúdo da mensagem. Para pontuação, fale: vírgula, "
                                "ponto, ponto final, ponto parágrafo, dois pontos, ponto e vírgula, "
                                "interrogação, exclamação, abre parênteses ou fecha parênteses."
                            )
                            )

                            if not body_ok:
                                compose_result = {
                                    "success": False,
                                    "message": "Envio cancelado durante a confirmação da mensagem."
                                }
                            else:
                                spoken_body = email_controller.format_dictation(spoken_body)
                                print("\nREVISÃO FINAL DO E-MAIL")
                                print(f"Para: {recipient}")
                                print(f"Assunto: {spoken_subject}")
                                print(f"Mensagem: {spoken_body}")
                                confirmation = voice_recognition.listen(
                                    prompt=(
                                        "Todos os campos foram confirmados. "
                                        "Para enviar, diga 'confirmar envio'. "
                                        "Para cancelar, diga 'cancelar'."
                                    ),
                                    until_silence=True
                                )
                                normalized_confirmation = normalize_voice_confirmation(
                                    confirmation
                                )
                                if normalized_confirmation in (
                                    "confirmar envio", "confirmo envio", "pode enviar", "enviar"
                                ):
                                    compose_result = email_controller.send_email(
                                        recipient, spoken_subject, spoken_body
                                    )
                                else:
                                    compose_result = {
                                        "success": False,
                                        "message": "Envio cancelado pelo usuário."
                                    }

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
                            "Diga um comando. Para abrir um arquivo, diga "
                            "'abrir apresentação' e o nome da apresentação. "
                            "Outros comandos: sair da apresentação, iniciar apresentação, "
                            "próximo slide, slide anterior, pausar apresentação, "
                            "tela preta ou tela branca."
                        ),
                        until_silence=True
                    )

                    normalized_command = PresentationManager.normalize(
                        spoken_command
                    )

                    # A abertura de arquivos é tratada pelo PresentationManager.
                    # Os demais comandos continuam no PowerPointController.
                    if normalized_command.startswith((
                        "abrir apresentacao",
                        "abrir powerpoint",
                        "abrir power point"
                    )):
                        command_result = presentation_manager.open_from_voice(
                            spoken_command
                        )
                        if command_result.get("success"):
                            moved_to_secondary = move_powerpoint_to_secondary_monitor()
                            if moved_to_secondary:
                                command_result["message"] += (
                                    " Janela posicionada no monitor secundário."
                                )
                            else:
                                command_result["message"] += (
                                    " Não foi possível confirmar o posicionamento "
                                    "no monitor secundário."
                                )
                    else:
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

                # Mantem no CSV apenas o comando deste evento; last_command segue
                # sendo usado no painel como historico do ultimo comando.
                if last_command:
                    iteration_command = last_command.get("command") or ""
                    if iteration_command:
                        iteration_command_success = last_command.get("recognized", "")
                        iteration_command_context = last_command.get("command_context") or ""

            event_handling_ms = (time.perf_counter() - event_handling_start) * 1000.0

            # A mao aberta funciona como controle continuo de rolagem apenas
            # no contexto do navegador. Deslocar a palma para baixo rola a pagina
            # para baixo; deslocar para cima faz o inverso.
            scrolling_active = (
                current_context == "browser"
                and not awaiting_neutral_after_voice
                and hand_detected
                and detected_gesture == "OPEN_HAND"
                and stable_result["active_gesture"] == "OPEN_HAND"
            )

            if scrolling_active:
                palm_y = get_palm_center_y(landmarks)
                if palm_y is not None:
                    if scroll_previous_y is not None:
                        delta_y = palm_y - scroll_previous_y
                        # Filtra tremores muito pequenos da webcam.
                        if abs(delta_y) >= 0.001:
                            # Aumenta a sensibilidade porque a área útil de movimento
                            # da mão diante da webcam é relativamente curta.
                            # Um deslocamento vertical pequeno agora gera mais rolagem.
                            scroll_accumulator += -delta_y * 800.0
                            scroll_steps = int(scroll_accumulator)
                            # Permite deslocamentos maiores por quadro, mantendo
                            # um limite para evitar saltos excessivamente bruscos.
                            scroll_steps = max(-300, min(300, scroll_steps))

                            if scroll_steps != 0:
                                scroll_result = browser_controller.scroll_by(scroll_steps)
                                iteration_command = "SCROLL_UP" if scroll_steps > 0 else "SCROLL_DOWN"
                                iteration_command_success = scroll_result["success"]
                                iteration_command_context = "browser"
                                if not scroll_result["success"]:
                                    print(scroll_result["message"])
                                else:
                                    last_command = {
                                        "command": iteration_command,
                                        "recognized": True,
                                        "command_context": "browser"
                                    }
                                scroll_accumulator -= scroll_steps
                    scroll_previous_y = palm_y
            else:
                scroll_previous_y = None
                scroll_accumulator = 0.0

            # fps mede captura + visao; loop_fps mede a cadencia efetiva,
            # incluindo eventuais bloqueios de reconhecimento de voz.
            fps = vision_fps

            metrics_writer.writerow([
                datetime.now().isoformat(timespec="milliseconds"),
                round(fps, 2),
                round(loop_fps, 2),
                round(vision_ms, 2),
                round(frame_read_ms, 2),
                round(recognition_ms, 2),
                round(event_handling_ms, 2),
                hand_detected,
                google_gesture,
                detected_gesture,
                round(recognition["confidence"], 3),
                stable_result["candidate"],
                stable_result["count"],
                stable_result["active_gesture"],
                stable_result["event"],
                iteration_event_context,
                current_context,
                iteration_command,
                iteration_command_success,
                iteration_command_context,
                mouse_active
            ])

            draw_hand_landmarks(frame, landmarks)
            draw_panel(
                frame, recognition, stable_result, fps, event_count,
                last_event, event_history, current_context, last_command,
                system_mode, application_manager.get_active_application(),
                mouse_active
            )
            if frame_callback is not None:
                # Envia para a GUI o quadro ja processado pelo GestuOS.
                frame_callback(frame.copy())
            else:
                cv2.imshow("GestuOS - Monitoramento", frame)
                if cv2.waitKey(1) & 0xFF == 27:
                    break

    finally:
        camera.release()
        recognizer.close()
        metrics_file.close()
        if frame_callback is None:
            cv2.destroyAllWindows()
        print("\nGestuOS finalizado.")
        print(f"Total de eventos: {event_count}")
        print("Metricas salvas em CSV.")


if __name__ == "__main__":
    main()
