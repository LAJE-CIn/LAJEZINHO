"""Ligação com o LAJE RH (somente leitura): agenda, vagas e vitrine.

O bot entra com uma conta própria, de membro comum, e pede ao banco só os campos
que mostra. Assim, e-mails e dados pessoais nunca chegam até aqui.
"""
import logging
import time
from datetime import datetime, timedelta

import aiohttp
import discord
from discord.ext import commands

import config

log = logging.getLogger("lajezinho.lajerh")

SITE = "https://lajerh.onrender.com/"
LOGIN = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
BANCO = (
    "https://firestore.googleapis.com/v1/projects/gen-lang-client-0083667359"
    "/databases/ai-studio-c7ee8b41-8fd4-4036-af2a-f7dd4640756a/documents"
)
CAMPOS = {
    "events": ("title", "description", "duration", "date"),
    "openings": ("role", "projectName", "description", "acceptsBeginners", "status", "openedAt"),
    "showcase": ("name", "genre", "engine", "pitch", "itchUrl", "buildUrl", "updatedAt"),
}
ORDEM = {"events": "date", "openings": "openedAt", "showcase": "updatedAt"}  # mais recentes primeiro
SEGUNDOS_CACHE = 300
MAX_ITENS = 8

_token = {"valor": "", "expira": 0.0}
_cache: dict[str, tuple[float, list[dict]]] = {}


class Indisponivel(Exception):
    """O LAJE RH não respondeu ou recusou o acesso."""


def ativo() -> bool:
    return all((config.LAJERH_CHAVE, config.LAJERH_EMAIL, config.LAJERH_SENHA))


def _valor(campo: dict):
    tipo, valor = next(iter(campo.items()))
    return int(valor) if tipo == "integerValue" else valor


async def _entrar(sessao: aiohttp.ClientSession) -> str:
    if time.time() < _token["expira"]:
        return _token["valor"]
    corpo = {"email": config.LAJERH_EMAIL, "password": config.LAJERH_SENHA, "returnSecureToken": True}
    async with sessao.post(LOGIN, headers={"X-Goog-Api-Key": config.LAJERH_CHAVE}, json=corpo) as r:
        dados = await r.json()
        if r.status != 200:
            raise Indisponivel(f"login recusado: {dados.get('error', {}).get('message', r.status)}")
    _token.update(valor=dados["idToken"], expira=time.time() + int(dados["expiresIn"]) - 60)
    return _token["valor"]


async def listar(colecao: str) -> list[dict]:
    """Lê uma coleção do LAJE RH, guardando o resultado por alguns minutos."""
    guardado = _cache.get(colecao)
    if guardado and time.monotonic() - guardado[0] < SEGUNDOS_CACHE:
        return guardado[1]
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as sessao:
            cabecalho = {"Authorization": f"Bearer {await _entrar(sessao)}"}
            # O banco recusa a listagem simples (GET) desta conta, mas aceita consultas
            consulta = {
                "from": [{"collectionId": colecao}],
                "select": {"fields": [{"fieldPath": c} for c in CAMPOS[colecao]]},
                "orderBy": [{"field": {"fieldPath": ORDEM[colecao]}, "direction": "DESCENDING"}],
                "limit": 300,
            }
            async with sessao.post(f"{BANCO}:runQuery", json={"structuredQuery": consulta}, headers=cabecalho) as r:
                if r.status != 200:
                    raise Indisponivel(f"{colecao}: o banco respondeu {r.status}")
                resposta = await r.json()
            itens = [
                {nome: _valor(v) for nome, v in linha["document"].get("fields", {}).items()}
                for linha in resposta
                if "document" in linha
            ]
    except (aiohttp.ClientError, TimeoutError, ValueError, KeyError) as erro:
        raise Indisponivel(repr(erro)) from erro
    _cache[colecao] = (time.monotonic(), itens)
    return itens


async def proximos_eventos() -> list[dict]:
    limite = discord.utils.utcnow() - timedelta(hours=1)  # mantém o que acabou de começar
    eventos = []
    for e in await listar("events"):
        try:
            quando = datetime.fromisoformat(e["date"])
        except (KeyError, TypeError, ValueError):
            continue
        quando = quando.astimezone() if quando.tzinfo is None else quando
        if quando >= limite:
            eventos.append({**e, "quando": quando})
    return sorted(eventos, key=lambda e: e["quando"])[:MAX_ITENS]


