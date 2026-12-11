from PySide6.QtCore import QObject, Signal


class EventBridge(QObject):

    # Atualização da Central de Interação
    interaction_event = Signal(str, str, str)

    # Registro de eventos
    log_event = Signal(str)

    # Atualização de indicadores
    status_event = Signal(str, str)