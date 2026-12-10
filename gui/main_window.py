from datetime import datetime
import unicodedata

from PySide6.QtCore import QThread, Signal

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QListWidget,
    QPushButton,
)

from gui.camera_widget import CameraWidget
from gui.interaction_panel import InteractionPanel
from gui.event_bridge import EventBridge
from gui.event_controller import EventController
from gui.application_manager import ApplicationManager

try:
    from src.voice_recognition import VoiceRecognition
    from src.application_manager import ApplicationManager as CoreApplicationManager
except ImportError:
    from voice_recognition import VoiceRecognition
    from application_manager import ApplicationManager as CoreApplicationManager




class ApplicationVoiceWorker(QThread):
    """Ouve a seleção da aplicação sem bloquear a interface gráfica."""

    finished_result = Signal(str, str, str, bool)

    def run(self):
        try:
            voice = VoiceRecognition(language="pt-BR")
            spoken_text = voice.listen(
                prompt="Diga E-mail, Navegador, Word ou PowerPoint.",
                until_silence=True
            )

            if not spoken_text:
                self.finished_result.emit(
                    "", "", "Não foi possível reconhecer a aplicação. Tente novamente.",
                    False
                )
                return

            manager = CoreApplicationManager()
            result = manager.activate_from_voice(spoken_text)

            if not result.get("success"):
                self.finished_result.emit(
                    spoken_text, "", result.get("message", "Aplicação não reconhecida."),
                    False
                )
                return

            launch_result = manager.launch_active_application()
            success = launch_result.get("success", False)
            message = launch_result.get("message", result.get("message", ""))

            self.finished_result.emit(
                spoken_text,
                result.get("application", ""),
                message,
                success
            )

        except Exception as error:
            self.finished_result.emit(
                "", "", f"Erro no reconhecimento de voz: {error}", False
            )



