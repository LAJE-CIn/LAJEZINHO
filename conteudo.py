"""Textos do bot. Edite à vontade e reinicie o bot para valer."""

# Projetos do menu !projetos. Cada nome é também o nome do cargo no Discord (até 25).
PROJETOS = [
    "Depois do espetáculo",
    "Fronteira",
    "G.R.U.N.G.E",
    "Ratania",
    "Shift",
    "Topo do Mundo",
]

# Áreas do painel !cargos. emoji: (nome do cargo, descrição)
CARGOS_AREAS = {
    "💻": ("Dev", "Programação, engines (Godot, Unity, Unreal), C#, GDScript, Python e lógica"),
    "🎨": ("Design", "Arte 2D e 3D, modelagem (Blender), animação, pixel art e UI/UX"),
    "🎵": ("Sound", "Trilha sonora, composição, efeitos sonoros (SFX) e foley"),
    "✍️": ("Writer", "Roteiro, narrativa, diálogos, worldbuilding e game design"),
}

# Informações da Liga. O !faq mostra e a IA usa nas respostas.
# Tópicos vazios ficam escondidos; crie outros se quiser.
FAQ = {
    "Regras": (
        "1. **Respeito sempre:** nada de ofensa, assédio, discriminação ou exposição de alguém.\n"
        "2. **Críticas ao jogo, não à pessoa:** diga o que pode melhorar e como.\n"
        "3. **Cada assunto no seu canal:** dúvidas vão no `#suporte`.\n"
        "4. **Sem spam:** nem divulgação repetida, nem marcar todo mundo sem motivo.\n"
        "5. **Dê crédito:** só use arte, som e código que você pode usar, e cite quem fez.\n"
        "6. **Cuide do seu time:** avise cedo se não puder cumprir algo.\n"
        "7. **Nada ilegal ou impróprio:** sem pirataria, conteúdo adulto ou dados pessoais.\n"
        "8. **Problemas?** Fale em particular com a Diretoria."
    ),
    "Horários": (
        "• **Reuniões e eventos:** as datas são divulgadas no canal `#avisos`.\n"
        "• **Suporte:** abra um ticket no `#suporte` a qualquer hora. "
        "Os mentores respondem quando estiverem disponíveis."
    ),
    "Projetos": (
        "Projetos atuais: " + ", ".join(PROJETOS) + ".\n"
        "Para entrar nos canais de um projeto, marque-o no menu do canal `#escolha_projeto`."
    ),
    "Links úteis": (
        "• [Documentação da Godot](https://docs.godotengine.org/)\n"
        "• [Unity Learn](https://learn.unity.com/)\n"
        "• [Manual do Blender](https://docs.blender.org/manual/)"
    ),
}

# Áreas dos tickets: edite os textos à vontade (até 25 áreas).
# chave: (emoji, nome, dicas)
AREAS = {
    "programacao": (
        "💻",
        "Programação",
        "• Qual engine e versão você usa (Godot, Unity...)?\n"
        "• Copie a **primeira** mensagem de erro do console; as outras costumam ser consequência dela.\n"
        "• Cole o trecho do código entre três crases (```) para facilitar a leitura.\n"
        "• Conte o que você esperava que acontecesse e o que aconteceu.",
    ),
    "arte": (
        "🎨",
        "Arte",
        "• Diga o programa usado e mande um print ou o arquivo.\n"
        "• Pixel art borrada? Use o filtro **Nearest** (Godot) ou **Point** (Unity) na textura.\n"
        "• Modelo 3D estranho na engine? No Blender, aplique a escala (Ctrl+A) e confira as normais.",
    ),
    "audio": (
        "🎵",
        "Áudio",
        "• Diga o formato do arquivo e em que momento o som deveria tocar.\n"
        "• Em geral, WAV serve bem para efeitos curtos e OGG para músicas.\n"
        "• Não sai som? Confira o volume do canal (bus/mixer) e se o som é mesmo acionado.",
    ),
    "projetos": (
        "🎲",
        "Projetos da Liga",
        "• Diga o nome do projeto e a sua função nele.\n"
        "• Quer entrar em um? Conte o que gosta de fazer e sua disponibilidade.\n"
        "• Se houver prazo, informe a data.",
    ),
    "servidor": (
        "🛠️",
        "Servidor",
        "• Diga qual canal, cargo ou recurso está com problema.\n"
        "• Mande um print do que aparece para você.\n"
        "• Problema com outra pessoa? Fale em particular com a diretoria, pois este tópico é público.",
    ),
}

# Temas que o !jam tema pode sortear
TEMAS = [
    "Tudo está conectado",
    "Só um botão",
    "O chão não é seguro",
    "Você é o vilão",
    "Dez segundos",
    "Duas realidades",
    "Quanto menor, melhor",
    "Não olhe para trás",
    "Último dia de aula",
    "Som é visão",
    "Troca de papéis",
    "Folclore brasileiro",
    "Gravidade opcional",
    "Perdido na tradução",
    "Cresce sem parar",
    "Luz e sombra",
]
