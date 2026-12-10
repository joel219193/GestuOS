from PySide6.QtCore import QObject, Signal


class ApplicationManager(QObject):

    application_selected = Signal(str)
    selection_requested = Signal()
    log_event = Signal(str)
    status_changed = Signal(str, str)

    def __init__(self):
        super().__init__()

        self.applications = {
            "email": "E-mail",
            "navegador": "Navegador",
            "word": "Word",
            "powerpoint": "PowerPoint",
        }

        self.current_application = None
        self.selection_mode = False

    # =====================================================
    # SOLICITAÇÃO DE SELEÇÃO
    # =====================================================

    def request_selection(self):

        self.selection_mode = True

        self.selection_requested.emit()

        self.status_changed.emit(
            "Modo",
            "Selecionando aplicação"
        )

        self.log_event.emit(
            "Aguardando seleção de aplicação."
        )

    # =====================================================
    # SELEÇÃO DE APLICAÇÃO
    # =====================================================

    def select_application(self, application_name):

        if not self.selection_mode:

            self.log_event.emit(
                "Seleção de aplicação não solicitada."
            )

            return False

        normalized_name = (
            application_name.strip().lower()
        )

        if normalized_name not in self.applications:

            self.log_event.emit(
                f"Aplicação não reconhecida: {application_name}"
            )

            return False

        selected = self.applications[normalized_name]

        self.current_application = selected
        self.selection_mode = False

        self.application_selected.emit(selected)

        self.status_changed.emit(
            "Aplicação",
            selected
        )

        self.status_changed.emit(
            "Modo",
            "Controle de aplicação"
        )

        self.log_event.emit(
            f"Aplicação selecionada: {selected}"
        )

        return True

    # =====================================================
    # CANCELAMENTO
    # =====================================================

    def cancel_selection(self):

        if not self.selection_mode:
            return

        self.selection_mode = False

        self.status_changed.emit(
            "Modo",
            "Monitoramento"
        )

        self.log_event.emit(
            "Seleção de aplicação cancelada."
        )

    # =====================================================
    # CONSULTAS
    # =====================================================

    def get_current_application(self):

        return self.current_application

    def is_selection_active(self):

        return self.selection_mode

    def get_supported_applications(self):

        return list(
            self.applications.values()
        )