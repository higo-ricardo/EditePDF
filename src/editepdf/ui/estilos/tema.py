"""Camada semântica do design system — papéis, não valores.

`tokens.py` guarda a matéria-prima (paletas, fontes, glifos). Aqui esses valores
ganham **papel**: o que é "superfície", "texto secundário", "acento". Componentes
e telas importam daqui, nunca de `tokens.py` — assim um tema troca inteiro sem
que nenhum widget saiba qual hex está por baixo.

Dois temas a partir dos mesmos papéis:
    TEMA_CLARO  — ativo. Contraste medido (WCAG), todo texto >= AAA.
    TEMA_ESCURO — contraste também medido; ativado em P2 (Exibir → Tema).

Consumo: leia `tema_ativo` (ou injete um `Tema`). Não há mais aliás de
caixa-alta — toda cor/fonte de componente vem de um papel do tema ativo.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import tokens as T


@dataclass(frozen=True)
class Tema:
    """Um mapa de papéis semânticos -> valores concretos de token."""

    # Superfícies e texto
    superficie: str            # cromo: barras, menus, fundo de diálogo
    superficie_elevada: str    # superfície que "flutua" (popover, cartela)
    texto_primario: str
    texto_secundario: str
    texto_desabilitado: str
    borda: str

    # Acento
    acento: str
    acento_suave: str

    # Palco e papel
    palco: str                 # fundo ao redor das páginas
    papel: str                 # a página em si
    sombra: str

    # Estados de conteúdo (vivem sobre o papel; iguais nos dois temas)
    realce: str
    realce_borda: str
    realce_ativo: str
    realce_ativo_borda: str
    realce_pulso: str
    selecao: str
    selecao_borda: str
    faixa: str
    aguardando: str

    # Dica (tooltip)
    dica_fundo: str
    dica_texto: str

    # Falha (ex. página que não renderiza)
    erro: str

    # Botões v2 (ds.md §3): hierarquia por peso, espinha = ação de dado.
    # Primária é preta, não azul — azul compete com realce/seleção.
    botao_primario_fundo: str = field(default=T.NEUTRO[900])
    botao_primario_texto: str = field(default=T.NEUTRO[0])
    botao_primario_hover: str = field(default=T.ACAO["preto_hover"])
    acao_exportar_fundo: str = field(default=T.ACAO["exportar_fundo"])
    acao_exportar_texto: str = field(default=T.ACAO["exportar_texto"])
    acao_importar_fundo: str = field(default=T.ACAO["importar_fundo"])
    acao_importar_texto: str = field(default=T.ACAO["importar_texto"])
    acao_novo_fundo: str = field(default=T.ACAO["novo_fundo"])
    acao_novo_texto: str = field(default=T.ACAO["novo_texto"])
    botao_desabilitado_fundo: str = field(default=T.ACAO["desabilitado_fundo"])
    botao_desabilitado_texto: str = field(default=T.NEUTRO[400])

    # Busca v2 sombria (ds.md §1/§3, APROVADA). A barra vive sobre estes
    # papéis, nunca sobre hex — o teste AST trava os 5 pares.
    busca_fundo: str = field(default=T.BUSCA["fundo"])
    busca_barra: str = field(default=T.BUSCA["barra"])
    busca_texto: str = field(default=T.BUSCA["texto"])
    busca_acento: str = field(default=T.BUSCA["acento"])
    busca_linha: str = field(default=T.BUSCA["linha"])
    busca_secundario: str = field(default=T.BUSCA["secundario"])
    busca_sobre_acento: str = field(default=T.BUSCA["fundo"])

    # Tipografia, glifos e métricas: independentes de tema (defaults de tokens).
    # "Segoe UI" não tem glifo de ícone; por isso fonte_icone usa Segoe UI
    # Symbol. Ver tokens.FAMILIA.
    fonte: tuple = field(default=(T.FAMILIA["sans"], T.TAMANHO["base"]))
    fonte_forte: tuple = field(
        default=(T.FAMILIA["sans"], T.TAMANHO["base"], T.PESO["forte"]))
    fonte_numero: tuple = field(default=(T.FAMILIA["mono"], T.TAMANHO["base"]))
    fonte_icone: tuple = field(default=(T.FAMILIA["simbolo"], T.TAMANHO["icone"]))
    fonte_grande: tuple = field(default=(T.FAMILIA["sans"], T.TAMANHO["grande"]))
    fonte_titulo: tuple = field(default=(T.FAMILIA["serif"], T.TAMANHO["titulo"]))
    # Rótulo clicável (ex. o zoom): bold + sublinhado sinaliza a ação.
    fonte_link: tuple = field(
        default=(T.FAMILIA["sans"], T.TAMANHO["base"], T.PESO["forte"], "underline"))
    # Manchete editorial (Sitka) e instrumento condensado (Bahnschrift) —
    # ds.md tipografia v2. Entrada editável segue fonte_numero (Consolas).
    fonte_manchete: tuple = field(
        default=(T.FAMILIA["serif"], T.TAMANHO["titulo"]))
    fonte_instrumento: tuple = field(
        default=(T.FAMILIA["instrumento"], T.TAMANHO["instrumento"]))
    familia_icone: str = field(default=T.FAMILIA["simbolo"])

    espaco_fundo: int = field(default=T.ESPACO[4])
    espaco_entre_paginas: int = field(default=T.ESPACO[3])
    alvo_minimo: int = field(default=T.ALVO_MINIMO)

    icone_pasta: str = field(default=T.GLIFO["pasta"])
    icone_lupa: str = field(default=T.GLIFO["lupa"])
    icone_anterior: str = field(default=T.GLIFO["anterior"])
    icone_proximo: str = field(default=T.GLIFO["proximo"])
    icone_menos: str = field(default=T.GLIFO["menos"])
    icone_mais: str = field(default=T.GLIFO["mais"])


# ------------------------------------------------------------------ #
# Tema claro — ativo. Todo texto medido em WCAG (AAA) sobre o cromo.
# ------------------------------------------------------------------ #
TEMA_CLARO = Tema(
    superficie=T.NEUTRO[50],          # #f6f4ef
    superficie_elevada=T.NEUTRO[0],   # #ffffff
    texto_primario=T.NEUTRO[900],     # 15,5:1
    texto_secundario=T.NEUTRO[600],   # 8,1:1
    texto_desabilitado=T.NEUTRO[400],
    borda=T.NEUTRO[200],
    acento=T.TINTA[500],              # 10,5:1
    acento_suave=T.TINTA[50],
    palco=T.PALCO[800],
    papel=T.NEUTRO[0],
    sombra=T.PALCO[900],
    realce=T.ESTADO["realce"],
    realce_borda=T.ESTADO["realce_borda"],
    realce_ativo=T.ESTADO["realce_ativo"],
    realce_ativo_borda=T.ESTADO["realce_ativo_borda"],
    realce_pulso=T.ESTADO["realce_pulso"],
    selecao=T.ESTADO["selecao"],
    selecao_borda=T.ESTADO["selecao_borda"],
    faixa=T.ESTADO["faixa"],
    aguardando=T.ESTADO["aguardando"],
    dica_fundo=T.ESTADO["dica_fundo"],
    dica_texto=T.ESTADO["dica_texto"],
    erro=T.ESTADO["erro"],
    # Busca no tema claro: campo branco afundado sobre cromo.
    busca_fundo=T.NEUTRO[0],
    busca_barra=T.NEUTRO[50],
    busca_texto=T.NEUTRO[900],
    busca_acento=T.TINTA[500],
    busca_linha=T.NEUTRO[200],
    busca_secundario=T.NEUTRO[600],
    busca_sobre_acento=T.NEUTRO[0],
)

# ------------------------------------------------------------------ #
# Tema escuro — remapeado para a paleta sombria BUSCA (ds.md §2, APROVADA).
# Contraste medido: texto/barra 12.40 · texto/fundo 14.83 ·
# acento/barra 6.04 · acento/fundo 7.23 (todos >= AAA/foco).
# Conteúdo sobre papel branco não muda (realce/seleção/aguardando claros
# seguem legíveis); dica/erro/aguarde escuros seguem em tokens.ESCURO.
# ------------------------------------------------------------------ #
TEMA_ESCURO = Tema(
    superficie=T.BUSCA["barra"],
    superficie_elevada=T.BUSCA["barra"],
    texto_primario=T.BUSCA["texto"],
    texto_secundario=T.BUSCA["secundario"],
    texto_desabilitado=T.ESCURO["texto_desabilitado"],
    borda=T.BUSCA["linha"],
    acento=T.BUSCA["acento"],
    acento_suave=T.BUSCA["linha"],
    palco=T.BUSCA["fundo"],
    papel=T.NEUTRO[0],
    sombra=T.ESCURO["sombra"],
    realce=T.ESTADO["realce"],
    realce_borda=T.ESTADO["realce_borda"],
    realce_ativo=T.ESTADO["realce_ativo"],
    realce_ativo_borda=T.ESTADO["realce_ativo_borda"],
    realce_pulso=T.ESTADO["realce_pulso"],
    selecao=T.ESTADO["selecao"],
    selecao_borda=T.ESTADO["selecao_borda"],
    faixa=T.ESTADO["faixa"],
    aguardando=T.ESCURO["aguardando"],
    dica_fundo=T.ESCURO["dica_fundo"],
    dica_texto=T.ESCURO["dica_texto"],
    erro=T.ESCURO["erro"],
)

# Tema ativo. P2 expõe usar_tema() em Exibir → Tema.
tema_ativo: Tema = TEMA_CLARO


def usar_tema(tema: Tema) -> None:
    """Ativa um tema. Repinta quem lê `tema_ativo` (não os aliases)."""
    global tema_ativo
    tema_ativo = tema


# Nome de config -> instância de Tema.
_POR_NOME = {"claro": TEMA_CLARO, "escuro": TEMA_ESCURO}


def usar_tema_por_nome(nome: str) -> None:
    """Ativa um tema pelo nome de config ("claro"/"escuro"). Nome ruim = escuro."""
    usar_tema(_POR_NOME.get(nome, TEMA_ESCURO))


def resolver_familias(disponiveis) -> dict[str, str]:
    """Escolhe a família real para cada papel (função PURA, testável).

    `disponiveis` é a saída de `tkinter.font.families()`. Sem versão pura,
    o fallback (máquina sem Segoe UI Symbol) não teria teste sem
    envenenar o processo. Ver ds.md §1 e design_system.md §1.3.
    """
    instaladas = set(disponiveis)
    saida: dict[str, str] = {}
    for papel, chave in (("sans", "sans"), ("serif", "serif"),
                         ("mono", "mono"), ("simbolo", "simbolo"),
                         ("instrumento", "instrumento"), ("numero", "numero")):
        candidatas = T.CANDIDATAS.get(chave, ())
        saida[papel] = next((c for c in candidatas if c in instaladas),
                            T.FAMILIA["sans"])
    return saida


def construir_estilo(raiz, t: Tema | None = None):
    """Monta o ttk.Style do tema (camada 2 — única com aparência).

    Chamar ANTES de qualquer configure. Base via `configure()`
    (`theme_create` ignora TLabel/TFrame/TButton em silêncio);
    variantes seguem `<contexto>.<papel>.T<Widget>`.
    """
    from tkinter import ttk
    import tkinter.font as tkfont

    t = t if t is not None else tema_ativo
    disponiveis = []
    try:
        disponiveis = list(tkfont.families(raiz))
    except Exception:
        disponiveis = []
    if disponiveis:
        resolvidas = resolver_familias(disponiveis)
        fonte = (resolvidas["sans"], T.TAMANHO["base"])
        fonte_icone = (resolvidas["simbolo"], T.TAMANHO["icone"])
    else:
        fonte, fonte_icone = t.fonte, t.fonte_icone
    estilo = ttk.Style(raiz)
    estilo.configure(".", background=t.superficie,
                     foreground=t.texto_primario, font=fonte)
    estilo.configure("TLabel", background=t.superficie,
                     foreground=t.texto_primario)
    estilo.configure("Cartao.TFrame", background=t.superficie_elevada)
    estilo.configure("Cartao.Titulo.TLabel", background=t.superficie_elevada,
                     foreground=t.texto_primario)
    return estilo
