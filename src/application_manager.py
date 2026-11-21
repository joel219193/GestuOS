import os
import re
import sys
import time
import webbrowser
import unicodedata
import subprocess
import ctypes
from ctypes import wintypes


class ApplicationManager:
    """
    Gerencia a aplicação lógica ativa e inicia os programas selecionados.

    No Windows, tenta posicionar a janela do programa no monitor secundário
    e maximizá-la. Se não houver monitor secundário, mantém a janela no
    monitor principal.
    """

    APPLICATIONS = {
        "email": {
            "name": "E-mail",
            "aliases": ("email", "e-mail", "correio")
        },
        "browser": {
            "name": "Navegador",
            "aliases": ("navegador", "internet", "browser", "chrome")
        },
        "text_editor": {
            "name": "Word",
            "aliases": ("word", "editor de texto", "documento")
        },
        "powerpoint": {
            "name": "PowerPoint",
            "aliases": ("powerpoint", "power point", "apresentacao", "slides")
        }
    }

    WINDOW_PROCESS_NAMES = {
        "browser": {
            "chrome.exe", "msedge.exe", "firefox.exe",
            "brave.exe", "opera.exe", "vivaldi.exe"
        },
        "email": {
            "outlook.exe", "olk.exe", "thunderbird.exe",
            "HxOutlook.exe".lower(), "mail.exe"
        },
        "text_editor": {"winword.exe"},
        "powerpoint": {"powerpnt.exe"}
    }

    def __init__(self, initial_application=None):
        self.active_application = initial_application
        print("ApplicationManager inicializado.")

    @staticmethod
    def _normalize(text):
        text = text.lower().strip()
        text = unicodedata.normalize("NFD", text)
        text = "".join(
            c for c in text
            if unicodedata.category(c) != "Mn"
        )
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return " ".join(text.split())

    def activate(self, application_id):
        if application_id not in self.APPLICATIONS:
            return {
                "success": False,
                "application": None,
                "context": None,
                "message": f"Aplicação não cadastrada: {application_id}"
            }

        self.active_application = application_id
        app = self.APPLICATIONS[application_id]

        return {
            "success": True,
            "application": app["name"],
            "application_id": application_id,
            "context": application_id,
            "message": f"{app['name']} selecionado."
        }

    def activate_from_voice(self, spoken_text):
        if not spoken_text:
            return {
                "success": False,
                "application": None,
                "context": None,
                "message": "Nenhum comando de voz recebido."
            }

        text = self._normalize(spoken_text)

        filler_phrases = (
            "por favor", "quero abrir", "abrir", "iniciar",
            "executar", "trocar para", "ir para", "acessar"
        )

        for phrase in filler_phrases:
            text = text.replace(phrase, " ")

        text = " ".join(text.split())

        for app_id, app in self.APPLICATIONS.items():
            for alias in app["aliases"]:
                if self._normalize(alias) in text:
                    return self.activate(app_id)

        return {
            "success": False,
            "application": None,
            "context": None,
            "message": f"Não identifiquei uma aplicação em: {spoken_text}"
        }

    def launch_active_application(self):
        """Abre a aplicação ativa e tenta movê-la para o monitor secundário."""
        if self.active_application is None:
            return {
                "success": False,
                "message": "Nenhuma aplicação foi selecionada."
            }

        app_id = self.active_application

        try:
            if app_id == "browser":
                opened = webbrowser.open_new_tab("https://www.google.com")
                if not opened:
                    raise RuntimeError(
                        "O Windows não conseguiu abrir o navegador padrão."
                    )
                message = "Navegador aberto."

            elif app_id == "email":
                if sys.platform == "win32":
                    os.startfile("mailto:")
                else:
                    webbrowser.open("mailto:")
                message = "Aplicativo de e-mail solicitado."

            elif app_id == "text_editor":
                self._launch_office("winword", "/w")
                message = "Abertura do Microsoft Word solicitada."

            elif app_id == "powerpoint":
                self._launch_office("powerpnt")
                message = "Abertura do Microsoft PowerPoint solicitada."

            else:
                raise ValueError(
                    f"Aplicação sem inicialização configurada: {app_id}"
                )

            if sys.platform == "win32":
                moved = self._move_application_to_secondary_monitor(app_id)
                if moved:
                    message += " Janela posicionada e maximizada no monitor secundário."
                else:
                    message += (
                        " Não localizei a janela para reposicioná-la; "
                        "ela pode permanecer no monitor atual."
                    )

            return {"success": True, "message": message}

        except Exception as error:
            return {
                "success": False,
                "message": (
                    f"Não foi possível abrir "
                    f"{self.get_active_application()}: {error}"
                )
            }

    @staticmethod
    def _launch_office(executable, *arguments):
        """Inicia um aplicativo do Office com argumentos opcionais.

        O parâmetro /w do Word solicita uma nova instância com documento
        em branco, evitando a tela inicial de seleção de modelos.
        """
        command = [executable, *arguments]
        if sys.platform == "win32":
            subprocess.Popen(
                ["cmd", "/c", "start", "", *command],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
        else:
            subprocess.Popen(command)

    def _move_application_to_secondary_monitor(self, app_id, timeout=12):
        """
        Localiza a janela pelo processo e a move para o monitor secundário.
        Usa somente APIs nativas do Windows, sem dependências adicionais.
        """
        if sys.platform != "win32":
            return False

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        MONITORINFOF_PRIMARY = 1
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        SWP_SHOWWINDOW = 0x0040
        SW_MAXIMIZE = 3

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", wintypes.LONG),
                ("top", wintypes.LONG),
                ("right", wintypes.LONG),
                ("bottom", wintypes.LONG)
            ]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", RECT),
                ("rcWork", RECT),
                ("dwFlags", wintypes.DWORD)
            ]

        secondary_rect = {"value": None}

        monitor_enum_type = ctypes.WINFUNCTYPE(
            wintypes.BOOL,
            wintypes.HMONITOR,
            wintypes.HDC,
            ctypes.POINTER(RECT),
            wintypes.LPARAM
        )

        def monitor_callback(hmonitor, hdc, rect_ptr, data):
            info = MONITORINFO()
            info.cbSize = ctypes.sizeof(MONITORINFO)

            if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
                if not (info.dwFlags & MONITORINFOF_PRIMARY):
                    secondary_rect["value"] = (
                        info.rcMonitor.left,
                        info.rcMonitor.top,
                        info.rcMonitor.right,
                        info.rcMonitor.bottom
                    )
                    return False

            return True

        callback = monitor_enum_type(monitor_callback)
        user32.EnumDisplayMonitors(None, None, callback, 0)

        # Sem monitor secundário: não altera a posição da janela.
        if secondary_rect["value"] is None:
            return False

        target_names = self.WINDOW_PROCESS_NAMES.get(app_id, set())
        if not target_names:
            return False

        def get_process_name(hwnd):
            process_id = wintypes.DWORD()
            user32.GetWindowThreadProcessId(
                hwnd, ctypes.byref(process_id)
            )

            if not process_id.value:
                return ""

            process_handle = kernel32.OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION,
                False,
                process_id.value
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

        found_window = {"hwnd": None}

        enum_windows_type = ctypes.WINFUNCTYPE(
            wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
        )

        def window_callback(hwnd, data):
            if not user32.IsWindowVisible(hwnd):
                return True

            if get_process_name(hwnd) in target_names:
                found_window["hwnd"] = hwnd
                return False

            return True

        enum_callback = enum_windows_type(window_callback)

        deadline = time.time() + timeout
        while time.time() < deadline:
            found_window["hwnd"] = None
            user32.EnumWindows(enum_callback, 0)

            if found_window["hwnd"]:
                break

            time.sleep(0.4)

        hwnd = found_window["hwnd"]
        if not hwnd:
            return False

        left, top, right, bottom = secondary_rect["value"]
        width = right - left
        height = bottom - top

        # Restaura antes de mover; em seguida maximiza na nova tela.
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetWindowPos(
            hwnd,
            None,
            left,
            top,
            width,
            height,
            SWP_SHOWWINDOW
        )
        user32.ShowWindow(hwnd, SW_MAXIMIZE)
        user32.SetForegroundWindow(hwnd)

        return True

    def get_active_application(self):
        if self.active_application is None:
            return None

        return self.APPLICATIONS[self.active_application]["name"]

    def get_active_application_id(self):
        return self.active_application

    def close_active_application(self):
        self.active_application = None
