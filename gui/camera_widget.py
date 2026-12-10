import cv2
import time

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from src.gesture_recognition import GestureRecognizer
from src.gesture_stabilizer import GestureStabilizer


# =========================================================
# CONEXÕES DOS LANDMARKS DA MÃO
# =========================================================

HAND_CONNECTIONS = [
    # Polegar
    (0, 1), (1, 2), (2, 3), (3, 4),

    # Indicador
    (0, 5), (5, 6), (6, 7), (7, 8),

    # Médio
    (0, 9), (9, 10), (10, 11), (11, 12),

    # Anelar
    (0, 13), (13, 14), (14, 15), (15, 16),

    # Mindinho
    (0, 17), (17, 18), (18, 19), (19, 20),

    # Ligações entre dedos
    (5, 9), (9, 13), (13, 17)
]


# =========================================================
# THREAD DA CÂMERA E RECONHECIMENTO
# =========================================================

class CameraThread(QThread):

    frame_ready = Signal(QImage)
    camera_status = Signal(str)
    fps_updated = Signal(str)

    hand_status = Signal(str)
    gesture_status = Signal(str)
    event_detected = Signal(str)

    def __init__(self, camera_index=0):
        super().__init__()

        self.camera_index = camera_index
        self.running = False

        self.recognizer = None
        self.stabilizer = None

    # =====================================================
    # EXECUÇÃO DA THREAD
    # =====================================================

    def run(self):

        cap = cv2.VideoCapture(self.camera_index)

        if not cap.isOpened():

            self.camera_status.emit("Erro ao conectar")

            cap.release()
            return

        self.running = True

        self.camera_status.emit("Conectada")

        # =================================================
        # INICIALIZAÇÃO DO RECONHECIMENTO
        # =================================================

        try:

            self.recognizer = GestureRecognizer()

            self.stabilizer = GestureStabilizer(
                stable_frames=5,
                release_frames=5
            )

            self.event_detected.emit(
                "Reconhecimento de gestos inicializado."
            )

        except Exception as error:

            self.event_detected.emit(
                f"Erro no reconhecimento: {error}"
            )

            self.recognizer = None
            self.stabilizer = None

        # =================================================
        # CONTROLE DE FPS
        # =================================================

        frame_count = 0
        start_time = time.time()

        # =================================================
        # LOOP PRINCIPAL
        # =================================================

        while self.running:

            ret, frame = cap.read()

            if not ret:
                continue

            # Espelhamento
            frame = cv2.flip(frame, 1)

            height, width, _ = frame.shape

            # =================================================
            # RECONHECIMENTO
            # =================================================

            recognition = None
            stabilization = None

            if self.recognizer and self.stabilizer:

                try:

                    recognition = self.recognizer.recognize(frame)

                    raw_gesture = recognition["gesture"]

                    stabilization = self.stabilizer.update(
                        raw_gesture
                    )

                    # -----------------------------------------
                    # STATUS DA MÃO
                    # -----------------------------------------

                    if recognition["hand_detected"]:

                        self.hand_status.emit("Detectada")

                    else:

                        self.hand_status.emit(
                            "Não detectada"
                        )

                    # -----------------------------------------
                    # GESTO ESTABILIZADO
                    # -----------------------------------------

                    active_gesture = (
                        stabilization["active_gesture"]
                    )

                    candidate = stabilization["candidate"]

                    count = stabilization["count"]

                    if active_gesture:

                        status_text = active_gesture

                    elif candidate:

                        status_text = (
                            f"{candidate} "
                            f"({count}/5)"
                        )

                    else:

                        status_text = "---"

                    self.gesture_status.emit(
                        status_text
                    )

                    # -----------------------------------------
                    # EVENTO ESTABILIZADO
                    # -----------------------------------------

                    if stabilization["event"]:

                        self.event_detected.emit(
                            f"Gesto estabilizado: "
                            f"{stabilization['event']}"
                        )

                except Exception as error:

                    self.event_detected.emit(
                        f"Erro no processamento: {error}"
                    )

            # =================================================
            # DESENHO DOS LANDMARKS
            # =================================================

            if recognition:

                landmarks = recognition["landmarks"]

                if landmarks:

                    points = []

                    for landmark in landmarks:

                        x = int(landmark.x * width)
                        y = int(landmark.y * height)

                        points.append((x, y))

                    # -----------------------------------------
                    # CONEXÕES
                    # -----------------------------------------

                    for start, end in HAND_CONNECTIONS:

                        cv2.line(
                            frame,
                            points[start],
                            points[end],
                            (0, 255, 0),
                            2
                        )

                    # -----------------------------------------
                    # PONTOS
                    # -----------------------------------------

                    for point in points:

                        cv2.circle(
                            frame,
                            point,
                            5,
                            (0, 0, 255),
                            -1
                        )

            # =================================================
            # INFORMAÇÕES VISUAIS
            # =================================================

            if recognition:

                raw = recognition["google_gesture"]

                confidence = recognition["confidence"]

                mapped = recognition["gesture"]

                # ---------------------------------------------
                # GESTO DETECTADO
                # ---------------------------------------------

                cv2.putText(
                    frame,
                    f"GESTO: {mapped}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

                # ---------------------------------------------
                # MODELO GOOGLE
                # ---------------------------------------------

                cv2.putText(
                    frame,
                    f"GOOGLE: {raw}",
                    (20, 75),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 0),
                    2
                )

                # ---------------------------------------------
                # CONFIANÇA
                # ---------------------------------------------

                cv2.putText(
                    frame,
                    f"CONFIANCA: {confidence:.2f}",
                    (20, 110),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

            # =================================================
            # ESTABILIZADOR
            # =================================================

            if stabilization:

                active = stabilization["active_gesture"]

                candidate = stabilization["candidate"]

                count = stabilization["count"]

                if active:

                    stabilization_text = (
                        f"ATIVO: {active}"
                    )

                elif candidate:

                    stabilization_text = (
                        f"VALIDANDO: "
                        f"{candidate} {count}/5"
                    )

                else:

                    stabilization_text = (
                        "AGUARDANDO GESTO"
                    )

                cv2.putText(
                    frame,
                    stabilization_text,
                    (20, height - 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

            # =================================================
            # CONVERSÃO PARA QT
            # =================================================

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            height, width, channels = rgb_frame.shape

            image = QImage(
                rgb_frame.data,
                width,
                height,
                channels * width,
                QImage.Format.Format_RGB888
            ).copy()

            self.frame_ready.emit(image)

            # =================================================
            # FPS
            # =================================================

            frame_count += 1

            elapsed = time.time() - start_time

            if elapsed >= 1:

                fps = frame_count / elapsed

                self.fps_updated.emit(
                    f"{fps:.1f}"
                )

                frame_count = 0

                start_time = time.time()

        # =================================================
        # FINALIZAÇÃO
        # =================================================

        cap.release()

        if self.recognizer:

            try:
                self.recognizer.close()

            except Exception:
                pass

        self.recognizer = None
        self.stabilizer = None

        self.camera_status.emit("Desconectada")

    # =====================================================
    # PARAR THREAD
    # =====================================================

    def stop(self):

        self.running = False

        self.wait()


# =========================================================
# WIDGET DA CÂMERA
# =========================================================

class CameraWidget(QLabel):

    def __init__(self):

        super().__init__()

        self.setObjectName("camera_placeholder")

        self.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.setText(
            "CAMERA\n\n"
            "A câmera será iniciada pelo sistema."
        )

        self.camera_thread = None

        # Callbacks MainWindow

        self.camera_thread_status = None
        self.fps_callback = None
        self.hand_callback = None
        self.gesture_callback = None
        self.event_callback = None

    # =====================================================
    # INICIAR CÂMERA
    # =====================================================

    def start_camera(self):

        if self.camera_thread is not None:

            return

        self.camera_thread = CameraThread()

        self.camera_thread.frame_ready.connect(
            self.update_frame
        )

        self.camera_thread.camera_status.connect(
            self.camera_status_changed
        )

        self.camera_thread.fps_updated.connect(
            self.fps_changed
        )

        self.camera_thread.hand_status.connect(
            self.hand_changed
        )

        self.camera_thread.gesture_status.connect(
            self.gesture_changed
        )

        self.camera_thread.event_detected.connect(
            self.event_changed
        )

        self.camera_thread.start()

    # =====================================================
    # ATUALIZAR IMAGEM
    # =====================================================

    def update_frame(self, image):

        pixmap = QPixmap.fromImage(image)

        scaled_pixmap = pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.setPixmap(scaled_pixmap)

    # =====================================================
    # STATUS DA CÂMERA
    # =====================================================

    def camera_status_changed(self, status):

        if status == "Conectada":

            self.setText("")

        elif status == "Desconectada":

            self.setText(
                "Câmera desconectada"
            )

        elif status == "Erro ao conectar":

            self.setText(
                "Não foi possível acessar a câmera."
            )

        if self.camera_thread_status:

            self.camera_thread_status(status)

    # =====================================================
    # FPS
    # =====================================================

    def fps_changed(self, fps):

        if self.fps_callback:

            self.fps_callback(fps)

    # =====================================================
    # STATUS DA MÃO
    # =====================================================

    def hand_changed(self, status):

        if self.hand_callback:

            self.hand_callback(status)

    # =====================================================
    # STATUS DO GESTO
    # =====================================================

    def gesture_changed(self, gesture):

        if self.gesture_callback:

            self.gesture_callback(gesture)

    # =====================================================
    # EVENTOS
    # =====================================================

    def event_changed(self, event):

        if self.event_callback:

            self.event_callback(event)

    # =====================================================
    # DESLIGAR CÂMERA
    # =====================================================

    def stop_camera(self):

        if self.camera_thread is not None:

            self.camera_thread.stop()

            self.camera_thread = None

            self.clear()

            self.setText(
                "CAMERA\n\n"
                "Câmera desligada."
            )