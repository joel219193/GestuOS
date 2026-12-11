"""
Interface gráfica do GestuOS.
A lógica de reconhecimento, estabilização, voz e automação permanece no main.py.
A GUI apenas exibe os quadros processados e as mensagens originais do terminal.
"""
import sys
import threading
import time
from datetime import datetime

import cv2
from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QImage, QPixmap, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QPlainTextEdit, QVBoxLayout, QHBoxLayout, QFrame, QSizePolicy
)

import main as gestuos_runtime


class LogStream:
    """Redireciona os prints originais para o painel de console da interface."""
    def __init__(self, signal):
        self.signal = signal
        self._buffer = ""

    def write(self, text):
        if not text:
            return 0
        self._buffer += str(text)
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            self.signal.emit(line)
        return len(text)

    def flush(self):
        if self._buffer:
            self.signal.emit(self._buffer)
            self._buffer = ""


class GestuOSWorker(QThread):
    frame_ready = Signal(object)
    log_line = Signal(str)
    finished_runtime = Signal()

    def __init__(self):
        super().__init__()
        self.stop_event = threading.Event()

    def stop(self):
        self.stop_event.set()

    def run(self):
        import contextlib
        stream = LogStream(self.log_line)
        try:
            with contextlib.redirect_stdout(stream):
                gestuos_runtime.main(
                    frame_callback=self.frame_ready.emit,
                    stop_event=self.stop_event
                )
        except Exception as exc:
            self.log_line.emit(f"ERRO FATAL: {type(exc).__name__}: {exc}")
        finally:
            stream.flush()
            self.finished_runtime.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.setWindowTitle("GestuOS | Gesture & Voice Computing")
        self.resize(1440, 900)
        self.setMinimumSize(1050, 700)
        self._build_ui()
        self._apply_style()
        self._append_log("Interface carregada. Pronto para iniciar o GestuOS.")

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 22)
        layout.setSpacing(16)

        header = QFrame()
        header.setObjectName("header")
        h = QHBoxLayout(header)
        brand = QVBoxLayout()
        title = QLabel("GESTUOS")
        title.setObjectName("title")
        subtitle = QLabel("GESTURE & VOICE COMPUTING")
        subtitle.setObjectName("subtitle")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        h.addLayout(brand)
        h.addStretch()
        self.status = QLabel("●  SISTEMA PARADO")
        self.status.setObjectName("status")
        h.addWidget(self.status)
        layout.addWidget(header)

        content = QHBoxLayout()
        content.setSpacing(16)

        camera_card = QFrame()
        camera_card.setObjectName("card")
        camera_layout = QVBoxLayout(camera_card)
        camera_layout.setContentsMargins(18, 16, 18, 18)
        camera_title = QLabel("VISUALIZAÇÃO EM TEMPO REAL")
        camera_title.setObjectName("sectionTitle")
        camera_layout.addWidget(camera_title)
        self.camera = QLabel("A câmera aparecerá aqui quando o GestuOS for iniciado.")
        self.camera.setObjectName("camera")
        self.camera.setAlignment(Qt.AlignCenter)
        self.camera.setMinimumSize(640, 480)
        self.camera.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        camera_layout.addWidget(self.camera, 1)
        controls = QHBoxLayout()
        self.start_button = QPushButton("▶  INICIAR GESTUOS")
        self.start_button.setObjectName("primary")
        self.stop_button = QPushButton("■  PARAR")
        self.stop_button.setObjectName("secondary")
        self.stop_button.setEnabled(False)
        self.start_button.clicked.connect(self.start_runtime)
        self.stop_button.clicked.connect(self.stop_runtime)
        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addStretch()
        camera_layout.addLayout(controls)
        content.addWidget(camera_card, 3)

        console_card = QFrame()
        console_card.setObjectName("card")
        console_layout = QVBoxLayout(console_card)
        console_layout.setContentsMargins(18, 16, 18, 18)
        console_title = QLabel("CONSOLE DO GESTUOS")
        console_title.setObjectName("sectionTitle")
        console_hint = QLabel("Mensagens originais do processamento e dos comandos")
        console_hint.setObjectName("muted")
        self.console = QPlainTextEdit()
        self.console.setObjectName("console")
        self.console.setReadOnly(True)
        self.console.document().setMaximumBlockCount(1500)
        console_layout.addWidget(console_title)
        console_layout.addWidget(console_hint)
        console_layout.addWidget(self.console, 1)
        content.addWidget(console_card, 2)
        layout.addLayout(content, 1)

        footer = QLabel("Reconhecimento, gestos, comandos de voz e automações executados pelo runtime original.")
        footer.setObjectName("footer")
        layout.addWidget(footer)

    def _apply_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #0b1220; color: #e5edf8; }
            #header, #card { background: #111c2e; border: 1px solid #24344d; border-radius: 16px; }
            #header { padding: 8px; }
            #title { color: #f5f8ff; font-size: 27px; font-weight: 800; letter-spacing: 3px; }
            #subtitle { color: #7f9bbd; font-size: 10px; letter-spacing: 2px; }
            #status { color: #f5bd4f; font-weight: 700; padding: 8px 14px; }
            #sectionTitle { color: #dce8f8; font-size: 13px; font-weight: 700; letter-spacing: 1px; }
            #muted, #footer { color: #8193aa; font-size: 11px; }
            #camera { background: #070c14; border: 1px solid #26374f; border-radius: 10px; color: #8292a8; }
            #console { background: #080e18; border: 1px solid #26374f; border-radius: 10px; color: #b8d5c5; padding: 10px; font-family: Consolas, 'Cascadia Mono', monospace; font-size: 11px; }
            QPushButton { border: 0; border-radius: 9px; padding: 12px 18px; font-weight: 700; }
            QPushButton#primary { background: #2478d4; color: white; }
            QPushButton#primary:hover { background: #328ce9; }
            QPushButton#secondary { background: #26364d; color: #e5edf8; }
            QPushButton#secondary:hover { background: #344963; }
            QPushButton:disabled { background: #1a2637; color: #65758b; }
        """)

    @Slot()
    def start_runtime(self):
        if self.worker and self.worker.isRunning():
            return
        self.console.clear()
        self._append_log("Inicializando o runtime original...")
        self.worker = GestuOSWorker()
        self.worker.frame_ready.connect(self.show_frame)
        self.worker.log_line.connect(self._append_log)
        self.worker.finished_runtime.connect(self.runtime_finished)
        self.worker.start()
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status.setText("●  SISTEMA EM EXECUÇÃO")
        self.status.setStyleSheet("color: #55d69e; font-weight: 700;")

    @Slot()
    def stop_runtime(self):
        if self.worker and self.worker.isRunning():
            self._append_log("Solicitação de encerramento enviada...")
            self.worker.stop()
            self.stop_button.setEnabled(False)

    @Slot(object)
    def show_frame(self, frame):
        if frame is None:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb.shape
        image = QImage(rgb.data, width, height, channels * width, QImage.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(image)
        self.camera.setPixmap(pixmap.scaled(
            self.camera.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        ))

    @Slot(str)
    def _append_log(self, message):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.console.appendPlainText(f"[{stamp}] {message}")
        bar = self.console.verticalScrollBar()
        bar.setValue(bar.maximum())

    @Slot()
    def runtime_finished(self):
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status.setText("●  SISTEMA PARADO")
        self.status.setStyleSheet("color: #f5bd4f; font-weight: 700;")
        self._append_log("Runtime finalizado.")

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(7000)
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
