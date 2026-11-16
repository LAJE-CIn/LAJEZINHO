# ==============================================================================
# BOT DE SUPORTE - LIGA ACADÊMICA DE JOGOS ELETRÔNICOS
# ==============================================================================
# Bot para Discord com integração Google Gemini AI (gemini-1.5-flash)
# Cria Threads automáticas no canal #suporte e realiza primeiro atendimento.
# Hospedagem compatível com Render (Free Web Service) via keep_alive.py
# ==============================================================================

import os
import asyncio
import discord
from discord.ext import commands
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Importa o mini-servidor Flask para manter o bot acordado no Render
from keep_alive import keep_alive

# Carrega variáveis de ambiente do arquivo .env (em desenvolvimento local)
load_dotenv()

# ------------------------------------------------------------------------------
# 1. CONFIGURAÇÃO DAS VARIÁVEIS DE AMBIENTE
# ------------------------------------------------------------------------------
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TARGET_CHANNEL_NAME = os.getenv("CANAL_SUPORTE", "suporte").lower()
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

# Validação defensiva das credenciais
if not DISCORD_TOKEN:
    raise ValueError("ERRO CRÍTICO: A variável de ambiente DISCORD_TOKEN não foi configurada!")

if not GEMINI_API_KEY:
    raise ValueError("ERRO CRÍTICO: A variável de ambiente GEMINI_API_KEY não foi configurada!")

# ------------------------------------------------------------------------------
# 2. CONFIGURAÇÃO DA NOVA SDK DO GEMINI (GOOGLE-GENAI)
# ------------------------------------------------------------------------------
# Inicializa o cliente oficial da nova SDK google-genai (sem FutureWarnings)
ai_client = genai.Client(api_key=GEMINI_API_KEY)

# Instruções de Sistema (Persona) conforme solicitado
SYSTEM_INSTRUCTION = (
    "Você é o assistente virtual de suporte da Liga Acadêmica de Jogos Eletrônicos "
    "(focada em criação de jogos). Realize o primeiro atendimento aos membros no Discord. "
    "Seja amigável, curto. Categorize se o problema é de infraestrutura do servidor, "
    "dúvida técnica (Unity, Godot, código, arte) ou sobre os projetos da liga. "
    "Dê uma dica rápida se souber, mas sempre finalize dizendo que o ticket foi "
    "registrado e a diretoria vai analisar."
)

# ------------------------------------------------------------------------------
# 3. CONFIGURAÇÃO DO BOT DISCORD E REACTION ROLES
# ------------------------------------------------------------------------------
# Requisito obrigatório do discord.py 2.0+: Habilitar Intents
intents = discord.Intents.default()
intents.message_content = True  # OBRIGATÓRIO: Habilitar no Discord Developer Portal
intents.guilds = True
intents.messages = True
intents.members = True  # OBRIGATÓRIO para gerenciar cargos de membros

# case_insensitive=True: aceita !ping, !Ping, !cargos sem falhar
bot = commands.Bot(
    command_prefix="!", 
    intents=intents, 
    case_insensitive=True, 
    help_command=None
)

# ==============================================================================
# MAPEAMENTO OFICIAL DE CARGOS DA LIGA DE JOGOS
# ==============================================================================
# 1. Cargos de Especialidade / Área (comando: !cargos)
CARGOS_AREAS = {
    "💻": "Dev",
    "🎨": "Design",
    "🎵": "Sound",
    "✍️": "Writer"
}

# 2. Cargos de Projetos / Jogos da Liga em Ordem Alfabética (comando: !projetos)
# Definidos como texto puro, sem emojis
CARGOS_PROJETOS = [
    "Depois do espetáculo",
    "Fronteira",
    "G.R.U.N.G.E",
    "Ratania",
    "Shift",
    "Topo do Mundo"
]

