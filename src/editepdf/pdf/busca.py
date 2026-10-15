"""Busca de texto: motor de ocorrências + barra de busca da interface."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .documento import Documento, Ocorrencia

Caixa = tuple[float, float, float, float]


class MotorBusca:
    """Guarda os resultados de uma busca e controla a navegação entre eles."""

    def __init__(self, documento: Documento | None = None):
        self.documento: Documento | None = None
        self.termo = ""
        self.resultados: list[Ocorrencia] = []
        self.posicao = -1
        self._por_pagina: dict[int, list[Ocorrencia]] = {}
        if documento is not None:
            self.definir_documento(documento)

    def definir_documento(self, documento: Documento | None) -> None:
        self.documento = documento
        self.limpar()

    def limpar(self) -> None:
        self.termo = ""
        self.resultados = []
        self.posicao = -1
        self._por_pagina = {}

    @property
    def total(self) -> int:
        return len(self.resultados)

    @property
    def ativo(self) -> bool:
        return bool(self.termo) and bool(self.resultados)

    def buscar(self, termo: str, *, ignorar_maiusculas: bool = True, palavra_inteira: bool = False) -> int:
        """Executa a busca e devolve quantas ocorrências foram encontradas."""
        self.limpar()
        self.termo = termo.strip()

        if self.documento is None or not self.termo:
            return 0

        self.resultados = self.documento.buscar(
            self.termo,
            ignorar_maiusculas=ignorar_maiusculas,
            palavra_inteira=palavra_inteira,
        )
        for ocorrencia in self.resultados:
            self._por_pagina.setdefault(ocorrencia.pagina, []).append(ocorrencia)

        if self.resultados:
            self.posicao = 0
        return len(self.resultados)

    # ------------------------------------------------------------------ #
    # Navegação
    # ------------------------------------------------------------------ #

    def proximo(self) -> Ocorrencia | None:
        if not self.resultados:
            return None
        self.posicao = (self.posicao + 1) % len(self.resultados)
        return self.resultados[self.posicao]

    def anterior(self) -> Ocorrencia | None:
        if not self.resultados:
            return None
        self.posicao = (self.posicao - 1) % len(self.resultados)
        return self.resultados[self.posicao]

    def ocorrencia_atual(self) -> Ocorrencia | None:
        if 0 <= self.posicao < len(self.resultados):
            return self.resultados[self.posicao]
        return None

    # ------------------------------------------------------------------ #
    # Desenho
    # ------------------------------------------------------------------ #

    def realces_da_pagina(
        self, pagina: int, para_pixels
    ) -> list[tuple[Caixa, bool]]:
        """Retângulos a desenhar na página: ``(caixa, eh_resultado_atual)``."""
        if not self.ativo:
            return []
        atual = self.ocorrencia_atual()
        desenho = []
        for ocorrencia in self._por_pagina.get(pagina, ()):
            caixa = para_pixels(ocorrencia.rect)
            eh_atual = atual is not None and atual is ocorrencia
            desenho.append((caixa, eh_atual))
        return desenho


class BarraBusca(ttk.Frame):
    """Barra de busca, exibida no topo da janela."""

    def __init__(self, master, *, ao_ir_para, ao_fechar, ao_texto_alterado):
        super().__init__(master, padding=(8, 6))

        self._ao_ir_para = ao_ir_para
        self._ao_fechar = ao_fechar
        self._ao_texto_alterado = ao_texto_alterado
        self._silencioso = False

        self.var_termo = tk.StringVar()
        self.var_ignorar = tk.BooleanVar(value=True)
        self.var_inteira = tk.BooleanVar(value=False)

        ttk.Label(self, text="Buscar:").pack(side=tk.LEFT)

        self.entrada = ttk.Entry(self, textvariable=self.var_termo, width=32)
        self.entrada.pack(side=tk.LEFT, padx=(6, 6))

        self.btn_anterior = ttk.Button(self, text="◀ Anterior", width=11, command=self._anterior)
        self.btn_anterior.pack(side=tk.LEFT)

        self.btn_proximo = ttk.Button(self, text="Próximo ▶", width=11, command=self._proximo)
        self.btn_proximo.pack(side=tk.LEFT, padx=(4, 6))

        # As duas opções de busca (ignorar maiúsculas, palavra inteira) ficavam
        # inline e engordavam a barra. Agora moram num menu "⋮ Opções": a linha
        # passa a ter campo + ◀ ▶ + contador + ⋮ + ✕.
        self.btn_opcoes = ttk.Button(self, text="⋮", width=3, command=self._abrir_opcoes)
        self.btn_opcoes.pack(side=tk.LEFT)

        self.var_status = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.var_status, width=18,
                  anchor=tk.W).pack(side=tk.LEFT, padx=(10, 6))

        ttk.Button(self, text="✕", width=3, command=self._fechar).pack(side=tk.RIGHT)

        self.entrada.bind("<Return>", self._enter_para_frente)
        self.entrada.bind("<Shift-Return>", self._enter_para_tras)
        self.entrada.bind("<Escape>", lambda _e: self._fechar())
        # Ctrl+A pertence à entrada, não ao atalho de selecionar a página.
        self.entrada.bind("<Control-a>", self._selecionar_texto_da_entrada)
        self.var_termo.trace_add("write", lambda *_: self._ao_texto_alterado())
        self.var_ignorar.trace_add("write", lambda *_: self._rebuscar())
        self.var_inteira.trace_add("write", lambda *_: self._rebuscar())

    def _abrir_opcoes(self) -> None:
        """Abre o menu de opções de busca ancorado ao botão ⋮."""
        menu = tk.Menu(self, tearoff=False)
        menu.add_checkbutton(label="Ignorar maiúsculas",
                             variable=self.var_ignorar, command=self._rebuscar)
        menu.add_checkbutton(label="Palavra inteira",
                             variable=self.var_inteira, command=self._rebuscar)
        try:
            x = self.btn_opcoes.winfo_rootx()
            y = self.btn_opcoes.winfo_rooty() + self.btn_opcoes.winfo_height()
        except tk.TclError:
            return
        menu.tk_popup(x, y)

    def _selecionar_texto_da_entrada(self, evento) -> str:
        evento.widget.selection_range(0, tk.END)
        return "break"

    # ------------------------------------------------------------------ #
    # Foco e resultados
    # ------------------------------------------------------------------ #

    def focar(self, selecionar: bool = True) -> None:
        self.entrada.focus_set()
        if selecionar:
            self.entrada.selection_range(0, tk.END)

    @property
    def termo(self) -> str:
        return self.var_termo.get().strip()

    def limpar_campos(self) -> None:
        """Apaga o termo e a contagem, sem disparar uma nova busca."""
        self._silencioso = True
        try:
            self.var_termo.set("")
            self.var_status.set("")
        finally:
            self._silencioso = False
        self.mostrar_resultado(0, -1)

    def mostrar_resultado(self, total: int, posicao: int) -> None:
        if not self.termo:
            self.var_status.set("")
        elif total == 0:
            self.var_status.set("Nenhuma ocorrência")
        else:
            self.var_status.set(f"{posicao + 1} de {total}")

        tem_resultado = total > 0
        estado = tk.NORMAL if tem_resultado else tk.DISABLED
        self.btn_proximo.configure(state=estado)
        self.btn_anterior.configure(state=estado)

    # ------------------------------------------------------------------ #
    # Eventos internos
    # ------------------------------------------------------------------ #

    def _proximo(self) -> None:
        if self._ao_ir_para:
            self._ao_ir_para(+1)

    def _anterior(self) -> None:
        if self._ao_ir_para:
            self._ao_ir_para(-1)

    def _rebuscar(self) -> None:
        if self._silencioso:
            return
        if self._ao_texto_alterado:
            self._ao_texto_alterado()

    def _enter_para_frente(self, _evento=None) -> str:
        self._proximo()
        return "break"

    def _enter_para_tras(self, _evento=None) -> str:
        self._anterior()
        return "break"

    def _fechar(self) -> None:
        if self._ao_fechar:
            self._ao_fechar()