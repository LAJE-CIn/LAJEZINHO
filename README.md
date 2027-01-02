# LAJEZINHO
Bot para ajudar os membros da LAJE no discord

## O que ele faz
- **Suporte:** cada mensagem no canal de suporte vira um ticket, com IA, botões e aviso aos mentores.
- **Cargos:** `!cargos` publica o painel de áreas e `!projetos`, o menu de projetos.
- **Game jams:** `!jam` cuida de inscrição, tema, equipes e lembretes.
- **LAJE RH:** `!agenda`, `!vagas` e `!vitrine` mostram os dados do portal.
- **Ranking:** `!ranking` mostra quem mais ajudou.

Use `!guia` para publicar o guia de uso em um canal, `!ajuda` para ver todos os comandos e `!diagnostico` para conferir as permissões.

## Como rodar
1. Copie `.env.example` para `.env` e preencha.
2. No Discord Developer Portal, em Bot, ative **Message Content Intent**.
3. No Windows, abra o `iniciar.bat`. Em outros sistemas: `pip install -r requirements.txt` e `python bot.py` (Python 3.12 ou mais novo).

Com Docker, passe as variáveis do `.env` e monte um volume em `/dados` para não perder as jams e o ranking.

## Como mudar os textos
Projetos, áreas, FAQ, dicas e temas das jams ficam em `conteudo.py`.