def obter_cargo_por_emoji(emoji_str: str):
    """Verifica se o emoji pertence a uma Área de atuação."""
    clean = emoji_str.replace("\ufe0f", "")
    for e, cargo in CARGOS_AREAS.items():
        if e.replace("\ufe0f", "") == clean:
            return cargo
    return None

# ==============================================================================
# MENU DE SELEÇÃO INTERATIVO (DISCORD.UI.SELECT) PARA PROJETOS
# ==============================================================================
class ProjetoSelect(discord.ui.Select):
    def __init__(self):
        # Opções do menu em ordem alfabética e sem emojis
        opcoes = [
            discord.SelectOption(
                label="Depois do espetáculo",
                value="Depois do espetáculo",
                description="Equipe do projeto Depois do espetáculo"
            ),
            discord.SelectOption(
                label="Fronteira",
                value="Fronteira",
                description="Equipe do projeto Fronteira"
            ),
            discord.SelectOption(
                label="G.R.U.N.G.E",
                value="G.R.U.N.G.E",
                description="Equipe do projeto G.R.U.N.G.E"
            ),
            discord.SelectOption(
                label="Ratania",
                value="Ratania",
                description="Equipe do projeto Ratania"
            ),
            discord.SelectOption(
                label="Shift",
                value="Shift",
                description="Equipe do projeto Shift"
            ),
            discord.SelectOption(
                label="Topo do Mundo",
                value="Topo do Mundo",
                description="Equipe do projeto Topo do Mundo"
            ),
        ]
        super().__init__(
            placeholder="Selecione os seus projetos aqui...",
            min_values=0,
            max_values=len(opcoes),
            options=opcoes,
            custom_id="liga_projetos_select_menu"
        )

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user

        if not isinstance(member, discord.Member):
            member = await guild.fetch_member(interaction.user.id)

        selecionados = self.values
        adicionados = []
        removidos = []

        # Gerencia os 6 projetos oficiais da Liga
        for nome_proj in CARGOS_PROJETOS:
            role = discord.utils.find(lambda r: r.name.lower() == nome_proj.lower(), guild.roles)

            # Auto-criação do cargo se ainda não existir no Discord
            if not role:
                try:
                    role = await guild.create_role(
                        name=nome_proj,
                        color=discord.Color.teal(),
                        mentionable=True,
                        reason="Cargo de projeto criado via Select Menu da Liga"
                    )
                    print(f"✨ Cargo de projeto '{nome_proj}' criado automaticamente!")
                except discord.Forbidden:
                    await interaction.response.send_message(
                        "❌ O bot precisa da permissão 'Gerenciar Cargos' para criar os cargos de projeto!",
                        ephemeral=True
                    )
                    return

            # Adiciona os projetos selecionados no dropdown
            if nome_proj in selecionados:
                if role not in member.roles:
                    try:
                        await member.add_roles(role, reason="Projeto selecionado no Select Menu")
                        adicionados.append(nome_proj)
                    except discord.Forbidden:
                        await interaction.response.send_message(
                            "❌ Erro de hierarquia: O cargo do bot precisa estar ACIMA dos cargos de projetos!",
                            ephemeral=True
                        )
                        return
                else:
                    adicionados.append(nome_proj)
            # Remove os projetos desmarcados
            else:
                if role in member.roles:
                    try:
                        await member.remove_roles(role, reason="Projeto desmarcado no Select Menu")
                        removidos.append(nome_proj)
                    except discord.Forbidden:
                        pass

        # Resposta efêmera (apenas o membro que interagiu enxerga, chat 100% limpo!)
        if selecionados:
            lista_str = ", ".join([f"**{p}**" for p in selecionados])
            resposta = (
                f"✅ **Projetos Atualizados com Sucesso!**\n\n"
                f"Você agora faz parte da equipe de: {lista_str}.\n"
                f"🔓 *Os canais secretos e a categoria exclusiva desses projetos já estão liberados para você!*"
            )
        else:
            resposta = "ℹ️ Você desmarcou todos os projetos. Seus acessos aos canais de projetos foram removidos."

        await interaction.response.send_message(resposta, ephemeral=True)


