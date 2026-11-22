import os
import re
import subprocess
import sys
import unicodedata


class PresentationManager:
    """Localiza e abre apresentações armazenadas na pasta apresentacoes/."""

    SUPPORTED_EXTENSIONS = (".pptx", ".ppt", ".ppsx")

    def __init__(self, project_root=None):
        if project_root is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.presentations_dir = os.path.join(project_root, "apresentacoes")
        os.makedirs(self.presentations_dir, exist_ok=True)

    @staticmethod
    def normalize(text):
        text = unicodedata.normalize("NFD", (text or "").lower())
        text = "".join(c for c in text if unicodedata.category(c) != "Mn")
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return " ".join(text.split())

    def list_presentations(self):
        try:
            files = [
                name for name in os.listdir(self.presentations_dir)
                if name.lower().endswith(self.SUPPORTED_EXTENSIONS)
                and os.path.isfile(os.path.join(self.presentations_dir, name))
            ]
            return sorted(files, key=str.lower)
        except OSError:
            return []

    def open_from_voice(self, spoken_text):
        files = self.list_presentations()
        if not files:
            return {
                "success": False,
                "message": (
                    "A pasta apresentacoes está vazia. Coloque nela os arquivos "
                    "PowerPoint que deseja abrir."
                )
            }

        command = self.normalize(spoken_text)
        for phrase in ("por favor", "quero abrir", "abrir", "apresentacao", "powerpoint", "power point", "arquivo", "slide", "slides"):
            command = command.replace(phrase, " ")
        command = " ".join(command.split())

        if not command:
            names = ", ".join(os.path.splitext(name)[0] for name in files)
            return {
                "success": False,
                "message": f"Diga o nome da apresentação. Arquivos disponíveis: {names}."
            }

        matches = []
        for filename in files:
            title = self.normalize(os.path.splitext(filename)[0])
            if command == title or command in title or title in command:
                matches.append(filename)

        if len(matches) == 0:
            names = ", ".join(os.path.splitext(name)[0] for name in files)
            return {
                "success": False,
                "message": f"Não encontrei '{spoken_text}'. Apresentações disponíveis: {names}."
            }
        if len(matches) > 1:
            names = ", ".join(os.path.splitext(name)[0] for name in matches)
            return {
                "success": False,
                "message": f"Encontrei mais de uma apresentação: {names}. Diga o nome completo."
            }

        path = os.path.abspath(os.path.join(self.presentations_dir, matches[0]))
        try:
            if sys.platform == "win32":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
            return {
                "success": True,
                "message": f"Apresentação '{os.path.basename(path)}' aberta. Use joinha para cima para iniciar o modo de apresentação."
            }
        except Exception as error:
            return {"success": False, "message": f"Não foi possível abrir a apresentação: {error}"}
