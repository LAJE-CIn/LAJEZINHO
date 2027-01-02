"""Painéis para os membros escolherem áreas (!cargos) e projetos (!projetos)."""
import logging

import discord
from discord.ext import commands

from conteudo import CARGOS_AREAS, PROJETOS

log = logging.getLogger("lajezinho.cargos")
TITULO_AREAS = "🎮 Escolha sua Área na Liga Acadêmica de Jogos!"


def sem_variante(emoji: str) -> str:
    return emoji.replace("\ufe0f", "")  # ✍️ e ✍ são o mesmo emoji


AREA_POR_EMOJI = {sem_variante(emoji): cargo for emoji, (cargo, _) in CARGOS_AREAS.items()}


def achar_cargo(guild: discord.Guild, ref: str) -> discord.Role | None:
    """Procura um cargo pelo nome ou pelo ID."""
    return discord.utils.find(lambda c: ref and ref.lower() in (c.name.lower(), str(c.id)), guild.roles)


async def obter_cargo(guild: discord.Guild, nome: str, cor: discord.Color) -> discord.Role:
    """Devolve o cargo, criando se ainda não existir."""
    return achar_cargo(guild, nome) or await guild.create_role(
        name=nome, color=cor, mentionable=True, reason="Cargo criado pelo bot da Liga"
    )


class MenuProjetos(discord.ui.Select):
    def __init__(self):
        super().__init__(
            placeholder="Selecione os seus projetos aqui...",
            min_values=0,
            max_values=len(PROJETOS),
            options=[discord.SelectOption(label=p, description=f"Equipe do projeto {p}"[:100]) for p in PROJETOS],
            custom_id="liga_projetos_select_menu",  # não mude: os painéis já publicados usam este nome
        )

    async def callback(self, interaction: discord.Interaction):
        # Mexer em cargos pode levar mais que os 3 segundos que o Discord espera
        await interaction.response.defer(ephemeral=True, thinking=True)
        guild, membro = interaction.guild, interaction.user
        try:
            escolhidos = [await obter_cargo(guild, p, discord.Color.teal()) for p in PROJETOS if p in self.values]
            desmarcados = [achar_cargo(guild, p) for p in PROJETOS if p not in self.values]
            novos = [c for c in escolhidos if c not in membro.roles]
            sair = [c for c in desmarcados if c and c in membro.roles]
            if novos:
                await membro.add_roles(*novos, reason="Projeto escolhido no menu")
            if sair:
                await membro.remove_roles(*sair, reason="Projeto desmarcado no menu")
        except discord.Forbidden:
            log.error("Sem permissão para dar cargos de projeto. Use !diagnostico.")
            await interaction.followup.send(
                "❌ Não consegui mudar seus cargos. Avise a diretoria: o bot precisa da permissão "
                "**Gerenciar Cargos** e o cargo dele deve ficar **acima** dos cargos de projetos.",
                ephemeral=True,
            )
            return
        if escolhidos:
            texto = "✅ Você está em: " + ", ".join(f"**{c.name}**" for c in escolhidos)
            texto += ".\n🔓 Os canais desses projetos já estão liberados para você!"
        else:
            texto = "ℹ️ Você não está em nenhum projeto agora."
        if sair:
            texto += "\nVocê saiu de: " + ", ".join(f"**{c.name}**" for c in sair)
            texto += ". Para ficar em vários, marque todos juntos no menu."
        await interaction.followup.send(texto, ephemeral=True)


class PainelProjetos(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(MenuProjetos())


class Cargos(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.paineis: dict[int, bool] = {}  # mensagem -> é painel de áreas?

    async def cog_load(self):
        self.bot.add_view(PainelProjetos())

    async def eh_painel(self, payload: discord.RawReactionActionEvent) -> bool:
        """Só reações no painel do bot dão cargo, não em qualquer mensagem."""
        if payload.message_id not in self.paineis:
            try:
                canal = self.bot.get_channel(payload.channel_id) or await self.bot.fetch_channel(payload.channel_id)
                mensagem = await canal.fetch_message(payload.message_id)
            except (discord.DiscordException, AttributeError):
                return False
            self.paineis[payload.message_id] = (
                mensagem.author.id == self.bot.user.id
                and bool(mensagem.embeds)
                and mensagem.embeds[0].title == TITULO_AREAS
            )
        return self.paineis[payload.message_id]

    async def reagir(self, payload: discord.RawReactionActionEvent, adicionar: bool):
        nome = AREA_POR_EMOJI.get(sem_variante(str(payload.emoji)))
        guild = self.bot.get_guild(payload.guild_id) if payload.guild_id else None
        if not nome or guild is None or payload.user_id == self.bot.user.id:
            return
        if not await self.eh_painel(payload):
            return
        try:
            membro = payload.member or await guild.fetch_member(payload.user_id)
            if adicionar:
                await membro.add_roles(
                    await obter_cargo(guild, nome, discord.Color.blue()), reason="Área escolhida por reação"
                )
            elif cargo := achar_cargo(guild, nome):
                await membro.remove_roles(cargo, reason="Área desmarcada por reação")
        except discord.Forbidden:
            log.error("Sem permissão para mudar o cargo %s. Use !diagnostico.", nome)
        except discord.HTTPException:
            log.exception("Erro ao mudar o cargo %s", nome)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        await self.reagir(payload, True)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        await self.reagir(payload, False)

    async def apagar_comando(self, ctx: commands.Context):
        try:
            await ctx.message.delete()
        except discord.HTTPException:
            pass

    @commands.command(aliases=["painelcargos", "escolhercargos"])
    @commands.has_permissions(administrator=True)
    async def cargos(self, ctx: commands.Context):
        """Publica o painel de áreas por reação (administradores)."""
        areas = "\n\n".join(f"{emoji} **{cargo}** — {texto}" for emoji, (cargo, texto) in CARGOS_AREAS.items())
        embed = discord.Embed(
            title=TITULO_AREAS,
            description=(
                "Seja muito bem-vindo(a) à **Liga Acadêmica de Jogos Eletrônicos**!\n\n"
                "**Clique no emoji da sua área para receber o cargo:**\n\n"
                f"{areas}\n\n"
                "*Você pode escolher mais de uma. Para sair, é só remover a reação.*"
            ),
            color=discord.Color.blurple(),
        )
        painel = await ctx.send(embed=embed)
        for emoji in CARGOS_AREAS:
            await painel.add_reaction(emoji)
        await self.apagar_comando(ctx)

    @commands.command(aliases=["painelprojetos", "escolherprojetos"])
    @commands.has_permissions(administrator=True)
    async def projetos(self, ctx: commands.Context):
        """Publica o menu de projetos (administradores)."""
        embed = discord.Embed(
            title="🚀 Central de Projetos — Liga Acadêmica de Jogos",
            description=(
                "Abra o **menu abaixo** e marque **todos** os projetos de que você faz parte "
                "para liberar os canais da sua equipe:\n\n"
                + "\n".join(f"• **{p}**" for p in PROJETOS)
                + "\n\n*Você pode mudar sua seleção quando quiser.*"
            ),
            color=discord.Color.green(),
        )
        await ctx.send(embed=embed, view=PainelProjetos())
        await self.apagar_comando(ctx)
