import os
import re
import smtplib
import unicodedata
from email.message import EmailMessage
from email.utils import parseaddr


class EmailController:
    """Envio de e-mails via Gmail SMTP usando credenciais locais em .env."""

    def __init__(self, env_path=None):
        self.env_path = env_path or os.path.join(os.getcwd(), ".env")
        self._load_env_file()
        self.sender = os.getenv("GESTUOS_EMAIL_USER", "").strip()
        self.app_password = os.getenv("GESTUOS_EMAIL_APP_PASSWORD", "").replace(" ", "").strip()

    def _load_env_file(self):
        if not os.path.isfile(self.env_path):
            return
        try:
            with open(self.env_path, "r", encoding="utf-8") as env_file:
                for raw_line in env_file:
                    line = raw_line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = value
        except OSError as error:
            print(f"Não foi possível ler o arquivo .env: {error}")

    @staticmethod
    def normalize_recipient(spoken_text):
        """Converte um endereço ditado em voz para o formato de e-mail."""
        if not spoken_text:
            return ""

        text = spoken_text.lower().strip()

        # Remove acentos para reconhecer igualmente "hífen", "sublinhado" etc.
        text = unicodedata.normalize("NFD", text)
        text = "".join(
            character for character in text
            if unicodedata.category(character) != "Mn"
        )

        # Substitui palavras ditadas por seus respectivos símbolos.
        # As bordas de palavra evitam substituir trechos dentro de outras palavras.
        spoken_symbols = {
            r"\barroba\b": "@",
            r"\bponto\b": ".",
            r"\bunderline\b": "_",
            r"\bsublinhado\b": "_",
            r"\btraco\b": "-",
            r"\bhifen\b": "-",
            r"\bmenos\b": "-",
            r"\bmais\b": "+",
        }

        for spoken, symbol in spoken_symbols.items():
            text = re.sub(spoken, symbol, text)

        # Remove espaços introduzidos pelo reconhecimento entre partes do endereço.
        text = re.sub(r"\s+", "", text)

        # Limpa pontuação acidental nas extremidades, sem alterar símbolos internos.
        return text.strip(".,;:")

    @staticmethod
    def _valid_email(address):
        parsed_name, parsed_address = parseaddr(address or "")
        return bool(
            parsed_address == address
            and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", address or "")
        )

    def send_email(self, recipient, subject, body):
        if not self.sender or not self.app_password:
            return {
                "success": False,
                "message": (
                    "Credenciais não configuradas. Verifique GESTUOS_EMAIL_USER "
                    "e GESTUOS_EMAIL_APP_PASSWORD no arquivo .env."
                ),
            }
        if not self._valid_email(recipient):
            return {"success": False, "message": f"Endereço de e-mail inválido: {recipient}"}
        if not subject or not subject.strip():
            return {"success": False, "message": "O assunto não pode ficar vazio."}
        if not body or not body.strip():
            return {"success": False, "message": "A mensagem não pode ficar vazia."}

        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = recipient
        message["Subject"] = subject.strip()
        message.set_content(body.strip())

        try:
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.sender, self.app_password)
                server.send_message(message)
            return {"success": True, "message": f"E-mail enviado com sucesso para {recipient}."}
        except smtplib.SMTPAuthenticationError:
            return {
                "success": False,
                "message": "Falha de autenticação no Gmail. Confira a conta e a senha de aplicativo no .env.",
            }
        except (smtplib.SMTPException, OSError) as error:
            return {"success": False, "message": f"Não foi possível enviar o e-mail: {error}"}
