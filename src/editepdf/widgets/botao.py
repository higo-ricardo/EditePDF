"""Botões e separadores no idioma visual do EditePDF.

Centraliza o que hoje estava espalhado: os estilos ttk, a fábrica de botão
(texto ou ícone) e o separador vertical. O ``padding`` vertical é o que garante
o alvo de toque mínimo — no Tk o ``width`` de um botão é medido em caracteres,
não em pixels, então não serve para dimensionar a área clicável.

Atenção ao sufixo dos estilos: no ttk o nome termina em ``.TButton`` de
propósito, porque é o sufixo que faz o estilo herdar o *layout* do botão. Um
nome como ``Edite.TIcone`` puro levanta ``Layout Edite.TIcone not found``.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from editepdf.ui.estilos import tema as tema_mod

# Nomes dos estilos. Precisam terminar em .TButton (ver docstring do módulo).
ESTILO_TEXTO = "Edite.Texto.TButton"
ESTILO_ICONE = "Edite.Icone.TButton"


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
    # Campo de entrada: fundo e seleção acompanham o tema. O "vista" é native em
    # vários aspectos, então isto é o mínimo que o ttk permite sobrescrever.
    estilo.configure("TEntry", fieldbackground=t.superficie_elevada,
                     foreground=t.texto_primario, insertcolor=t.texto_primario)
    estilo.map("TEntry", foreground=[("disabled", t.texto_desabilitado)])


def botao(master, texto: str, comando, *, dicas=None, dica: str = "",
          icone: bool = False, largura: int = 0) -> ttk.Button:
    """Cria um botão (de texto ou de ícone) sem posicioná-lo — quem chama empacota."""
    widget = ttk.Button(master, text=texto, command=comando,
                        style=ESTILO_ICONE if icone else ESTILO_TEXTO,
                        width=largura or 0)
    if dicas is not None and dica:
        dicas.registrar(widget, dica)
    return widget


def separador(master) -> ttk.Separator:
    """Separador vertical entre grupos de botões."""
    return ttk.Separator(master, orient=tk.VERTICAL)
