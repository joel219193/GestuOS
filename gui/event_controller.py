from PySide6.QtCore import QObject, Signal


class EventController(QObject):

    gesture_event = Signal(str)
    log_event = Signal(str)
    interaction_event = Signal(str, str, str)

    def __init__(self, application_manager):
        super().__init__()

        self.application_manager = application_manager
        self.system_active = True

    # =====================================================
    # PROCESSAMENTO DE EVENTOS
    # =====================================================

    def process_event(self, event):

        if not event or not self.system_active:
            return

        gesture = event.strip().upper()

        self.log_event.emit(
            f"Evento recebido: {gesture}"
        )

        self.gesture_event.emit(gesture)

        self._route_gesture(gesture)

    # =====================================================
    # ROTEAMENTO DOS GESTOS
    # =====================================================

    def _route_gesture(self, gesture):

        if gesture == "CLOSED_FIST":

            self.application_manager.request_selection()

            self.interaction_event.emit(
                "Selecionando",
                "Seleção de aplicação",
                "Diga o nome da aplicação desejada."
            )

        elif gesture == "THUMBS_DOWN":

            self.interaction_event.emit(
                "Ouvindo",
                "Modo de comando de voz",
                "Aguardando comando de voz."
            )

            self.log_event.emit(
                "Modo de comando de voz solicitado."
            )

        elif gesture == "OPEN_HAND":

            self.interaction_event.emit(
                "Ativo",
                "Sistema pronto",
                "Gestos detectados. Aguardando interação."
            )

        elif gesture == "NUMBER_1":

            self.log_event.emit(
                "NUMBER_1 reconhecido."
            )

        else:

            self.log_event.emit(
                f"Gesto sem ação configurada: {gesture}"
            )

    # =====================================================
    # CONTROLE DO SISTEMA
    # =====================================================

    def set_system_active(self, active):

        self.system_active = active

        if active:
            self.log_event.emit(
                "Sistema de interação ativado."
            )
        else:
            self.log_event.emit(
                "Sistema de interação suspenso."
            )