class ProjetosView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # timeout=None para o menu nunca expirar no Render!
        self.add_item(ProjetoSelect())


# ------------------------------------------------------------------------------
# 4. EVENTOS DO BOT
# ------------------------------------------------------------------------------
@bot.event
async def on_ready():
    """Executado quando o bot se conecta com sucesso ao Discord."""
    # Registra a View persistente para que o Select Menu continue ativo mesmo após reinicializações
    bot.add_view(ProjetosView())

    print("=" * 60)
    print(f"🤖 Bot conectado com sucesso como: {bot.user.name} ({bot.user.id})")
    print(f"📡 Monitorando mensagens no canal: #{TARGET_CHANNEL_NAME}")
    print(f"🧠 Modelo Gemini ativo: {MODEL_NAME}")
    print(f"🎮 Select Menu de Projetos ativado: {CARGOS_PROJETOS}")
    print("=" * 60)
    
    # Define a atividade visível no perfil do bot
    activity = discord.Activity(
        type=discord.ActivityType.watching,
        name="dúvidas no #suporte | Liga de Jogos"
    )
    await bot.change_presence(status=discord.Status.online, activity=activity)


@bot.event
async def on_message(message: discord.Message):
    """
    Monitora todas as mensagens do servidor.
    Se for no canal 'suporte' e não for um bot, cria uma Thread e responde via Gemini.
    """
    # 1. Ignora mensagens enviadas pelo próprio bot ou por outros bots
    if message.author.bot:
        return

    # 2. Log de diagnóstico para o console/Render (confirma que a mensagem foi recebida)
    channel_name = getattr(message.channel, "name", "Thread/DM")
    print(f"[DEBUG] Mensagem de @{message.author.name} em #{channel_name}: '{message.clean_content}'")

    # 3. CRÍTICO: Se a mensagem começar com o prefixo '!', executa o comando e NÃO cria ticket!
    if message.content.strip().startswith("!"):
        await bot.process_commands(message)
        return

    # 4. Verifica se a mensagem foi enviada no canal de texto de suporte
    # Aceita '#suporte', '#💬-suporte', '#suporte-geral' ou ID configurado
    if isinstance(message.channel, discord.TextChannel):
        c_name = message.channel.name.lower()
        is_support_channel = (
            c_name == TARGET_CHANNEL_NAME 
            or TARGET_CHANNEL_NAME in c_name
            or str(message.channel.id) == TARGET_CHANNEL_NAME
        )

        if is_support_channel:
            try:
                print(f"\n📩 Novo ticket no canal #{message.channel.name} por @{message.author.display_name}")

                # Se a mensagem vier vazia (ocorre quando Message Content Intent está desligado)
                if not message.clean_content.strip():
                    print("⚠️ AVISO: Mensagem vazia recebida! Ative 'MESSAGE CONTENT INTENT' no Discord Developer Portal.")
                    return

                # Cria um título amigável e resumido para a Thread
                preview = message.clean_content.strip().replace("\n", " ")
                if len(preview) > 35:
                    preview = preview[:35] + "..."
                elif len(preview) == 0:
                    preview = "Dúvida Geral"
                
                thread_title = f"🎫 Ticket: {message.author.display_name} - {preview}"
                
                # Cria a Thread a partir da mensagem do autor
                thread = await message.create_thread(
                    name=thread_title,
                    auto_archive_duration=1440,
                    reason=f"Ticket aberto por {message.author.name}"
                )
                print(f"✅ Thread criada com sucesso: '{thread.name}' (ID: {thread.id})")

                # Exibe o indicador de digitação enquanto a IA processa
                async with thread.typing():
                    prompt_context = (
                        f"O membro {message.author.display_name} (ID: {message.author.id}) "
                        f"enviou a seguinte mensagem no canal de suporte:\n\n"
                        f"\"{message.clean_content}\""
                    )

                    # Utiliza a API nativa assíncrona da nova SDK google-genai
                    try:
                        response = await ai_client.aio.models.generate_content(
                            model=MODEL_NAME,
                            contents=prompt_context,
                            config=types.GenerateContentConfig(
                                system_instruction=SYSTEM_INSTRUCTION,
                                temperature=0.7,
                                top_p=0.95,
                                max_output_tokens=1000
                            )
                        )
                        resposta_ia = response.text.strip() if response.text else (
                            "Olá! Seu ticket foi registrado com sucesso. Nossa diretoria "
                            "vai analisar a sua solicitação em breve!"
                        )
                    except Exception as gemini_err:
                        print(f"⚠️ Erro ao consultar Gemini AI (google-genai): {gemini_err}")
                        resposta_ia = (
                            f"Olá {message.author.mention}! Seu ticket foi registrado no sistema da Liga Acadêmica de Jogos 🎮.\n\n"
                            "Nossa diretoria e mentores técnicos foram notificados e responderão aqui em breve."
                        )

                # Monta o Embed do Discord
                embed = discord.Embed(
                    title="🎮 Liga Acadêmica de Jogos Eletrônicos | Atendimento Inicial",
                    description=resposta_ia,
                    color=discord.Color.from_rgb(88, 101, 242)
                )
                embed.set_author(
                    name=f"Atendimento: {message.author.display_name}",
                    icon_url=message.author.display_avatar.url if message.author.display_avatar else None
                )
                embed.add_field(
                    name="📌 Próximos Passos",
                    value=(
                        "• Se tiver prints de código, logs de console ou arte, envie nesta thread.\n"
                        "• Um membro da diretoria ou mentor responderá em breve.\n"
                        "• Quando resolvido, use `!fechar` para arquivar."
                    ),
                    inline=False
                )
                embed.set_footer(
                    text="Sistema de Tickets Automatizado · Liga de Jogos"
                )

                # Tenta enviar o Embed. Se faltar a permissão 'Inserir Links', envia como texto puro!
                try:
                    await thread.send(content=f"👋 Olá {message.author.mention}, seja bem-vindo ao seu ticket!", embed=embed)
                    print(f"🚀 Atendimento enviado com sucesso na Thread!")
                except discord.Forbidden:
                    print("⚠️ Permissão 'Inserir Links' ausente. Enviando como texto puro...")
                    texto_puro = (
                        f"👋 Olá {message.author.mention}, seja bem-vindo ao seu ticket!\n\n"
                        f"**🎮 Atendimento Inicial da Liga de Jogos:**\n{resposta_ia}\n\n"
                        f"📌 **Próximos Passos:** Envie prints e logs aqui. Quando resolvido, use `!fechar`."
                    )
                    await thread.send(content=texto_puro)

            except discord.Forbidden as perm_err:
                print(f"❌ ERRO DE PERMISSÃO no canal #{message.channel.name}: {perm_err}")
                try:
                    await message.channel.send(
                        f"⚠️ {message.author.mention}, o bot precisa da permissão **'Criar Tópicos Públicos'** "
                        "e **'Enviar Mensagens em Tópicos'** para abrir o seu ticket!"
                    )
                except Exception:
                    pass
            except Exception as e:
                print(f"❌ ERRO AO PROCESSAR TICKET: {e}")


