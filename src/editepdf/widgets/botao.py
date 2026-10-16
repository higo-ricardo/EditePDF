"""Botões e separadores no idioma visual do EditePDF (ds.md §3, botão v2).

Hierarquia por peso, cor só como informação de conteúdo. Primária preta,
não azul. Espinha de 3px = ação de dado (exportar/importar/novo).

Limite do ttk: não há espinha lateral nem hover totalmente controlado —
`botao_com_espinha()` envolve o TButton num Frame com filete, mantendo
`winfo_class()=="TButton"` no botão interno (testes). Migração futura
para Frame+Label com API compatível (`invoke/configure`) está documentada
e não quebra chamadores.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from editepdf.ui.estilos import tema as tema_mod

# Nomes dos estilos. Precisam terminar em .TButton (ver docstring do módulo).
ESTILO_TEXTO = "Edite.Texto.TButton"
ESTILO_ICONE = "Edite.Icone.TButton"
ESTILO_PRIMARIO = "Edite.Primario.TButton"
ESTILO_EXPORTAR = "Edite.Exportar.TButton"
ESTILO_IMPORTAR = "Edite.Importar.TButton"
ESTILO_NOVO = "Edite.Novo.TButton"
ESTILO_PERIGO = "Edite.Perigo.TButton"


def aplicar_estilos(estilo: ttk.Style, tema=None) -> None:
    """Configura todos os estilos ttk a partir do tema (injetado ou o ativo).

    Chamar uma vez após ``theme_use``, e de novo a cada troca de tema (a
    reconstrução da janela reaplica). Inclui o cromo raiz (``.``), que unifica o
    cinza dos widgets ttk com a superfície do tema — sem isto, molduras e a
    barra de busca ficariam no cinza nativo do tema "vista".
    """
    t = tema if tema is not None else tema_mod.tema_ativo
    estilo.configure(".", background=t.superficie, foreground=t.texto_primario,
                     font=t.fonte)
    estilo.configure(ESTILO_TEXTO, padding=(9, 5), font=t.fonte)
    estilo.configure(ESTILO_ICONE, padding=(7, 5), font=t.fonte_icone)
    estilo.configure(ESTILO_PRIMARIO, padding=(12, 5), font=t.fonte,
                     background=t.botao_primario_fundo,
                     foreground=t.botao_primario_texto)
    estilo.configure(ESTILO_EXPORTAR, padding=(9, 5), font=t.fonte,
                     background=t.acao_exportar_fundo,
                     foreground=t.acao_exportar_texto)
    estilo.configure(ESTILO_IMPORTAR, padding=(9, 5), font=t.fonte,
                     background=t.acao_importar_fundo,
                     foreground=t.acao_importar_texto)
    estilo.configure(ESTILO_NOVO, padding=(9, 5), font=t.fonte,
                     background=t.acao_novo_fundo,
                     foreground=t.acao_novo_texto)
    estilo.configure(ESTILO_PERIGO, padding=(9, 5), font=t.fonte,
                     background=t.superficie_elevada, foreground=t.erro)
    # Estados obrigatórios: hover / pressionado / foco / disabled.
    # O "vista" é native em vários aspectos; map é o máximo controlável.
    for nome in (ESTILO_TEXTO, ESTILO_ICONE, ESTILO_PRIMARIO,
                 ESTILO_EXPORTAR, ESTILO_IMPORTAR, ESTILO_NOVO):
        estilo.map(nome,
                   background=[("disabled", t.botao_desabilitado_fundo),
                               ("pressed", t.borda),
                               ("active", t.acento_suave)],
                   foreground=[("disabled", t.botao_desabilitado_texto)])
    estilo.map(ESTILO_PERIGO,
               foreground=[("disabled", t.botao_desabilitado_texto)])
    # Campo de entrada: fundo e seleção acompanham o tema. O "vista" é native em
    # vários aspectos, então isto é o mínimo que o ttk permite sobrescrever.
    estilo.configure("TEntry", fieldbackground=t.superficie_elevada,
                     foreground=t.texto_primario, insertcolor=t.texto_primario)
    estilo.map("TEntry", foreground=[("disabled", t.texto_desabilitado)])


def botao(master, texto: str, comando, *, dicas=None, dica: str = "",
          icone: bool = False, largura: int = 0,
          variante: str = "") -> ttk.Button:
    """Cria um botão (de texto ou de ícone) sem posicioná-lo — quem chama empacota.

    `variante`: "" | "primario" | "exportar" | "importar" | "novo" | "perigo".
    Mantém `winfo_class()=="TButton"` para os testes de interface.
    """
    estilos = {"primario": ESTILO_PRIMARIO, "exportar": ESTILO_EXPORTAR,
               "importar": ESTILO_IMPORTAR, "novo": ESTILO_NOVO,
               "perigo": ESTILO_PERIGO}
    if variante in estilos:
        estilo = estilos[variante]
    else:
        estilo = ESTILO_ICONE if icone else ESTILO_TEXTO
    widget = ttk.Button(master, text=texto, command=comando,
                        style=estilo, width=largura or 0)
    if dicas is not None and dica:
        dicas.registrar(widget, dica)
    # Foco visível por outline do ttk; garante teclado alcançável.
    try:
        widget.configure(takefocus=True)
    except tk.TclError:
        pass
    return widget


def botao_com_espinha(master, texto: str, comando, *, tema=None, dicas=None,
                      dica: str = "", variante: str = "exportar",
                      largura: int = 0) -> tk.Frame:
    """Botão de ação de dado com espinha lateral de 3px (ds.md botão v2).

    Devolve o Frame (posicionar com pack/grid); o TButton interno está em
    `.botao` e mantém `invoke()/configure(state)` — API compatível.
    """
    t = tema if tema is not None else tema_mod.tema_ativo
    cores = {"exportar": t.acao_exportar_texto, "importar": t.acao_importar_texto,
             "novo": t.acao_novo_texto}.get(variante, t.acento)
    caixa = tk.Frame(master, bg=t.superficie)
    tk.Frame(caixa, bg=cores, width=3).pack(side=tk.LEFT, fill=tk.Y)
    interno = botao(caixa, texto, comando, dicas=dicas, dica=dica,
                    largura=largura, variante=variante)
    interno.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    caixa.botao = interno  # type: ignore[attr-defined]
    return caixa


def separador(master) -> ttk.Separator:
    """Separador vertical entre grupos de botões."""
    return ttk.Separator(master, orient=tk.VERTICAL)
