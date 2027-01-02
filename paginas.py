"""Páginas web do bot: início, termos e privacidade (usadas no Discord Developer Portal)."""
from aiohttp import web

ESTILO = """
body { font-family: system-ui, 'Segoe UI', Roboto, sans-serif; background: #0f1117; color: #cbd5e1;
       line-height: 1.6; margin: 0; padding: 2rem 1rem; }
main { max-width: 760px; margin: 0 auto; background: #181a20; border: 1px solid #2b2d31;
       border-radius: 12px; padding: 2.5rem; box-sizing: border-box; }
h1 { color: #8b95f7; margin-top: 0; } h2 { color: #93c5fd; font-size: 1.15rem; margin-top: 1.8rem; }
a { color: #60a5fa; } footer { margin-top: 2.5rem; font-size: .85rem; color: #94a3b8; }
"""


def pagina(titulo: str, corpo: str):
    html = (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{titulo} · Lajezinho</title><style>{ESTILO}</style></head><body><main>{corpo}"
        "<footer>Liga Acadêmica de Jogos Eletrônicos</footer></main></body></html>"
    )

    async def responder(_request):
        return web.Response(text=html, content_type="text/html")

    return responder


CABECALHO = (
    '<p><a href="/">← Página inicial</a></p><h1>{}</h1>'
    "<p><strong>Aplicação:</strong> Lajezinho (bot de Discord)<br>"
    "<strong>Entidade:</strong> Liga Acadêmica de Jogos Eletrônicos<br>"
    "<strong>Última atualização:</strong> Janeiro de 2027</p>"
)

INICIO = """
<h1>🎮 Lajezinho</h1>
<p>Bot oficial da <strong>Liga Acadêmica de Jogos Eletrônicos</strong>: suporte, projetos e game jams.</p>
<p><a href="/termos">📜 Termos de Serviço</a> · <a href="/privacidade">🛡️ Política de Privacidade</a></p>
"""

TERMOS = CABECALHO.format("📜 Termos de Serviço") + """
<h2>1. Aceitação dos termos</h2>
<p>Ao interagir com o bot <strong>Lajezinho</strong> ("o Bot") no Discord, você concorda com estes termos.
O Bot é um assistente comunitário sem fins lucrativos da Liga.</p>
<h2>2. O que o Bot faz</h2>
<ul>
<li>Abre tópicos de suporte (tickets) no canal <code>#suporte</code>.</li>
<li>Responde dúvidas nos tickets com inteligência artificial, que pode errar.</li>
<li>Dá cargos de áreas e projetos quando o membro escolhe.</li>
<li>Organiza game jams e mantém um ranking de quem ajuda nos tickets.</li>
</ul>
<h2>3. Conduta</h2>
<p>É proibido abusar dos comandos, fazer spam, explorar vulnerabilidades ou enviar conteúdo ilegal ou
que viole as Diretrizes da Comunidade do Discord.</p>
<h2>4. Isenção de responsabilidade</h2>
<p>O Bot é fornecido "como está", sem garantia de funcionamento ininterrupto. A Liga não se responsabiliza
por indisponibilidades do Discord ou do serviço de inteligência artificial.</p>
"""

PRIVACIDADE = CABECALHO.format("🛡️ Política de Privacidade") + """
<h2>1. Dados que o Bot usa</h2>
<ul>
<li><strong>ID e nome de usuário:</strong> para abrir o ticket e mencionar quem pediu ajuda.</li>
<li><strong>Mensagens e imagens de suporte:</strong> as enviadas no canal <code>#suporte</code> e nos tickets.</li>
<li><strong>Comandos, botões, menus e reações nos painéis do Bot:</strong> para executar o que você pediu.</li>
</ul>
<h2>2. O que o Bot não faz</h2>
<p>O Bot não responde nem guarda mensagens diretas ou conversas de outros canais, e não pede senhas,
dados bancários, e-mail ou localização. Não envie esses dados nos tickets.</p>
<h2>3. Inteligência artificial</h2>
<p>Os textos e as imagens dos tickets são enviados à <strong>Groq</strong>, serviço externo de inteligência
artificial, para gerar as respostas. O nome e o ID de quem abriu o ticket não são incluídos pelo Bot no envio.
Nenhum dado é vendido.</p>
<h2>4. Armazenamento e exclusão</h2>
<p>As conversas ficam no próprio Discord e podem ser apagadas pelos administradores. O Bot guarda somente os IDs
de participantes das game jams e de quem pontuou no ranking. Para pedir a exclusão, fale com a diretoria da Liga.</p>
"""


def registrar(app: web.Application):
    app.router.add_get("/", pagina("Início", INICIO))
    for rota in ("/termos", "/terms"):
        app.router.add_get(rota, pagina("Termos de Serviço", TERMOS))
    for rota in ("/privacidade", "/privacy"):
        app.router.add_get(rota, pagina("Política de Privacidade", PRIVACIDADE))
