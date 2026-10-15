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
)

# ------------------------------------------------------------------ #
# Tema escuro — contraste medido sobre #2b2b30:
#   texto_primario  #f0efec  12,25:1 (AAA)
#   texto_secundario #c2bfb7  7,67:1 (AAA)
#   acento          #9cc4f0  7,76:1 (AAA)
# texto_desabilitado fica abaixo de 4,5:1 de propósito: é isento na WCAG.
# O papel continua branco (#1c1c1c sobre ele: 17:1).
# ------------------------------------------------------------------ #
TEMA_ESCURO = Tema(
    superficie="#2b2b30",
    superficie_elevada="#34343a",
    texto_primario="#f0efec",
    texto_secundario="#c2bfb7",
    texto_desabilitado="#6e6b64",
    borda="#4a4a50",
    acento="#9cc4f0",
    acento_suave="#26364a",
    palco="#1c1c1f",
    papel=T.NEUTRO[0],
    sombra="#101013",
    realce=T.ESTADO["realce"],
    realce_borda=T.ESTADO["realce_borda"],
    realce_ativo=T.ESTADO["realce_ativo"],
    realce_ativo_borda=T.ESTADO["realce_ativo_borda"],
    realce_pulso=T.ESTADO["realce_pulso"],
    selecao=T.ESTADO["selecao"],
    selecao_borda=T.ESTADO["selecao_borda"],
    faixa=T.ESTADO["faixa"],
    aguardando="#3a3a40",
    dica_fundo="#3a3a30",
    dica_texto="#f0efec",
    erro="#e07070",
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
    """Ativa um tema pelo nome de config ("claro"/"escuro"). Nome ruim = claro."""
    usar_tema(_POR_NOME.get(nome, TEMA_CLARO))
