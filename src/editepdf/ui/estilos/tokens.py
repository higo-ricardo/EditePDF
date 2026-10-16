"""Tokens atômicos do EditePDF — camada 1 do design system.

Esta é a matéria-prima: paletas em escala, famílias/tamanhos de fonte, escala
de espaço, métricas e glifos. **Não** conhece papéis semânticos (não sabe o que
é "superfície" ou "texto"), não importa Tkinter e não contém lógica.

Regra do sistema: só `tema.py` importa daqui. Componentes e telas consomem
`tema.py`, nunca `tokens.py` direto — assim trocar a paleta (ex. modo escuro)
mexe num lugar só.

Contraste: os pares medidos em WCAG estão em CONTRASTE_MEDIDO. Onde a afirmação
diz "medido", o número nasceu de uma execução, não de estimativa.
"""

# ------------------------------------------------------------------ #
# Paletas — escalas numeradas. O número é posição na rampa, não uso.
# ------------------------------------------------------------------ #

# Neutro "quente": cromo, papel e textos. Evita o cinza frio do Windows.
NEUTRO = {
    0: "#ffffff",     # papel
    50: "#f6f4ef",    # cromo (barras, menus, diálogos)
    100: "#ece9e1",   # cromo afundado / hover
    200: "#d8d3c8",   # borda
    400: "#a8a49b",   # texto desabilitado
    600: "#4a4a4a",   # texto secundário
    900: "#1c1c1c",   # texto primário
}

# Tinta: a única cor de acento da interface.
TINTA = {
    50: "#e6ebf2",    # acento suave (fundos de destaque)
    400: "#2b5288",
    500: "#1f3a5f",   # acento principal
}

# Palco: fundo ao redor das páginas. Escuro para o papel "saltar".
PALCO = {
    800: "#37373b",
    900: "#2a2a2e",   # sombra do papel
}

# Cores de estado de conteúdo (busca, seleção, arraste, carregamento).
ESTADO = {
    "realce": "#ffd94d",
    "realce_borda": "#c99a00",
    "realce_ativo": "#ff8c42",
    "realce_ativo_borda": "#b35c00",
    "realce_pulso": "#ffb27a",      # tom mais claro do pulso de navegação
    "selecao": "#2f6fd0",
    "selecao_borda": "#1b4a94",
    "faixa": "#e0a400",
    "aguardando": "#eceae4",
    "dica_fundo": "#ffffe1",
    "dica_texto": "#1c1c1c",
    "erro": "#a00000",       # mensagem de falha (ex. página que não renderiza)
}

# ------------------------------------------------------------------ #
# Tipografia
# ------------------------------------------------------------------ #
# "Segoe UI" resolve para a fonte variável SegUIVar.ttf neste Windows; ela NÃO
# contém glifos de pasta/lupa/seta, então ícones usam "Segoe UI Symbol".
# Manchete usa Sitka Heading (par editorial, ds.md tipografia v2 — ascent
# maior e mais estreita que Georgia; Georgia segue como fallback).
# Instrumento usa Bahnschrift SemiBold Condensed (contadores, zoom).
FAMILIA = {
    "sans": "Segoe UI",
    "serif": "Sitka Heading",       # manchete — o par editorial
    "mono": "Consolas",            # números editáveis (entrada de página)
    "simbolo": "Segoe UI Symbol",  # ícones monocromáticos
    "instrumento": "Bahnschrift SemiBold Condensed",
}

TAMANHO = {
    "tooltip": 9,
    "base": 10,
    "icone": 11,
    "instrumento": 11,
    "grande": 12,
    "titulo": 13,
}

PESO = {"regular": "normal", "forte": "bold"}

# ------------------------------------------------------------------ #
# Escala de espaço (base 4)
# ------------------------------------------------------------------ #
ESPACO = {1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 40}

# ------------------------------------------------------------------ #
# Métricas e movimento
# ------------------------------------------------------------------ #
# Alvo de toque mínimo em pixels: é o padding vertical do botão que o garante,
# porque no Tk o "width" de um botão é medido em caracteres, não em pixels.
ALVO_MINIMO = 26

# O Tk não arredonda cantos de widget. Documentado para não fingir um raio.
# Exceção controlada: Canvas com create_polygon(smooth=True).
RAIO = 0

# Durações (ms) de micro-interações, via after().
DURACAO = {"hover": 120, "popover": 150, "revelacao": 55}

# ------------------------------------------------------------------ #
# Rampa escura — matéria-prima do TEMA_ESCURO (ds.md §1).
# Escala numerada como a clara; o nome de uso ("superfície", "texto")
# fica para tema.py. Valores já em uso, apenas realocados para cá para
# que nenhum hex viva fora deste arquivo.
# ------------------------------------------------------------------ #
ESCURO = {
    "superficie": "#2b2b30",
    "superficie_elevada": "#34343a",
    "texto_primario": "#f0efec",
    "texto_secundario": "#c2bfb7",
    "texto_desabilitado": "#6e6b64",
    "borda": "#4a4a50",
    "acento": "#9cc4f0",
    "acento_suave": "#26364a",
    "palco": "#1c1c1f",
    "sombra": "#101013",
    "aguardando": "#3a3a40",
    "dica_fundo": "#3a3a30",
    "dica_texto": "#f0efec",
    "erro": "#e07070",
}

