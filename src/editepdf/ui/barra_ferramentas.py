"""Barra de ferramentas: ícones de ação no topo da janela.

Desacoplada do aplicativo: recebe callbacks e o tema injetado, e expõe as
StringVars/botões que o app precisa consultar. Não conhece ``Visualizador``
nem ``Aplicativo``.

Estética da busca v2 (ds.md §3): botões ``tk`` flat sobre a superfície —
``bg``/``fg`` do tema, hover com borda de acento, foco com anel de 2px.
Só ícones: o nome de cada ação vive na dica e no menu, com o atalho ao
lado. A barra para de disputar atenção com o documento.
"""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod
from editepdf.widgets.base import Base


class BarraFerramentas(Base, tk.Frame):
    """Faixa de ícones: abrir, navegar, zoom e buscar."""

    def __init__(self, master, *, tema=None, dicas=None, ao_abrir, ao_anterior,
                 ao_proximo, ao_zoom_menos, ao_zoom_maior, ao_buscar, ao_abrir_zoom):
        t = tema if tema is not None else tema_mod.tema_ativo
        super().__init__(master, bg=t.superficie, padx=8, pady=6)
        self.t = t
        self._dicas = dicas

        self._icone(ao_abrir, t.icone_pasta,
                    "Abrir um PDF  (Ctrl+O)").pack(side=tk.LEFT, padx=2)
        self._filete().pack(side=tk.LEFT, fill=tk.Y, padx=6)

        self.btn_anterior = self._icone(ao_anterior, t.icone_anterior,
                                        "Página anterior  (Alt+←)")
        self.btn_anterior.pack(side=tk.LEFT, padx=2)
        self.btn_proximo = self._icone(ao_proximo, t.icone_proximo,
                                       "Próxima página  (Alt+→)")
        self.btn_proximo.pack(side=tk.LEFT, padx=2)
        self._filete().pack(side=tk.LEFT, fill=tk.Y, padx=6)

        self._icone(ao_zoom_menos, t.icone_menos,
                    "Reduzir  (Ctrl+-)").pack(side=tk.LEFT, padx=2)

        self.var_zoom = tk.StringVar(value="100%")
        # Sublinhado + cursor de mão + popover: o rótulo abre presets e modos.
        # Fonte instrumento (Bahnschrift, ds.md tipografia v2) com sublinhado.
        rotulo = tk.Label(self, textvariable=self.var_zoom,
                          bg=t.superficie, fg=t.acento,
                          width=8, anchor=tk.CENTER,
                          font=(t.fonte_instrumento[0], t.fonte_instrumento[1],
                                "bold", "underline"),
                          cursor="hand2")
        rotulo.pack(side=tk.LEFT)
        self.rotulo_zoom = rotulo
        self._dica(rotulo, "Opções de zoom — clique para presets e modos")
        rotulo.bind("<Button-1>", lambda _e: ao_abrir_zoom(rotulo))

        self._icone(ao_zoom_maior, t.icone_mais,
                    "Aumentar  (Ctrl++)").pack(side=tk.LEFT, padx=2)
        self._filete().pack(side=tk.LEFT, fill=tk.Y, padx=6)

        self._icone(ao_buscar, t.icone_lupa,
                    "Buscar texto  (Ctrl+F)").pack(side=tk.LEFT, padx=2)

        self.var_titulo = tk.StringVar()
        tk.Label(self, textvariable=self.var_titulo, bg=t.superficie,
                 fg=t.texto_secundario, anchor=tk.E,
                 font=t.fonte).pack(side=tk.RIGHT, padx=(10, 0))

    def _icone(self, comando, glifo: str, dica: str) -> tk.Button:
        """Um botão de ícone flat na língua da busca (fundo/hover/foco do tema)."""
        t = self.t
        widget = tk.Button(self, text=glifo, command=comando, width=2,
                           bg=t.superficie, fg=t.texto_primario,
                           activebackground=t.borda,
                           activeforeground=t.texto_primario,
                           disabledforeground=t.texto_secundario,
                           relief=tk.FLAT, bd=0, font=t.fonte_icone,
                           highlightthickness=1,
                           highlightbackground=t.superficie,
                           highlightcolor=t.acento)
        if self._dicas is not None and dica:
            self._dicas.registrar(widget, dica)
        return widget

    def _filete(self) -> tk.Frame:
        """Separador vertical entre grupos (a régua, não a borda de campo)."""
        return tk.Frame(self, bg=self.t.borda, width=1)
