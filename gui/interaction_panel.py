from PySide6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
)
from PySide6.QtCore import Qt, Signal


class InteractionPanel(QFrame):

    # Evento solicitado pelos controles de teste
    interaction_requested = Signal(str, str, str)
    log_requested = Signal(str)

    def __init__(self):
        super().__init__()

        self.setObjectName("interaction_panel")

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(12)

        title = QLabel("CENTRAL DE INTERAÇÃO")
        title.setObjectName("interaction_title")

        self.state_label = QLabel("● GESTUOS ATIVO")
        self.state_label.setObjectName("interaction_state")

        self.instruction_label = QLabel(
            "Utilize os gestos para interagir com o sistema."
        )
        self.instruction_label.setObjectName("interaction_instruction")
        self.instruction_label.setWordWrap(True)
        self.instruction_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.command_label = QLabel("Último comando: ---")
        self.command_label.setObjectName("interaction_command")
        self.command_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        # CONTROLES TEMPORÁRIOS DE TESTE
        test_layout = QHBoxLayout()

        test_states = [
            ("Ativo", self.show_active),
            ("Ouvindo", self.show_listening),
            ("Selecionando", self.show_selection),
            ("Navegador", self.show_browser),
            ("E-mail", self.show_email),
            ("Concluído", self.show_success),
        ]

        for text, callback in test_states:
            button = QPushButton(text)
            button.setObjectName("test_button")
            button.clicked.connect(callback)
            test_layout.addWidget(button)

        layout.addWidget(title)
        layout.addWidget(self.state_label)
        layout.addWidget(self.instruction_label)
        layout.addWidget(self.command_label)
        layout.addLayout(test_layout)

    def update_message(self, state, instruction, command="---"):
        self.state_label.setText(f"● {state}")
        self.instruction_label.setText(instruction)
        self.command_label.setText(f"Último comando: {command}")

    def request_interaction(self, state, instruction, command):
        self.interaction_requested.emit(
            state, instruction, command
        )

    # ESTADOS DE TESTE

    def show_active(self):
        self.request_interaction(
            "GESTUOS ATIVO",
            "Utilize os gestos para interagir com o sistema.",
            "---"
        )
        self.log_requested.emit("Sistema em modo de monitoramento.")

    def show_listening(self):
        self.request_interaction(
            "OUVINDO COMANDO",
            "Estou ouvindo. Diga seu comando.",
            "---"
        )
        self.log_requested.emit("Reconhecimento de voz ativado.")

    def show_selection(self):
        self.request_interaction(
            "SELEÇÃO DE APLICATIVO",
            "Diga o nome da aplicação que deseja controlar.",
            "---"
        )
        self.log_requested.emit("Aguardando seleção da aplicação.")

    def show_browser(self):
        self.request_interaction(
            "NAVEGADOR ATIVO",
            "Diga o endereço ou o nome da página que deseja acessar.",
            "Abrir YouTube"
        )
        self.log_requested.emit("Contexto alterado para Navegador.")

    def show_email(self):
        self.request_interaction(
            "COMPOSIÇÃO DE E-MAIL",
            "Diga o endereço de e-mail do destinatário.",
            "destinatário@example.com"
        )
        self.log_requested.emit("Iniciada composição de e-mail.")

    def show_success(self):
        self.request_interaction(
            "COMANDO EXECUTADO",
            "Operação realizada com sucesso!",
            "Operação concluída"
        )
        self.log_requested.emit("Operação concluída com sucesso.")