# Ações de dado — rampa do botão v2 (ds.md §3, wireframe 04).
# Hierarquia por peso; espinha de 3px sinaliza "ação de dado".
ACAO = {
    "preto_hover": "#332F26",   # primária hover (fundo NEUTRO 900)
    "exportar_fundo": "#E2EFEC",
    "exportar_texto": "#0A5A55",
    "importar_fundo": "#E8EDFB",
    "importar_texto": "#1B3E99",
    "novo_fundo": "#EDEBE5",
    "novo_texto": "#4A4438",
    "desabilitado_fundo": "#EAE7E0",
}

# Paleta sombria da busca v2 (ds.md §1, APROVADA — 4 hues + 2 derivados).
# Contraste medido (WCAG 2.1, execução real):
#   texto/barra 12.40 · texto/fundo 14.83 · acento/barra 6.04
#   acento/fundo 7.23 · pílula (fundo sobre acento) 7.23 — todos >= AAA/foco.
# `linha` = texto ~15% sobre barra; `secundario` = texto ~65%.
BUSCA = {
    "fundo": "#161A20",       # campo afundado, palco
    "barra": "#222936",       # a barra em si
    "texto": "#E8EDF3",       # texto primário
    "acento": "#6EA8FE",      # foco, pílula, ícone de lupa
    "linha": "#2E3644",       # borda (derivado)
    "secundario": "#9AA3B2",  # apoio (derivado)
}

# Candidatas de fonte com fallback testável. Tk trunca nomes longos;
# a resolução acontece em tema.resolver_familias() (pura).
CANDIDATAS = {
    "sans": ("Segoe UI",),
    "serif": ("Sitka Heading", "Georgia", "Times New Roman", "Segoe UI"),
    "mono": ("Consolas", "Courier New"),
    "simbolo": ("Segoe UI Symbol", "Segoe UI"),
    "numero": ("Bahnschrift SemiBold Condensed", "Bahnschrift Condensed",
               "Arial Narrow", "Segoe UI"),
    "instrumento": ("Bahnschrift SemiBold Condensed", "Bahnschrift Condensed",
                    "Arial Narrow", "Segoe UI"),
}

# Limites de aceite WCAG 2.1 (ds.md §1).
ACEITE = {
    "TEXTO_NORMAL": 4.5,
    "TEXTO_GRANDE": 3.0,
    "COMPONENTE": 3.0,
    "DESABILITADO_ISENTO": True,
}

# Todo par texto/fundo usado deve estar aqui — par não declarado
# nasce ilegível sem ninguém avisar.
PARES_TEXTO = (
    ("NEUTRO.900 sobre NEUTRO.50", NEUTRO[900], NEUTRO[50], 4.5),
    ("NEUTRO.600 sobre NEUTRO.50", NEUTRO[600], NEUTRO[50], 4.5),
    ("TINTA.500 sobre NEUTRO.50", TINTA[500], NEUTRO[50], 4.5),
    ("NEUTRO.900 sobre NEUTRO.0", NEUTRO[900], NEUTRO[0], 4.5),
    ("branco sobre NEUTRO.900", NEUTRO[0], NEUTRO[900], 4.5),
    ("BUSCA.texto sobre BUSCA.barra", BUSCA["texto"], BUSCA["barra"], 4.5),
    ("BUSCA.texto sobre BUSCA.fundo", BUSCA["texto"], BUSCA["fundo"], 4.5),
    ("BUSCA.acento sobre BUSCA.barra", BUSCA["acento"], BUSCA["barra"], 4.5),
    ("BUSCA.acento sobre BUSCA.fundo", BUSCA["acento"], BUSCA["fundo"], 3.0),
    ("BUSCA.fundo sobre BUSCA.acento", BUSCA["fundo"], BUSCA["acento"], 4.5),
)

# ------------------------------------------------------------------ #
# Ícones — codepoints verificados em seguisym.ttf (todos monocromáticos).
# A verificação é diferencial: glifo ausente renderia igual a U+E000.
# ------------------------------------------------------------------ #
GLIFO = {
    # Verificação diferencial em Segoe UI Symbol (medida Tk, 11pt):
    # ausente renderiza igual a U+E000 (15px). U+1F4C1/1F50D/1F512 deram
    # 15px — o Tk não pinta emoji colorido, pinta nada (botão em branco).
    # Substitutos medidos: U+1F5C0 16px, U+2315 11px.
    "pasta": "\U0001F5C0",       # U+1F5C0 fichário: abre um PDF
    "lupa": "\u2315",            # U+2315 lupa de quadro: buscar texto
    "anterior": "◀",        # U+25C0
    "proximo": "▶",        # U+25B6
    "menos": "−",         # U+2212 menos matemático: alinha com o "+"
    "mais": "+",               # U+002B
}

# ------------------------------------------------------------------ #
# Contraste medido (WCAG 2.1, fórmula de luminância relativa).
# Chave: (token_de_frente, token_de_fundo). Valor: razão.
# ------------------------------------------------------------------ #
CONTRASTE_MEDIDO = {
    ("NEUTRO.900", "NEUTRO.50"): 15.5,   # texto primário sobre cromo
    ("NEUTRO.600", "NEUTRO.50"): 8.1,    # texto secundário sobre cromo
    ("TINTA.500", "NEUTRO.50"): 10.5,    # acento sobre cromo
    ("NEUTRO.900", "NEUTRO.0"): 17.0,    # texto sobre papel
    ("NEUTRO.900", "ESTADO.realce"): 12.4,        # texto sobre realce
    ("NEUTRO.900", "ESTADO.realce_ativo"): 7.4,   # texto sobre realce ativo
}
