"""Busca de texto: motor de ocorrências + barra de busca da interface."""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema as tema_mod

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


class BarraBusca(tk.Frame):
    """Barra de busca v2 (ds.md §3, APROVADA).

    Campo afundado com lupa + pílula de contador + nav por ícone + opções
    inline + fechar. Só lê papéis de ``tema`` (nunca tokens) — a mesma
    construção serve ao tema claro (campo branco) e ao escuro (sombrio).
    A API é a de antes (``var_termo/ignorar/inteira/status``, ``entrada``,
    ``btn_anterior/proximo``, ``mostrar_resultado``) para não quebrar o app.
    """

    def __init__(self, master, *, ao_ir_para, ao_fechar, ao_texto_alterado,
                 tema=None):
        t = tema if tema is not None else tema_mod.tema_ativo
        super().__init__(master, bg=t.busca_barra, padx=8, pady=6)
        self._t = t

        self._ao_ir_para = ao_ir_para
        self._ao_fechar = ao_fechar
        self._ao_texto_alterado = ao_texto_alterado
        self._silencioso = False

        self.var_termo = tk.StringVar()
        self.var_ignorar = tk.BooleanVar(value=True)
        self.var_inteira = tk.BooleanVar(value=False)

        # Campo afundado: lupa em acento + entrada sem borda + dica de atalho.
        self.campo = tk.Frame(self, bg=t.busca_fundo, highlightthickness=1,
                              highlightbackground=t.busca_linha,
                              highlightcolor=t.busca_acento, bd=0)
        self.campo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Label(self.campo, text=t.icone_lupa, bg=t.busca_fundo,
                 fg=t.busca_acento, font=t.fonte_icone).pack(side=tk.LEFT,
                                                             padx=(8, 2))
        self.entrada = tk.Entry(self.campo, textvariable=self.var_termo,
                                width=24, bg=t.busca_fundo, fg=t.busca_texto,
                                insertbackground=t.busca_acento,
                                selectbackground=t.busca_acento,
                                selectforeground=t.busca_sobre_acento,
                                relief=tk.FLAT, bd=0, highlightthickness=0,
                                font=t.fonte)
        self.entrada.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=7)
        tk.Label(self.campo, text="Ctrl F", bg=t.busca_fundo,
                 fg=t.busca_secundario, font=t.fonte_numero).pack(
                     side=tk.RIGHT, padx=(4, 8))
        self.entrada.bind("<FocusIn>", lambda _e: self.campo.configure(
            highlightbackground=t.busca_acento))
        self.entrada.bind("<FocusOut>", lambda _e: self.campo.configure(
            highlightbackground=t.busca_linha))

        # Pílula do contador: fundo de acento com o total; some (vira texto
        # plano) quando não há o que contar.
        self.var_status = tk.StringVar(value="")
        self.rotulo_status = tk.Label(self, textvariable=self.var_status,
                                      bg=t.busca_barra, fg=t.busca_secundario,
                                      font=t.fonte_instrumento, padx=10, pady=2)
        self.rotulo_status.pack(side=tk.LEFT, padx=(8, 2))

        self.btn_anterior = tk.Button(self, text=t.icone_anterior,
                                      command=self._anterior, width=3,
                                      bg=t.busca_barra, fg=t.busca_texto,
                                      activebackground=t.busca_linha,
                                      activeforeground=t.busca_texto,
                                      disabledforeground=t.busca_secundario,
                                      relief=tk.FLAT, bd=0, font=t.fonte_icone,
                                      highlightthickness=1,
                                      highlightbackground=t.busca_barra,
                                      highlightcolor=t.busca_acento)
        self.btn_anterior.pack(side=tk.LEFT)
        self.btn_proximo = tk.Button(self, text=t.icone_proximo,
                                     command=self._proximo, width=3,
                                     bg=t.busca_barra, fg=t.busca_texto,
                                     activebackground=t.busca_linha,
                                     activeforeground=t.busca_texto,
                                     disabledforeground=t.busca_secundario,
                                     relief=tk.FLAT, bd=0, font=t.fonte_icone,
                                     highlightthickness=1,
                                     highlightbackground=t.busca_barra,
                                     highlightcolor=t.busca_acento)
        self.btn_proximo.pack(side=tk.LEFT)

        # Opções inline (antes num menu "⋮"): ocupam menos cliques e mostram
        # o estado sem abrir nada.
        for texto, var, ajuda in (("Aa", self.var_ignorar, "Ignorar maiúsculas"),
                                  ("exata", self.var_inteira, "Palavra inteira")):
            tk.Checkbutton(self, text=texto, variable=var, bg=t.busca_barra,
                           fg=t.busca_secundario, selectcolor=t.busca_fundo,
                           activebackground=t.busca_barra,
                           activeforeground=t.busca_texto, font=t.fonte,
                           bd=0, highlightthickness=0).pack(side=tk.LEFT,
                                                            padx=(2, 0))

        tk.Button(self, text="✕", command=self._fechar, width=3,
                  bg=t.busca_barra, fg=t.busca_secundario,
                  activebackground=t.busca_linha,
                  activeforeground=t.busca_texto,
                  relief=tk.FLAT, bd=0, font=t.fonte,
                  highlightthickness=1,
                  highlightbackground=t.busca_barra,
                  highlightcolor=t.busca_acento).pack(side=tk.RIGHT)

        self.entrada.bind("<Return>", self._enter_para_frente)
        self.entrada.bind("<Shift-Return>", self._enter_para_tras)
        self.entrada.bind("<Escape>", lambda _e: self._fechar())
        # Ctrl+A pertence à entrada, não ao atalho de selecionar a página.
        self.entrada.bind("<Control-a>", self._selecionar_texto_da_entrada)
        self.var_termo.trace_add("write", lambda *_: self._ao_texto_alterado())
        self.var_ignorar.trace_add("write", lambda *_: self._rebuscar())
        self.var_inteira.trace_add("write", lambda *_: self._rebuscar())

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
        t = self._t
        if not self.termo:
            self.var_status.set("")
            self.rotulo_status.configure(bg=t.busca_barra,
                                         fg=t.busca_secundario)
        elif total == 0:
            self.var_status.set("Nenhuma ocorrência")
            self.rotulo_status.configure(bg=t.busca_barra,
                                         fg=t.busca_secundario)
        else:
            self.var_status.set(f"{posicao + 1} de {total}")
            self.rotulo_status.configure(bg=t.busca_acento,
                                         fg=t.busca_sobre_acento)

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