async def vagas_abertas() -> list[dict]:
    abertas = [v for v in await listar("openings") if v.get("status") == "aberta"]
    return sorted(abertas, key=lambda v: v.get("openedAt") or 0, reverse=True)[:MAX_ITENS]


async def resumo_para_ia() -> str:
    """Agenda e vagas em texto curto, para a IA responder com dados atuais."""
    if not ativo():
        return ""
    try:
        eventos, vagas = await proximos_eventos(), await vagas_abertas()
    except Indisponivel as erro:
        log.warning("Sem dados do LAJE RH para a IA: %s", erro)
        return ""
    linhas = ["## Próximos eventos (horário de Brasília)"]
    linhas += [
        f"- {e.get('title', '')[:100]}: {e['quando'].astimezone(config.BRASILIA):%d/%m/%Y às %H:%M}" for e in eventos
    ] or ["- nenhum marcado"]
    linhas.append("## Vagas abertas em projetos")
    linhas += [f"- {v.get('role', '')[:100]} em {v.get('projectName', '')[:100]}" for v in vagas] or ["- nenhuma"]
    return "\n".join(linhas)


def cortar(texto, limite: int) -> str:
    texto = str(texto or "")
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


class LajeRH(commands.Cog):
    async def publicar(self, ctx: commands.Context, titulo: str, aba: str, buscar, vazio: str):
        """Busca os dados e mostra um cartão com um campo por item."""
        if not ativo():
            await ctx.send(f"⚠️ A ligação com o LAJE RH ainda não foi configurada. Veja no site: <{SITE}#{aba}>")
            return
        try:
            async with ctx.typing():
                campos = await buscar()
        except Indisponivel as erro:
            log.error("LAJE RH indisponível: %s", erro)
            await ctx.send(f"🔌 Não consegui ler o LAJE RH agora. Veja no site: <{SITE}#{aba}>")
            return
        embed = discord.Embed(
            title=titulo, url=f"{SITE}#{aba}", description=None if campos else vazio, color=discord.Color.blurple()
        )
        for nome, texto in campos:
            embed.add_field(name=cortar(nome, 200) or "Sem título", value=cortar(texto, 500) or "—", inline=False)
        embed.set_footer(text="Dados do LAJE RH")
        await ctx.send(embed=embed)

    @commands.command(aliases=["eventos", "calendario"])
    async def agenda(self, ctx: commands.Context):
        """Mostra os próximos eventos do LAJE RH."""

        async def buscar():
            return [
                (
                    e.get("title"),
                    f"<t:{int(e['quando'].timestamp())}:F> (<t:{int(e['quando'].timestamp())}:R>)"
                    f" · {cortar(e.get('duration'), 50)}\n{cortar(e.get('description'), 250)}",
                )
                for e in await proximos_eventos()
            ]

        await self.publicar(ctx, "📅 Próximos eventos", "calendar", buscar, "Nenhum evento marcado por enquanto.")

    @commands.command()
    async def vagas(self, ctx: commands.Context):
        """Mostra as vagas abertas nos projetos."""

        async def buscar():
            return [
                (
                    f"{cortar(v.get('role'), 90)} · {cortar(v.get('projectName'), 90)}",
                    ("🌱 Aceita iniciantes\n" if v.get("acceptsBeginners") is True else "")
                    + cortar(v.get("description"), 300),
                )
                for v in await vagas_abertas()
            ]

        await self.publicar(ctx, "🙋 Vagas abertas", "projects", buscar, "Nenhuma vaga aberta no momento.")

    @commands.command()
    async def vitrine(self, ctx: commands.Context):
        """Mostra os jogos publicados na vitrine da Liga."""

        async def buscar():
            jogos = sorted(await listar("showcase"), key=lambda j: j.get("updatedAt") or 0, reverse=True)
            campos = []
            for j in jogos[:MAX_ITENS]:
                link = next((u for u in (j.get("itchUrl"), j.get("buildUrl")) if str(u).startswith("https://")), "")
                detalhes = " · ".join(d for d in (j.get("genre"), j.get("engine")) if d)
                partes = [cortar(detalhes, 100), cortar(j.get("pitch"), 250), f"[Jogar]({link})" if 0 < len(link) < 130 else ""]
                campos.append((j.get("name"), "\n".join(p for p in partes if p)))
            return campos

        await self.publicar(ctx, "🕹️ Vitrine da LAJE", "vitrine", buscar, "Nenhum jogo na vitrine ainda.")