class VoiceCommandWorker(QThread):
    """Executa comandos vocais no contexto da aplicação ativa, fora da GUI."""

    finished_result = Signal(str, str, bool)

    def __init__(self, application_id, mode):
        super().__init__()
        self.application_id = application_id
        self.mode = mode

    @staticmethod
    def normalize_confirmation(text):
        if not text:
            return ""
        normalized = unicodedata.normalize("NFD", text.lower().strip())
        normalized = "".join(
            char for char in normalized
            if unicodedata.category(char) != "Mn"
        )
        return " ".join(normalized.strip(" .,!?").split())

    def _capture_confirmed_field(
        self, voice, label, prompt, normalizer=None, validator=None
    ):
        for _ in range(3):
            raw = voice.listen(prompt=prompt, until_silence=True)
            value = normalizer(raw) if normalizer else (raw or "").strip()

            if not value:
                continue
            if validator and not validator(value):
                continue

            for _ in range(3):
                answer = self.normalize_confirmation(
                    voice.listen(
                        prompt=(
                            f"{label}: {value}. Diga confirmar, corrigir "
                            "ou cancelar."
                        ),
                        until_silence=True
                    )
                )
                if answer in ("confirmar", "confirmo", "sim", "correto", "esta correto"):
                    return value, True
                if answer in ("corrigir", "repetir", "gravar novamente", "refazer"):
                    break
                if answer in ("cancelar", "cancela", "desistir"):
                    return None, False
        return None, False

    def _run_email_flow(self, voice):
        from src.email_controller import EmailController

        email = EmailController()

        recipient, ok = self._capture_confirmed_field(
            voice,
            "Destinatário",
            "Diga o endereço de e-mail. Exemplo: nome arroba gmail ponto com.",
            normalizer=email.normalize_recipient,
            validator=email._valid_email
        )
        if not ok:
            return "Composição do e-mail cancelada ou destinatário não reconhecido.", False

        subject, ok = self._capture_confirmed_field(
            voice, "Assunto", "Diga o assunto do e-mail."
        )
        if not ok:
            return "Composição do e-mail cancelada no assunto.", False

        body, ok = self._capture_confirmed_field(
            voice, "Mensagem", "Diga o conteúdo da mensagem."
        )
        if not ok:
            return "Composição do e-mail cancelada na mensagem.", False

        confirmation = self.normalize_confirmation(
            voice.listen(
                prompt=(
                    f"Revisão final. Destinatário: {recipient}. "
                    f"Assunto: {subject}. Mensagem: {body}. "
                    "Para enviar, diga confirmar envio. Para cancelar, diga cancelar."
                ),
                until_silence=True
            )
        )

        if confirmation not in (
            "confirmar envio", "confirmo envio", "pode enviar", "enviar"
        ):
            return "Envio cancelado pelo usuário.", False

        result = email.send_email(recipient, subject, body)
        return result.get("message", "Operação de e-mail concluída."), result.get("success", False)

    def run(self):
        try:
            from src.voice_recognition import VoiceRecognition

            voice = VoiceRecognition(language="pt-BR")

            if self.application_id == "browser":
                spoken = voice.listen(
                    prompt="Diga o endereço da página ou o assunto que deseja pesquisar.",
                    until_silence=True
                )
                if not spoken:
                    self.finished_result.emit("", "Nenhuma fala foi reconhecida.", False)
                    return
                from src.browser_controller import BrowserController
                result = BrowserController().open_page_from_voice(spoken)
                self.finished_result.emit(
                    spoken, result.get("message", ""), result.get("success", False)
                )
                return

            if self.application_id == "text_editor":
                from src.word_controller import WordController
                controller = WordController()

                if self.mode == "dictation":
                    spoken = voice.listen(
                        prompt=(
                            "Dite o texto. Para pontuação, diga vírgula, ponto final, "
                            "dois pontos, ponto e vírgula, novo parágrafo ou nova linha."
                        ),
                        until_silence=True
                    )
                    result = controller.insert_dictation(spoken)
                else:
                    spoken = voice.listen(
                        prompt=(
                            "Diga um comando: salvar documento, fechar Word, enter, "
                            "novo parágrafo, nova linha, desfazer, refazer, copiar, "
                            "recortar, colar, selecionar tudo, imprimir, localizar, "
                            "negrito, itálico ou sublinhado."
                        ),
                        until_silence=True
                    )
                    result = controller.execute_voice_command(spoken)

                self.finished_result.emit(
                    spoken or "", result.get("message", ""),
                    result.get("success", False)
                )
                return

            if self.application_id == "powerpoint":
                spoken = voice.listen(
                    prompt=(
                        "Diga um comando: sair da apresentação, iniciar apresentação, "
                        "próximo slide, slide anterior, pausar apresentação, tela preta "
                        "ou tela branca. Para abrir um arquivo, diga abrir apresentação "
                        "e o nome do arquivo."
                    ),
                    until_silence=True
                )
                if not spoken:
                    self.finished_result.emit("", "Nenhuma fala foi reconhecida.", False)
                    return

                normalized = self.normalize_confirmation(spoken)
                if "abrir apresentacao" in normalized:
                    from src.presentation_manager import PresentationManager
                    result = PresentationManager().open_from_voice(spoken)
                else:
                    from src.powerpoint_controller import PowerPointController
                    result = PowerPointController().execute_voice_command(spoken)

                self.finished_result.emit(
                    spoken, result.get("message", ""),
                    result.get("success", False)
                )
                return

            if self.application_id == "email":
                message, success = self._run_email_flow(voice)
                self.finished_result.emit("Composição de e-mail", message, success)
                return

            self.finished_result.emit(
                "", "Selecione uma aplicação antes de usar comandos de voz.", False
            )

        except Exception as error:
            self.finished_result.emit(
                "", f"Erro ao executar comando de voz: {error}", False
            )


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("GestuOS")
        self.resize(1280, 950)
        self.setMinimumSize(1000, 800)

        self.event_bridge = EventBridge()
        self.application_manager = ApplicationManager()
        self.event_controller = EventController(
            self.application_manager
        )

        self.voice_worker = None
        self.command_worker = None
        self.active_application_id = None

        self.setup_ui()
        self.connect_events()

    # =====================================================
    # CONFIGURAÇÃO DA INTERFACE
    # =====================================================

    def setup_ui(self):

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(18)

        # CABEÇALHO
        main_layout.addWidget(
            self.create_header()
        )

        # ÁREA PRINCIPAL
        content_layout = QHBoxLayout()
        content_layout.setSpacing(18)

        camera_panel = self.create_camera_panel()
        status_panel = self.create_status_panel()

        content_layout.addWidget(camera_panel, 3)
        content_layout.addWidget(status_panel, 1)

        main_layout.addLayout(content_layout, 4)

        # CENTRAL DE INTERAÇÃO
        self.interaction_panel = InteractionPanel()

        main_layout.addWidget(
            self.interaction_panel,
            2
        )

        # HISTÓRICO
        main_layout.addWidget(
            self.create_events_panel(),
            1
        )

    # =====================================================
    # CONEXÃO DOS EVENTOS
    # =====================================================

    def connect_events(self):

        # Solicitações da Central de Interação

        self.interaction_panel.interaction_requested.connect(
            self.event_bridge.interaction_event.emit
        )

        self.interaction_panel.log_requested.connect(
            self.event_bridge.log_event.emit
        )

        # Event Controller

        self.event_controller.interaction_event.connect(
            self.event_bridge.interaction_event.emit
        )

        self.event_controller.log_event.connect(
            self.event_bridge.log_event.emit
        )

        self.event_controller.gesture_event.connect(
            self.update_gesture_status
        )

        self.event_controller.gesture_event.connect(
            self.handle_application_gesture
        )

        # Application Manager

        self.application_manager.log_event.connect(
            self.event_bridge.log_event.emit
        )

        self.application_manager.status_changed.connect(
            self.event_bridge.status_event.emit
        )

        self.application_manager.selection_requested.connect(
            self.on_application_selection_requested
        )

        self.application_manager.application_selected.connect(
            self.on_application_selected
        )

        # Eventos direcionados à interface

        self.event_bridge.interaction_event.connect(
            self.update_interaction
        )

        self.event_bridge.log_event.connect(
            self.add_event
        )

        self.event_bridge.status_event.connect(
            self.update_status
        )

    # =====================================================
    # PROCESSAMENTO DE GESTOS
    # =====================================================

    def process_gesture_event(self, event):

        prefix = "Gesto estabilizado:"

        if event.startswith(prefix):
            event = event.replace(prefix, "", 1).strip()

        self.event_controller.process_event(event)

    def update_gesture_status(self, gesture):

        self.update_status(
            "Gesto",
            gesture
        )

    # =====================================================
    # APPLICATION MANAGER
    # =====================================================

    def on_application_selection_requested(self):

        self.update_interaction(
            "Ouvindo",
            "Seleção de aplicação",
            "Fale o nome da aplicação: E-mail, Navegador, Word ou PowerPoint."
        )

        self.event_bridge.log_event.emit(
            "Reconhecimento de voz iniciado para selecionar a aplicação."
        )

        if self.voice_worker is not None and self.voice_worker.isRunning():
            self.event_bridge.log_event.emit(
                "O reconhecimento de voz já está em andamento."
            )
            return

        self.voice_worker = ApplicationVoiceWorker()
        self.voice_worker.finished_result.connect(
            self.on_application_voice_result
        )
        self.voice_worker.start()

    def on_application_voice_result(self, spoken_text, application, message, success):

        if spoken_text:
            self.event_bridge.log_event.emit(
                f"Comando de voz reconhecido: {spoken_text}"
            )

        self.event_bridge.log_event.emit(message)

        if not success:
            self.update_interaction(
                "Atenção",
                "Não foi possível selecionar a aplicação",
                "Faça novamente o gesto de punho fechado e diga o nome da aplicação."
            )
            return

        application_keys = {
            "E-mail": "email",
            "Navegador": "navegador",
            "Word": "word",
            "PowerPoint": "powerpoint",
        }

        application_key = application_keys.get(application)

        if application_key:
            core_ids = {
                "email": "email",
                "navegador": "browser",
                "word": "text_editor",
                "powerpoint": "powerpoint",
            }
            self.active_application_id = core_ids[application_key]
            self.application_manager.select_application(application_key)

    def on_application_selected(self, application):

        self.update_status("Aplicação", application)

        self.update_interaction(
            "Ativo",
            f"{application} selecionado",
            f"Aguardando interação com {application}."
        )

        self.event_bridge.log_event.emit(
            f"GestuOS preparado para controlar {application}."
        )

    def handle_application_gesture(self, gesture):
        """Encaminha gestos de ativação vocal conforme a aplicação selecionada."""

        app_id = self.active_application_id

        if gesture == "THUMBS_DOWN":
            if app_id not in ("text_editor", "powerpoint", "email", "browser"):
                return
            self.start_voice_command("command")
            return

        if gesture == "THUMBS_UP":
            if app_id == "text_editor":
                self.start_voice_command("dictation")
            elif app_id == "browser":
                self.start_voice_command("browser_page")

    def start_voice_command(self, mode):
        if not self.active_application_id:
            self.update_interaction(
                "Atenção",
                "Nenhuma aplicação selecionada",
                "Faça CLOSED_FIST e escolha uma aplicação primeiro."
            )
            return

        if self.command_worker is not None and self.command_worker.isRunning():
            self.event_bridge.log_event.emit(
                "Já existe uma operação de voz em andamento."
            )
            return

        prompts = {
            "command": "Aguardando comando de voz.",
            "dictation": "Aguardando texto para ditado.",
            "browser_page": "Aguardando endereço ou pesquisa por voz.",
        }
        self.update_interaction(
            "Ouvindo",
            f"Comando de voz — {self.application_manager.current_application}",
            prompts.get(mode, "Aguardando fala.")
        )
        self.update_status("Modo", "Comando de voz")
        self.event_bridge.log_event.emit(
            f"Escuta iniciada: aplicação={self.active_application_id}, modo={mode}."
        )

        self.command_worker = VoiceCommandWorker(
            self.active_application_id, mode
        )
        self.command_worker.finished_result.connect(
            self.on_voice_command_result
        )
        self.command_worker.start()

    def on_voice_command_result(self, spoken_text, message, success):
        if spoken_text:
            self.event_bridge.log_event.emit(
                f"Fala reconhecida: {spoken_text}"
            )

        self.event_bridge.log_event.emit(message)

        if success:
            self.update_interaction(
                "Concluído",
                "Comando executado",
                message
            )
        else:
            self.update_interaction(
                "Atenção",
                "Comando não executado",
                message or "Não foi possível reconhecer ou executar o comando."
            )

        self.update_status("Modo", "Controle de aplicação")

    # =====================================================
    # CENTRAL DE INTERAÇÃO
    # =====================================================

    def update_interaction(
        self,
        state,
        instruction,
        command
    ):

        self.interaction_panel.update_message(
            state,
            instruction,
            command
        )

    # =====================================================
    # HISTÓRICO DE EVENTOS
    # =====================================================

    def add_event(self, message):

        timestamp = datetime.now().strftime("%H:%M:%S")

        self.event_list.insertItem(
            0,
            f"{timestamp}  |  {message}"
        )

    # =====================================================
    # ATUALIZAÇÃO DOS INDICADORES
    # =====================================================

    def update_status(self, name, value):

        if name in self.status_labels:

            self.status_labels[name].setText(value)

    # =====================================================
    # CABEÇALHO
    # =====================================================

    def create_header(self):

        frame = QFrame()
        frame.setObjectName("header")

        layout = QHBoxLayout(frame)

        title = QLabel("GESTUOS")
        title.setObjectName("title")

        subtitle = QLabel(
            "GESTURE & VOICE COMPUTING"
        )

        subtitle.setObjectName("subtitle")

        title_layout = QVBoxLayout()

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        system_status = QLabel(
            "● SISTEMA PRONTO"
        )

        system_status.setObjectName(
            "system_status"
        )

        layout.addLayout(title_layout)
        layout.addStretch()
        layout.addWidget(system_status)

        return frame

    # =====================================================
    # PAINEL DA CÂMERA
    # =====================================================

    def create_camera_panel(self):

        frame = QFrame()
        frame.setObjectName("panel")

        layout = QVBoxLayout(frame)

        title = QLabel(
            "VISUALIZAÇÃO DA CÂMERA"
        )

        title.setObjectName("panel_title")

        self.camera_widget = CameraWidget()

        # Atualização da detecção da mão

        self.camera_widget.hand_callback = (
            lambda status: self.update_status(
                "Mão",
                status
            )
        )

        # Atualização visual do gesto

        self.camera_widget.gesture_callback = (
            lambda gesture: self.update_status(
                "Gesto",
                gesture
            )
        )

        # Encaminhamento do evento estabilizado
        # para o Event Controller

        self.camera_widget.event_callback = (
            self.process_gesture_event
        )

        # Atualização do status da câmera

        self.camera_widget.camera_thread_status = (
            self.update_camera_status
        )

        # Atualização do FPS

        self.camera_widget.fps_callback = (
            self.update_fps
        )

        # BOTÕES

        buttons_layout = QHBoxLayout()

        self.btn_camera_start = QPushButton(
            "INICIAR CÂMERA"
        )

        self.btn_camera_stop = QPushButton(
            "DESLIGAR CÂMERA"
        )

        self.btn_camera_start.setObjectName(
            "camera_button"
        )

        self.btn_camera_stop.setObjectName(
            "camera_button"
        )

        self.btn_camera_start.clicked.connect(
            self.start_camera
        )

        self.btn_camera_stop.clicked.connect(
            self.stop_camera
        )

        buttons_layout.addWidget(
            self.btn_camera_start
        )

        buttons_layout.addWidget(
            self.btn_camera_stop
        )

        layout.addWidget(title)

        layout.addWidget(
            self.camera_widget,
            1
        )

        layout.addLayout(
            buttons_layout
        )

        return frame

    # =====================================================
    # PAINEL DE STATUS
    # =====================================================

    def create_status_panel(self):

        frame = QFrame()
        frame.setObjectName("panel")

        layout = QVBoxLayout(frame)

        title = QLabel(
            "STATUS DO SISTEMA"
        )

        title.setObjectName("panel_title")

        layout.addWidget(title)

        self.status_labels = {}

        statuses = [
            ("Sistema", "Pronto"),
            ("Câmera", "Desconectada"),
            ("Mão", "Não detectada"),
            ("Gesto", "---"),
            ("Aplicação", "Nenhuma"),
            ("Modo", "Monitoramento"),
            ("FPS", "---"),
        ]

        for name, value in statuses:

            row = QHBoxLayout()

            name_label = QLabel(name)

            value_label = QLabel(value)

            value_label.setObjectName(
                "status_value"
            )

            row.addWidget(name_label)
            row.addStretch()
            row.addWidget(value_label)

            layout.addLayout(row)

            self.status_labels[name] = value_label

        layout.addStretch()

        return frame

    # =====================================================
    # PAINEL DE EVENTOS
    # =====================================================

    def create_events_panel(self):

        frame = QFrame()
        frame.setObjectName("panel")

        layout = QVBoxLayout(frame)

        title = QLabel(
            "EVENTOS DO SISTEMA"
        )

        title.setObjectName("panel_title")

        self.event_list = QListWidget()

        self.event_list.setObjectName(
            "event_list"
        )

        layout.addWidget(title)
        layout.addWidget(self.event_list)

        return frame

    # =====================================================
    # CONTROLE DA CÂMERA
    # =====================================================

    def start_camera(self):

        self.camera_widget.start_camera()

        self.update_status(
            "Câmera",
            "Inicializando..."
        )

        self.event_bridge.log_event.emit(
            "Solicitada inicialização da câmera."
        )

    def stop_camera(self):

        self.camera_widget.stop_camera()

        self.update_status(
            "Câmera",
            "Desconectada"
        )

        self.update_status(
            "FPS",
            "---"
        )

        self.event_bridge.log_event.emit(
            "Câmera desligada."
        )

    # =====================================================
    # STATUS DA CÂMERA
    # =====================================================

    def update_camera_status(self, status):

        if status == "Conectada":

            self.update_status(
                "Câmera",
                "Conectada"
            )

        elif status == "Desconectada":

            self.update_status(
                "Câmera",
                "Desconectada"
            )

            self.update_status(
                "FPS",
                "---"
            )

        elif status == "Erro ao conectar":

            self.update_status(
                "Câmera",
                "Erro"
            )

        self.event_bridge.log_event.emit(
            f"Status da câmera: {status}"
        )

    # =====================================================
    # FPS
    # =====================================================

    def update_fps(self, fps):

        self.update_status(
            "FPS",
            fps
        )

    def closeEvent(self, event):
        try:
            self.camera_widget.stop_camera()
        except Exception:
            pass

        for worker in (self.voice_worker, self.command_worker):
            if worker is not None and worker.isRunning():
                worker.wait(3000)

        event.accept()
