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
FAMILIA = {
    "sans": "Segoe UI",
    "serif": "Georgia",            # título do documento (P1)
    "mono": "Consolas",            # números de página
    "simbolo": "Segoe UI Symbol",  # ícones monocromáticos
}

TAMANHO = {
    "tooltip": 8,
    "base": 9,
    "icone": 11,
    "grande": 12,
    "titulo": 13,
}

PESO = {"regular": "normal", "forte": "bold"}

# ------------------------------------------------------------------ #
# Escala de espaço (base 4)
# ------------------------------------------------------------------ #
ESPACO = {1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32}

# ------------------------------------------------------------------ #
# Métricas e movimento
# ------------------------------------------------------------------ #
# Alvo de toque mínimo em pixels: é o padding vertical do botão que o garante,
# porque no Tk o "width" de um botão é medido em caracteres, não em pixels.
ALVO_MINIMO = 26

# O Tk não arredonda cantos de widget. Documentado para não fingir um raio.
RAIO = 0

# Durações (ms) de micro-interações, via after().
DURACAO = {"hover": 120, "popover": 150}

# ------------------------------------------------------------------ #
# Ícones — codepoints verificados em seguisym.ttf (todos monocromáticos).
# A verificação é diferencial: glifo ausente renderia igual a U+E000.
# ------------------------------------------------------------------ #
GLIFO = {
    "pasta": "\U0001F4C1",       # U+1F4C1 pasta cheia: mais legível pequena
    "lupa": "\U0001F50D",        # U+1F50D lupa inclinada (convenção)
    "anterior": "◀",        # U+25C0
    "proximo": "▶",        # U+25B6
    "menos": "−",         # U+2212 menos matemático: alinha com o "+"
    "mais": "+",               # U+002B
    "cadeado": "\U0001F512",    # U+1F512 (diálogo de senha)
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
