from datetime import datetime


class CommandManager:
    """
    Converte eventos de gestos estabilizados em identificadores de comandos.

    Este módulo não executa ações no computador. Ele apenas identifica qual
    comando corresponde ao gesto no contexto atual e devolve essa informação
    para a aplicação responsável pela execução.

    Contextos podem representar, por exemplo:
        global
        email
        browser
        text_editor
        powerpoint
    """

    VALID_GESTURES = {
        "OPEN_HAND",
        "CLOSED_FIST",
        "THUMBS_UP",
        "NUMBER_1",
        "PINCH_INDEX",
        "PINCH_MIDDLE",
        "PINCH_RING",
        "PINCH_PINKY"
    }

    def __init__(self, default_context="global"):
        self.default_context = default_context
        self.current_context = default_context
        self.commands = {}

        print("CommandManager inicializado.")

    def register_command(self, context, gesture, command):
        """
        Registra a associação entre um gesto e um comando em determinado
        contexto.

        Exemplo:
            register_command("browser", "PINCH_INDEX", "CLICK")
        """
        if gesture not in self.VALID_GESTURES:
            raise ValueError(
                f"Gesto não suportado pelo GestuOS: {gesture}"
            )

        if not isinstance(context, str) or not context.strip():
            raise ValueError("O contexto deve ser uma string não vazia.")

        if not isinstance(command, str) or not command.strip():
            raise ValueError("O comando deve ser uma string não vazia.")

        context = context.strip()
        self.commands.setdefault(context, {})
        self.commands[context][gesture] = command.strip()

    def register_commands(self, context, mappings):
        """
        Registra vários comandos de uma vez.

        Exemplo:
            register_commands("browser", {
                "OPEN_HAND": "CONFIRM",
                "CLOSED_FIST": "BACK"
            })
        """
        if not isinstance(mappings, dict):
            raise TypeError("mappings deve ser um dicionário.")

        for gesture, command in mappings.items():
            self.register_command(context, gesture, command)

    def set_context(self, context):
        """Define qual aplicação/contexto receberá os próximos eventos."""
        if not isinstance(context, str) or not context.strip():
            raise ValueError("O contexto deve ser uma string não vazia.")

        self.current_context = context.strip()
        return self.current_context

    def get_context(self):
        """Retorna o contexto atualmente selecionado."""
        return self.current_context

    def process_event(self, gesture):
        """
        Recebe um gesto já estabilizado e retorna o comando associado.

        A busca ocorre primeiro no contexto atual e depois no contexto
        global. Se não houver associação, retorna command=None.
        """
        if gesture is None:
            return None

        if gesture not in self.VALID_GESTURES:
            raise ValueError(
                f"Evento de gesto inválido ou não suportado: {gesture}"
            )

        context_commands = self.commands.get(
            self.current_context, {}
        )

        command = context_commands.get(gesture)
        command_context = self.current_context

        # Comandos globais funcionam como fallback para qualquer aplicação.
        if command is None and self.current_context != self.default_context:
            global_commands = self.commands.get(
                self.default_context, {}
            )
            command = global_commands.get(gesture)

            if command is not None:
                command_context = self.default_context

        return {
            "timestamp": datetime.now().isoformat(timespec="milliseconds"),
            "context": self.current_context,
            "gesture": gesture,
            "command": command,
            "command_context": command_context if command else None,
            "recognized": command is not None
        }

    def get_registered_commands(self, context=None):
        """
        Retorna uma cópia dos comandos cadastrados.
        Se context não for informado, retorna todos os contextos.
        """
        if context is not None:
            return dict(self.commands.get(context, {}))

        return {
            name: dict(mappings)
            for name, mappings in self.commands.items()
        }

    def clear_context(self, context):
        """Remove os comandos cadastrados em um contexto."""
        self.commands.pop(context, None)

    def reset_context(self):
        """Retorna ao contexto padrão."""
        self.current_context = self.default_context
        return self.current_context
