"""Ícone: um glifo monocromático na cor de acento do tema.

O glifo vem de ``Segoe UI Symbol`` (``tema.tema_ativo.familia_icone``), que tem
os caracteres em traço único. Com ``Segoe UI`` o Windows faria fallback para o
emoji colorido — ver ``tokens.FAMILIA``.
"""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod


def icone(master, glifo: str, *, tema=None, cor: str | None = None,
          tamanho: int | None = None, **opcoes) -> tk.Label:
    """Cria um ``tk.Label`` com o glifo. ``tamanho`` padrão = token de ícone.

    O tema é injetado (padrão: o ativo). A cor vem do papel de acento.
    """
    t = tema if tema is not None else tema_mod.tema_ativo
    familia = t.familia_icone
    tamanho = tamanho or t.fonte_icone[1]
    return tk.Label(master, text=glifo, font=(familia, tamanho),
                    fg=cor or t.acento, **opcoes)
