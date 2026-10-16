"""Barra de status: página atual, total, mensagens e recentes.

Desacoplada: recebe callbacks de navegação e expõe as StringVars e o campo de
página que o app atualiza.
"""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod
from editepdf.widgets.base import Base


class BarraStatus(Base, tk.Frame):
    """Faixa inferior com o indicador de página e mensagens."""

    def __init__(self, master, *, tema=None, ao_ir_pagina, ao_sincronizar):
        t = tema if tema is not None else tema_mod.tema_ativo
        super().__init__(master, bg=t.superficie)
        self.t = t
        # Filete superior: separa a status do conteúdo sem pesar.
        tk.Frame(self, bg=t.borda, height=1).pack(side=tk.TOP, fill=tk.X)

        tk.Label(self, text="Página", bg=t.superficie, fg=t.texto_primario,
                 font=t.fonte).pack(side=tk.LEFT, padx=(8, 3), pady=3)

        self.var_pagina = tk.StringVar()
        self.var_total = tk.StringVar()
        self.entrada_pagina = tk.Entry(self, textvariable=self.var_pagina, width=5,
                                       justify=tk.RIGHT, font=t.fonte_numero,
                                       relief=tk.SUNKEN, bd=1)
        self.entrada_pagina.pack(side=tk.LEFT, pady=3)
        self.entrada_pagina.bind("<Return>", ao_ir_pagina)
        self.entrada_pagina.bind("<FocusOut>", ao_sincronizar)
        self.entrada_pagina.bind("<Escape>", lambda _e: self.entrada_pagina.focus_set())

        tk.Label(self, textvariable=self.var_total, bg=t.superficie,
                 fg=t.texto_primario, font=t.fonte_instrumento).pack(side=tk.LEFT, padx=(4, 0))

        self.var_mensagem = tk.StringVar()
        tk.Label(self, textvariable=self.var_mensagem, bg=t.superficie,
                 fg=t.texto_secundario, font=t.fonte).pack(side=tk.LEFT, padx=18)

        self.var_recentes = tk.StringVar()
        tk.Label(self, textvariable=self.var_recentes, bg=t.superficie,
                 fg=t.texto_secundario, font=t.fonte).pack(side=tk.RIGHT, padx=8)
