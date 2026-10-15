"""Barra de ferramentas: ícones de ação no topo da janela.

Desacoplada do aplicativo: recebe callbacks e o tema injetado, e expõe as
StringVars/botões que o app precisa consultar. Não conhece ``Visualizador``
nem ``Aplicativo``.
"""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod
from editepdf.widgets.base import Base
from editepdf.widgets.botao import botao, separador


class BarraFerramentas(Base, tk.Frame):
    """Faixa de ícones: abrir, navegar, zoom e buscar."""

    def __init__(self, master, *, tema=None, dicas=None, ao_abrir, ao_anterior,
                 ao_proximo, ao_zoom_menos, ao_zoom_maior, ao_buscar, ao_abrir_zoom):
        t = tema if tema is not None else tema_mod.tema_ativo
        super().__init__(master, bg=t.superficie, padx=8, pady=5)
        self.t = t
        self._dicas = dicas

        # Só ícones: o nome de cada ação vive na dica e no menu, com o atalho ao
        # lado. A barra para de disputar atenção com o documento.
        botao(self, t.icone_pasta, ao_abrir, dicas=dicas,
              dica="Abrir um PDF  (Ctrl+O)", icone=True, largura=2).pack(side=tk.LEFT, padx=2)
        separador(self).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        self.btn_anterior = botao(self, t.icone_anterior, ao_anterior,
                                  dicas=dicas, dica="Página anterior  (Alt+←)",
                                  icone=True, largura=2)
        self.btn_anterior.pack(side=tk.LEFT, padx=2)
        self.btn_proximo = botao(self, t.icone_proximo, ao_proximo,
                                 dicas=dicas, dica="Próxima página  (Alt+→)",
                                 icone=True, largura=2)
        self.btn_proximo.pack(side=tk.LEFT, padx=2)
        separador(self).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        botao(self, t.icone_menos, ao_zoom_menos, dicas=dicas,
              dica="Reduzir  (Ctrl+-)", icone=True, largura=2).pack(side=tk.LEFT, padx=2)

        self.var_zoom = tk.StringVar(value="100%")
        # Sublinhado + cursor de mão + popover: o rótulo abre presets e modos.
        rotulo = tk.Label(self, textvariable=self.var_zoom,
                          bg=t.superficie, fg=t.acento,
                          width=6, anchor=tk.CENTER, font=t.fonte_link,
                          cursor="hand2")
        rotulo.pack(side=tk.LEFT)
        self.rotulo_zoom = rotulo
        self._dica(rotulo, "Opções de zoom — clique para presets e modos")
        rotulo.bind("<Button-1>", lambda _e: ao_abrir_zoom(rotulo))

        botao(self, t.icone_mais, ao_zoom_maior, dicas=dicas,
              dica="Aumentar  (Ctrl++)", icone=True, largura=2).pack(side=tk.LEFT, padx=2)
        separador(self).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        botao(self, t.icone_lupa, ao_buscar, dicas=dicas,
              dica="Buscar texto  (Ctrl+F)", icone=True, largura=2).pack(side=tk.LEFT, padx=2)

        self.var_titulo = tk.StringVar()
        tk.Label(self, textvariable=self.var_titulo, bg=t.superficie,
                 fg=t.texto_secundario, anchor=tk.E,
                 font=t.fonte).pack(side=tk.RIGHT, padx=(10, 0))
