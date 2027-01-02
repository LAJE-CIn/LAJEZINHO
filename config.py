"""Lê as configurações do arquivo .env."""
import os
from datetime import timedelta, timezone

from dotenv import load_dotenv

from conteudo import AREAS

load_dotenv()

BRASILIA = timezone(timedelta(hours=-3))


def _ref(nome: str) -> str:
    """Nome ou ID de um cargo ou canal, como está no Discord."""
    return (os.getenv(nome) or "").strip().lstrip("@#")


DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
CANAL_SUPORTE = (os.getenv("CANAL_SUPORTE") or "suporte").lower()  # nome ou ID
CANAL_RANKING = _ref("CANAL_RANKING")
PORT = int(os.getenv("PORT") or 8080)

# CARGO_MENTORES é a equipe: é avisada e pode fechar qualquer ticket.
# Os cargos por área (CARGO_ARTE, CARGO_AUDIO...) são só avisados.
CARGO_MENTORES = _ref("CARGO_MENTORES")
CARGOS_AREA = {chave: _ref(f"CARGO_{chave.upper()}") for chave in AREAS}
CARGOS = sorted({c for c in (CARGO_MENTORES, *CARGOS_AREA.values()) if c})

# Qualquer serviço compatível com a API da OpenAI (Groq, OpenRouter, Ollama...)
IA_CHAVE = os.getenv("IA_CHAVE")
IA_URL = (os.getenv("IA_URL") or "https://api.groq.com/openai/v1").rstrip("/")
IA_MODELO = os.getenv("IA_MODELO") or "openai/gpt-oss-120b"
IA_MODELO_IMAGEM = os.getenv("IA_MODELO_IMAGEM") or "qwen/qwen3.8-27b"
IA_ATIVA = bool(IA_CHAVE or os.getenv("IA_URL"))

# Conta do bot no LAJE RH (membro comum, nunca administrador)
LAJERH_CHAVE = os.getenv("LAJERH_CHAVE")
LAJERH_EMAIL = os.getenv("LAJERH_EMAIL")
LAJERH_SENHA = os.getenv("LAJERH_SENHA")
