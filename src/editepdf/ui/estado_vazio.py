"""Estado vazio: a cartela de boas-vindas quando não há documento aberto.

Ocupa a mesma célula do visualizador (row 3) e é trazida à frente com ``mostrar()``
quando ``documento is None``; ``esconder()`` devolve o visualizador ao topo.
Assim a janela nunca fica um vão cinza sem explicação no primeiro uso.
"""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod
from editepdf.widgets.base import Base
from editepdf.widgets.botao import botao
from editepdf.widgets.icone import icone


class EstadoVazio(Base, tk.Frame):
    """Cartela central com convite para abrir um PDF."""

    def __init__(self, master, *, tema=None, ao_abrir, dicas=None):
        t = tema if tema is not None else tema_mod.tema_ativo
        super().__init__(master, bg=t.palco)
        self.t = t
        self._dicas = dicas

        # Cartela que flutua no palco. place(relx/revy) a mantém centrada ao
        # redimensionar a janela.
        cartao = tk.Frame(self, bg=t.superficie_elevada, padx=44, pady=36)
        cartao.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        icone(cartao, t.icone_pasta, cor=t.acento, tamanho=40).pack()
        tk.Label(cartao, text="Abra um PDF para começar",
                 bg=t.superficie_elevada, fg=t.texto_primario,
                 font=(t.fonte_manchete[0], t.fonte_manchete[1],
                       "bold")).pack(pady=(12, 4))
        tk.Label(cartao, text="Navegue, busque e copie o texto do documento.",
                 bg=t.superficie_elevada, fg=t.texto_secundario,
                 font=t.fonte).pack()

        abrir = botao(cartao, "Abrir um PDF…", ao_abrir, dicas=dicas,
                      dica="Escolher um arquivo  (Ctrl+O)", largura=0)
        abrir.pack(pady=(18, 0))

        tk.Label(cartao,
                 text="Ou arraste um arquivo para cá.\n"
                      "Ctrl+O abre · Ctrl+F busca · F1 atalhos",
                 bg=t.superficie_elevada, fg=t.texto_secundario,
                 font=t.fonte, justify=tk.CENTER).pack(pady=(14, 0))

    def mostrar(self) -> None:
        """Traz a cartela à frente do visualizador."""
        self.lift()

    def esconder(self) -> None:
        """Devolve o visualizador ao topo."""
        self.lower()