# ------------------------------------------------------------------------------
# 5. GERENCIAMENTO DE CARGOS POR REAÇÃO (ÁREAS E PROJETOS)
# ------------------------------------------------------------------------------
@bot.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    """
    Atribui o cargo quando o membro clica na reação de emoji.
    Suporta tanto Cargos de Área (!cargos) quanto Cargos de Projetos (!projetos).
    """
    # 1. Ignora se foi o próprio bot reagindo
    if payload.user_id == bot.user.id:
        return

    # 2. Verifica se o emoji corresponde a uma Área
    emoji_str = str(payload.emoji)
    nome_cargo = obter_cargo_por_emoji(emoji_str)
    if not nome_cargo:
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    # 3. Localiza o cargo no servidor (case-insensitive)
    role = discord.utils.find(lambda r: r.name.lower() == nome_cargo.lower(), guild.roles)

    # Se o cargo ainda não existir no Discord, o bot cria automaticamente!
    if not role:
        try:
            cores_areas = {
                "Dev": discord.Color.blue(),
                "Design": discord.Color.purple(),
                "Sound": discord.Color.green(),
                "Writer": discord.Color.gold()
            }
            cor = cores_areas.get(nome_cargo, discord.Color.blue())
            role = await guild.create_role(
                name=nome_cargo, 
                color=cor, 
                mentionable=True,
                reason="Cargo de área criado automaticamente pelo bot da Liga"
            )
            print(f"✨ Cargo de área '{nome_cargo}' criado no servidor!")
        except discord.Forbidden:
            print(f"❌ Permissão insuficiente: O bot precisa de 'Gerenciar Cargos' para criar '{nome_cargo}'.")
            return

    # 4. Atribui o cargo ao membro
    member = payload.member or guild.get_member(payload.user_id)
    if member and role:
        try:
            await member.add_roles(role, reason=f"Escolha de área {nome_cargo} por reação")
            print(f"✅ Cargo [{nome_cargo}] concedido a @{member.display_name}")
        except discord.Forbidden:
            print(
                f"❌ Erro de Hierarquia: O cargo do bot precisa estar POSICIONADO ACIMA "
                f"do cargo '{nome_cargo}' em Configurações do Servidor > Cargos!"
            )


