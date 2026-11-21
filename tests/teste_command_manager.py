import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.command_manager import CommandManager


def test_comando_no_contexto_atual():
    manager = CommandManager()
    manager.register_command("browser", "PINCH_INDEX", "CLICK")
    manager.set_context("browser")

    result = manager.process_event("PINCH_INDEX")

    assert result["recognized"] is True
    assert result["command"] == "CLICK"
    assert result["context"] == "browser"


def test_fallback_global():
    manager = CommandManager()
    manager.register_command("global", "CLOSED_FIST", "CANCEL")
    manager.set_context("email")

    result = manager.process_event("CLOSED_FIST")

    assert result["recognized"] is True
    assert result["command"] == "CANCEL"
    assert result["command_context"] == "global"


def test_contexto_especifico_tem_prioridade():
    manager = CommandManager()
    manager.register_command("global", "OPEN_HAND", "GLOBAL_CONFIRM")
    manager.register_command("email", "OPEN_HAND", "SEND_CONFIRM")
    manager.set_context("email")

    result = manager.process_event("OPEN_HAND")

    assert result["command"] == "SEND_CONFIRM"
    assert result["command_context"] == "email"


def test_gesto_sem_comando_cadastrado():
    manager = CommandManager()

    result = manager.process_event("NUMBER_1")

    assert result["recognized"] is False
    assert result["command"] is None


def test_evento_none():
    manager = CommandManager()

    assert manager.process_event(None) is None


def test_rejeita_gesto_invalido():
    manager = CommandManager()

    try:
        manager.process_event("NUMBER_5")
    except ValueError:
        pass
    else:
        raise AssertionError("Era esperado ValueError para gesto inválido.")


if __name__ == "__main__":
    test_comando_no_contexto_atual()
    test_fallback_global()
    test_contexto_especifico_tem_prioridade()
    test_gesto_sem_comando_cadastrado()
    test_evento_none()
    test_rejeita_gesto_invalido()

    print("Todos os testes do CommandManager passaram.")
