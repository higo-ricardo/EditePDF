"""Popover de zoom: presets e modos, ancorado ao rótulo de zoom.

É um ``Tk.Toplevel`` sem decoração (como a dica em ``dica.py``), posicionado
abaixo do rótulo de zoom. Fecha ao escolher uma opção, ao apertar Esc ou ao
clicar fora. Toda ação é um callback injetado — o popover não conhece o
visualizador.
"""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod
from editepdf.widgets.base import Base
from editepdf.widgets.botao import ESTILO_TEXTO
from tkinter import ttk


_PRESETS = [("50%", 0.5), ("100%", 1.0), ("150%", 1.5), ("200%", 2.0)]


class PopoverZoom(Base, tk.Toplevel):
    """Janela flutuante com presets de zoom e modos de ajuste."""

    def __init__(self, master, *, tema=None, ao_preset, ao_ajustar_largura,
                 ao_ajustar_pagina, ao_mostrar_tudo):
        super().__init__(master)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        t = tema if tema is not None else tema_mod.tema_ativo
        self.t = t
        self.configure(bg=t.borda)

        self._acoes = [ao_preset, ao_ajustar_largura, ao_ajustar_pagina, ao_mostrar_tudo]

        moldura = tk.Frame(self, bg=t.superficie, padx=6, pady=6)
        moldura.pack()

        tk.Label(moldura, text="Zoom", bg=t.superficie, fg=t.texto_secundario,
                 font=t.fonte, anchor=tk.W).pack(fill=tk.X, pady=(0, 4))

        for rotulo, valor in _PRESETS:
            b = ttk.Button(moldura, text=rotulo, style=ESTILO_TEXTO,
                           command=lambda v=valor: self._escolher(0, v))
            b.pack(fill=tk.X)
            self._dica(b, f"Aplicar zoom de {rotulo}")

        tk.Frame(moldura, bg=t.borda, height=1).pack(fill=tk.X, pady=6)

        for rotulo, indice in (("Ajustar à largura", 1),
                               ("Ajustar à página", 2),
                               ("Mostrar tudo", 3)):
            b = ttk.Button(moldura, text=rotulo, style=ESTILO_TEXTO,
                           command=lambda i=indice: self._escolher(i))
            b.pack(fill=tk.X, anchor=tk.W)
            self._dica(b, rotulo)

        self.bind("<Escape>", lambda _e: self.fechar())

    def _escolher(self, indice: int, *args) -> None:
        """Executa a ação escolhida e fecha o popover.

        A ação é uma chamada direta de método, não um evento de widget — por isso
        esconder a janela antes é seguro: a ação roda de todo jeito.
        """
        self.fechar()
        self._acoes[indice](*args)

    def abrir(self, ancora) -> None:
        """Mostra o popover alinhado ao topo do widget âncora."""
        try:
            x = ancora.winfo_rootx()
            y = ancora.winfo_rooty() + ancora.winfo_height() + 4
        except tk.TclError:
            return
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.lift()
        self.focus_set()

    def fechar(self) -> None:
        """Esconde o popover."""
        self.withdraw()

    def alternar(self, ancora) -> None:
        """Abre se estiver fechado; fecha se estiver aberto (clique no rótulo)."""
        if self.winfo_ismapped():
            self.fechar()
        else:
            self.abrir(ancora)