@bot.event
async def on_raw_reaction_remove(payload: discord.RawReactionActionEvent):
    """
    Remove o cargo de Área quando o membro desmarca a reação de emoji.
    """
    emoji_str = str(payload.emoji)
    nome_cargo = obter_cargo_por_emoji(emoji_str)
    if not nome_cargo:
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    role = discord.utils.find(lambda r: r.name.lower() == nome_cargo.lower(), guild.roles)
    if not role:
        return

    # Em remoção de reação, payload.member é None, então buscamos o membro no cache ou API
    member = guild.get_member(payload.user_id)
    if not member:
        try:
            member = await guild.fetch_member(payload.user_id)
        except Exception:
            return

    if member and role in member.roles:
        try:
            await member.remove_roles(role, reason=f"Remoção de área {nome_cargo} por retirada de reação")
            print(f"🗑️ Cargo [{nome_cargo}] removido de @{member.display_name}")
        except discord.Forbidden:
            print(f"❌ Erro ao remover cargo '{nome_cargo}': verifique a hierarquia de cargos do bot.")


# ------------------------------------------------------------------------------
# 6. COMANDOS ÚTEIS ADICIONAIS (CARGOS, PROJETOS, DIAGNÓSTICO E SUPORTE)
# ------------------------------------------------------------------------------
@bot.command(name="cargos", aliases=["painelcargos", "escolhercargos"])
@commands.has_permissions(administrator=True)
async def criar_painel_cargos(ctx: commands.Context):
    """
    Cria o painel interativo para os membros escolherem sua área de atuação por reação.
    Uso: !cargos (digite no canal desejado, ex: #cargos ou #boas-vindas)
    """
    embed = discord.Embed(
        title="🎮 Escolha sua Área na Liga Acadêmica de Jogos!",
        description=(
            "Seja muito bem-vindo(a) à **Liga Acadêmica de Jogos Eletrônicos**!\n\n"
            "Selecione as áreas em que você atua ou tem interesse em aprender e colaborar "
            "em nossas Game Jams, projetos e workshops.\n\n"
            "**Clique no emoji correspondente abaixo para receber seu cargo:**\n\n"
            "💻 **Dev** — Programação, Engines (Godot, Unity, Unreal), C#, GDScript, Python e Lógica\n\n"
            "🎨 **Design** — Arte 2D, Arte 3D, Modelagem (Blender), Animação, Pixel Art e UI/UX\n\n"
            "🎵 **Sound** — Trilha Sonora, Composição Musical, Efeitos Sonoros (SFX) e Foley\n\n"
            "✍️ **Writer** — Roteiro, Narrativa, Diálogos, Worldbuilding e Game Design\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "*(Dica: Você pode escolher mais de uma área e pode remover a reação quando quiser para retirar o cargo)*"
        ),
        color=discord.Color.from_rgb(88, 101, 242)
    )
    embed.set_footer(text="Liga Acadêmica de Jogos Eletrônicos · Sistema de Áreas")

    painel = await ctx.send(embed=embed)

    for emoji in CARGOS_AREAS.keys():
        await painel.add_reaction(emoji)

    try:
        await ctx.message.delete()
    except Exception:
        pass


@bot.command(name="projetos", aliases=["painelprojetos", "escolherprojetos"])
@commands.has_permissions(administrator=True)
async def criar_painel_projetos(ctx: commands.Context):
    """
    Cria o painel interativo com Menu de Seleção (Select Menu) para escolha de Projetos.
    Ao selecionar no menu suspenso, o membro ganha o cargo e tem acesso aos canais da equipe!
    Uso: !projetos (digite no canal desejado, ex: #escolha-seu-projeto ou #projetos)
    """
    linhas_projetos = "\n".join([
        f"• **{nome}**"
        for nome in CARGOS_PROJETOS
    ])

    embed = discord.Embed(
        title="🚀 Central de Projetos — Liga Acadêmica de Jogos",
        description=(
            "Seja bem-vindo(a) à área de desenvolvimento da **Liga Acadêmica de Jogos Eletrônicos**!\n\n"
            "Abra o **Menu de Seleção abaixo** e marque os projetos e jogos dos quais você faz parte "
            "para **liberar o acesso imediato aos canais privados e salas de reunião da sua equipe**:\n\n"
            f"{linhas_projetos}\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "*(Dica: Você pode selecionar mais de um projeto ou alterar sua seleção a qualquer momento)*"
        ),
        color=discord.Color.from_rgb(46, 204, 113)  # Verde esmeralda de projetos
    )
    embed.set_footer(text="Liga Acadêmica de Jogos Eletrônicos · Menu Interativo de Equipes")

    # Envia o Embed acompanhado da View com o Menu de Seleção persistente
    await ctx.send(embed=embed, view=ProjetosView())

    try:
        await ctx.message.delete()
    except Exception:
        pass
@bot.command(name="ping", aliases=["teste"])
async def ping_teste(ctx: commands.Context):
    """Comando de teste rápido para saber se o bot está ouvindo mensagens."""
    latencia = round(bot.latency * 1000)
    try:
        await ctx.send(f"🏓 **Pong!** O bot da Liga está ativo e respondendo! (Latência: `{latencia}ms`)")
    except discord.Forbidden:
        print(f"❌ Sem permissão para enviar mensagens no canal #{ctx.channel.name}")
    except Exception as e:
        print(f"❌ Erro no comando ping: {e}")


@bot.command(name="diagnostico")
async def diagnostico_servidor(ctx: commands.Context):
    """Exibe o status do canal e permissões do bot."""
    canal_ok = TARGET_CHANNEL_NAME in ctx.channel.name.lower()
    perms = ctx.channel.permissions_for(ctx.guild.me)
    msg = (
        f"📊 **Diagnóstico do Bot na Liga:**\n"
        f"• Canal atual: `#{ctx.channel.name}` (Canal de suporte esperado: `{TARGET_CHANNEL_NAME}`)\n"
        f"• Reconhecido como canal de suporte: {'✅ SIM' if canal_ok else '❌ NÃO'}\n"
        f"• Permissão 'Criar Tópicos': {'✅' if perms.create_public_threads else '❌ FALTA PERMISSÃO'}\n"
        f"• Permissão 'Enviar Mensagens em Tópicos': {'✅' if perms.send_messages_in_threads else '❌ FALTA PERMISSÃO'}\n"
        f"• Permissão 'Inserir Links': {'✅' if perms.embed_links else '❌ FALTA PERMISSÃO'}"
    )
    await ctx.send(msg)
@bot.command(name="status", aliases=["mudarstatus", "setstatus"])
@commands.has_permissions(administrator=True)
async def mudar_status(ctx: commands.Context, tipo: str = "jogando", *, texto: str = "Criando jogos na Liga"):
    """
    Permite à diretoria alterar o status visível do bot diretamente pelo chat do Discord.
    Exemplos:
      !status jogando Godot Engine 4
      !status assistindo dúvidas no #suporte
      !status ouvindo feedback dos jogos
      !status competindo na Game Jam da Liga
    """
    tipo_lower = tipo.lower()
    if tipo_lower in ["jogando", "game", "play"]:
        activity = discord.Game(name=texto)
    elif tipo_lower in ["assistindo", "watch"]:
        activity = discord.Activity(type=discord.ActivityType.watching, name=texto)
    elif tipo_lower in ["ouvindo", "listen"]:
        activity = discord.Activity(type=discord.ActivityType.listening, name=texto)
    elif tipo_lower in ["competindo", "jam"]:
        activity = discord.Activity(type=discord.ActivityType.competing, name=texto)
    else:
        activity = discord.Activity(type=discord.ActivityType.playing, name=f"{tipo} {texto}")

    await bot.change_presence(status=discord.Status.online, activity=activity)
    await ctx.send(f"✅ Status do bot atualizado com sucesso para: **{tipo.capitalize()} {texto}**")


@bot.command(name="fechar", aliases=["fecharticket", "close"])
async def fechar_ticket(ctx: commands.Context):
    """
    Comando para arquivar e trancar a Thread quando o suporte for finalizado.
    Uso: !fechar dentro de uma Thread.
    """
    if isinstance(ctx.channel, discord.Thread):
        embed = discord.Embed(
            title="🔒 Ticket Finalizado",
            description=f"Este ticket foi marcado como resolvido por {ctx.author.mention}. A thread será trancada e arquivada.",
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)
        await ctx.channel.edit(locked=True, archived=True)
    else:
        await ctx.send("⚠️ Este comando só pode ser utilizado dentro de uma Thread de ticket!", delete_after=5)


@bot.command(name="faq")
async def faq_gamedev(ctx: commands.Context):
    """Exibe links úteis e recursos rápidos da Liga de Jogos."""
    embed = discord.Embed(
        title="📚 FAQ Rápido - Desenvolvimento de Jogos",
        description="Links oficiais e guias recomendados pela Liga Acadêmica de Jogos Eletrônicos:",
        color=discord.Color.green()
    )
    embed.add_field(name="Godot Engine", value="[Docs Oficiais](https://docs.godotengine.org/)", inline=True)
    embed.add_field(name="Unity Learn", value="[Tutoriais](https://learn.unity.com/)", inline=True)
    embed.add_field(name="Blender 3D", value="[Manual](https://docs.blender.org/manual/)", inline=True)
    embed.add_field(name="GitHub da Liga", value="Acesse o repositório de templates e projetos da liga.", inline=False)
    await ctx.send(embed=embed)


# ------------------------------------------------------------------------------
# 6. INICIALIZAÇÃO DO SERVIÇO
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    # Inicia o servidor Web Flask em uma thread paralela (Keep Alive para o Render)
    print("🌐 Iniciando servidor Flask keep_alive...")
    keep_alive()

    # Inicia o bot do Discord
    print("🚀 Conectando ao Discord Gateway...")
    bot.run(DISCORD_TOKEN)
