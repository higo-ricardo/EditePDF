"""Menus do EditePDF: faixa temática, suspensos e arquivos recentes.

Isolados do aplicativo: as funções recebem o ``app`` (compositor) e leem apenas
sua superfície pública — comandos, ``config`` e ``var_recentes``. Assim o menu é
uma unidade coesa, testável com um app falso, e o ``app.py`` não precisa
construir menus.

Por que suspenso próprio em vez de ``tk.Menu``: nesta máquina as janelas de
menu do Tk não mapeiam (``post()`` devolve ``mapped 0`` e ``tk_popup()``
trava o processo — medido), e a menubar nativa o Windows desenha sempre
clara. O suspenso é um ``Toplevel`` comum (mapeia) pintado com os papéis do
tema. Troca documentada: sem Alt-letra e sem navegação por setas; todos os
Ctrl+/F1/F11 continuam globais e o mouse abre tudo.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path

from ..core import config

# Lista de atalhos mostrada em Ajuda → Atalhos (e F1). Dados puros.
ATALHOS = [
    ("Navegação", ""),
    ("Ctrl + O", "Abrir um PDF"),
    ("Ctrl + W", "Fechar o documento atual"),
    ("Page Up / Page Down", "Rolar uma tela"),
    ("Alt + ←  /  Alt + →", "Página anterior / próxima"),
    ("Ctrl + Page Up / Down", "Página anterior / próxima"),
    ("Home / End", "Primeira / última página"),
    ("Ctrl + G", "Ir para a página..."),
    ("Zoom", ""),
    ("Ctrl + +  /  Ctrl + -", "Aumentar / reduzir"),
    ("Ctrl + roda do mouse", "Zoom rápido"),
    ("Ctrl + 0", "Ajustar à largura"),
    ("Ctrl + 1", "Ajustar à página inteira"),
    ("Ctrl + 2", "Mostrar todas as páginas"),
    ("Rotação", ""),
    ("Alt + Shift + ←  /  →", "Girar a página atual"),
    ("Ctrl + Shift + R", "Girar páginas (ângulo e intervalo)"),
    ("Ctrl + Shift + S", "Salvar a cópia como outro arquivo..."),
    ("Busca e texto", ""),
    ("Ctrl + F", "Buscar texto"),
    ("F3 / Shift + F3", "Próximo / resultado anterior"),
    ("Enter / Shift + Enter", "Próximo / anterior (com a busca aberta)"),
    ("Ctrl + C", "Copiar o texto selecionado"),
    ("Ctrl + A", "Selecionar a página inteira"),
    ("Ctrl + V", "Mostrar o texto copiado no lugar"),
    ("Duplo clique", "Selecionar a linha"),
    ("Arrastar com o mouse", "Selecionar um trecho (copia sozinho)"),
    ("Janela", ""),
    ("F11", "Tela cheia"),
    ("F1", "Esta lista de atalhos"),
    ("Esc", "Fechar a busca / o menu / limpar a seleção"),
]

# Largura mínima do suspenso, em pixels: cabe "Selecionar página inteira".
_LARGURA_MINIMA = 270


class _Suspenso(tk.Toplevel):
    """Um popup de menu pintado com o tema.

    Itens: ``("cmd", rotulo, atalho, funcao, habilitado)`` ou ``("sep",)``.
    Fecha ao escolher, ao apertar Esc ou ao perder o foco.
    """

    def __init__(self, raiz, ancora, itens, t):
        super().__init__(raiz)
        self.withdraw()
        self.overrideredirect(True)
        self.transient(raiz)
        self.configure(bg=t.borda)
        self._fechado = False

        moldura = tk.Frame(self, bg=t.superficie)
        moldura.pack(padx=1, pady=1)

        for item in itens:
            if item[0] == "sep":
                tk.Frame(moldura, bg=t.borda, height=1).pack(fill=tk.X, pady=4)
                continue
            _, rotulo, atalho, funcao, habilitado = item
            linha = tk.Frame(moldura, bg=t.superficie)
            linha.pack(fill=tk.X)
            esq = tk.Label(linha, text=rotulo, bg=t.superficie,
                           fg=t.texto_primario if habilitado else t.texto_secundario,
                           font=t.fonte, anchor=tk.W)
            esq.pack(side=tk.LEFT, padx=(14, 8), pady=5)
            if atalho:
                tk.Label(linha, text=atalho, bg=t.superficie,
                         fg=t.texto_secundario, font=t.fonte,
                         anchor=tk.E).pack(side=tk.RIGHT, padx=(8, 14))
            if habilitado:
                for widget in (linha, esq):
                    widget.bind("<Enter>", lambda _e, l=linha: self._pintar(
                        l, t.acento, t.busca_sobre_acento))
                    widget.bind("<Leave>", lambda _e, l=linha: self._pintar(
                        l, t.superficie, t.texto_primario))
                    widget.bind("<Button-1>",
                                lambda _e, f=funcao: self._escolher(f))

        try:
            x = ancora.winfo_rootx()
            y = ancora.winfo_rooty() + ancora.winfo_height()
            largura = max(_LARGURA_MINIMA, self.winfo_reqwidth())
            x = min(x, ancora.winfo_screenwidth() - largura - 8)
            self.geometry(f"+{max(0, x)}+{y}")
        except tk.TclError:
            return
        self.deiconify()
        self.lift()
        try:
            self.focus_set()
        except tk.TclError:
            pass
        self.bind("<Escape>", lambda _e: self.fechar())
        self.bind("<FocusOut>", lambda _e: self.fechar())

    def _pintar(self, linha, fundo, frente) -> None:
        for filho in (linha, *linha.winfo_children()):
            try:
                filho.configure(bg=fundo)
                if filho.winfo_class() == "Label":
                    filho.configure(fg=frente)
            except tk.TclError:
                pass

    def _escolher(self, funcao) -> None:
        self.fechar()
        funcao()

    def fechar(self) -> None:
        if self._fechado:
            return
        self._fechado = True
        try:
            self.destroy()
        except tk.TclError:
            pass


def montar_menu(raiz, app, tema=None) -> None:
    """Constrói a faixa de menus em ``raiz`` (linha 0), com suspensos temáticos.

    Anexa ao ``app`` o que outros módulos consultam: ``_var_tema``. O tema é
    controlado aqui, mas lido no ``app.trocar_tema``.
    """
    t = tema if tema is not None else None
    vis = app.visualizador
    app._var_tema = tk.StringVar(value=app.config.get("tema", "escuro"))

    def _tema_esta(nome: str) -> bool:
        return app._var_tema.get() == nome

    def _recentes() -> list[str]:
        brutos = app.config.get("recentes", [])
        if not isinstance(brutos, list):
            return []
        return [c for c in brutos if isinstance(c, str) and Path(c).exists()]

    def _itens_arquivo():
        itens = [("cmd", "Abrir...", "Ctrl+O", app.escolher_arquivo, True),
                 ("sep",)]
        recentes = _recentes()
        if recentes:
            for caminho in recentes:
                itens.append(("cmd", Path(caminho).name, "",
                              lambda c=caminho: app.abrir(c), True))
            itens.append(("cmd", "Limpar lista", "",
                          lambda: limpar_recentes(app), True))
            itens.append(("sep",))
        else:
            itens.append(("cmd", "(nenhum)", "", lambda: None, False))
            itens.append(("sep",))
        itens += [("cmd", "Fechar documento", "Ctrl+W",
                   app.fechar_documento, True),
                  ("sep",),
                  ("cmd", "Salvar como...", "Ctrl+Shift+S",
                   app.salvar_como, True),
                  ("sep",),
                  ("cmd", "Sair", "", app.encerrar, True)]
        return itens

    def _itens_ir():
        return [("cmd", "Página anterior", "Alt+←", vis.pagina_anterior, True),
                ("cmd", "Próxima página", "Alt+→", vis.pagina_seguinte, True),
                ("sep",),
                ("cmd", "Primeira página", "Home", vis.ir_para_primeiro, True),
                ("cmd", "Última página", "End", vis.ir_para_ultimo, True),
                ("sep",),
                ("cmd", "Ir para a página...", "Ctrl+G", app._pedir_pagina, True)]

    def _itens_exibir():
        marca = lambda nome: ("● " if _tema_esta(nome) else "○ ")  # noqa: E731
        return [("cmd", "Aumentar zoom", "Ctrl++", vis.zoom_maior, True),
                ("cmd", "Reduzir zoom", "Ctrl+-", vis.zoom_menor, True),
                ("sep",),
                ("cmd", "Ajustar à largura", "Ctrl+0",
                 vis.ajustar_a_largura, True),
                ("cmd", "Ajustar à página", "Ctrl+1",
                 vis.ajustar_a_pagina, True),
                ("cmd", "Mostrar todas as páginas", "Ctrl+2",
                 vis.mostrar_tudo, True),
                ("sep",),
                # Relativo nos botões: girar cinco vezes seguidas tem de dar
                # 450 graus, como em qualquer leitor. O ângulo absoluto fica no
                # diálogo em lote.
                ("cmd", "Girar à esquerda", "Alt+Shift+←",
                 app.girar_esquerda, True),
                ("cmd", "Girar à direita", "Alt+Shift+→",
                 app.girar_direita, True),
                ("cmd", "Girar páginas...", "Ctrl+Shift+R",
                 app.girar_paginas, True),
                ("sep",),
                ("cmd", "Tela cheia", "F11", app.alternar_tela_cheia, True),
                ("sep",),
                ("cmd", marca("claro") + "Tema claro", "",
                 lambda: app.trocar_tema("claro"), True),
                ("cmd", marca("escuro") + "Tema escuro", "",
                 lambda: app.trocar_tema("escuro"), True)]

    def _itens_texto():
        return [("cmd", "Buscar...", "Ctrl+F", app.abrir_busca, True),
                ("sep",),
                ("cmd", "Copiar seleção", "Ctrl+C", vis.copiar, True),
                ("cmd", "Selecionar página inteira", "Ctrl+A",
                 vis.selecionar_pagina_inteira, True),
                ("cmd", "Mostrar texto copiado", "Ctrl+V", vis.colar, True)]

    def _itens_ajuda():
        return [("cmd", "Atalhos de teclado", "F1", app.mostrar_atalhos, True),
                ("cmd", "Sobre o EditePDF", "", app.mostrar_sobre, True)]

    faixa = tk.Frame(raiz, bg=t.superficie if t is not None else None)
    estado = {"aberto": None, "botao": None}

    def fechar() -> None:
        suspenso = estado["aberto"]
        estado["aberto"] = None
        estado["botao"] = None
        if suspenso is not None:
            suspenso.fechar()

    # Cliques na janela principal derrubam o suspenso (o FocusOut cobre a
    # maioria, mas botão com takefocus=0 não move o foco). Só vale com algo
    # aberto; cliques dentro da faixa o alternar() resolve (toggle).
    # A raiz sobrevive à reconstrução por troca de tema: desliga o anterior.
    anterior = getattr(app, "_menu_fora_id", None)
    if anterior is not None:
        try:
            raiz.unbind("<ButtonPress>", anterior)
        except tk.TclError:
            pass

    def _fora(evento=None) -> None:
        if estado["aberto"] is None:
            return
        try:
            widget = evento.widget if evento is not None else None
            if widget is not None and str(widget).startswith(str(faixa)):
                return
        except tk.TclError:
            pass
        fechar()

    app._menu_fora_id = raiz.bind("<ButtonPress>", _fora, add="+")

    def alternar(botao, fabrica) -> None:
        if estado["aberto"] is not None:
            mesmo = estado["botao"] is botao
            fechar()
            if mesmo:
                return
        try:
            estado["aberto"] = _Suspenso(raiz, botao, fabrica(), t)
            estado["botao"] = botao
        except tk.TclError:
            estado["aberto"] = None
            estado["botao"] = None

    app._fechar_menu = fechar

    def _botao_faixa(rotulo, fabrica) -> tk.Button:
        botao_menu = tk.Button(faixa, text=rotulo,
                               bg=t.superficie if t is not None else None,
                               fg=t.texto_primario if t is not None else None,
                               activebackground=t.borda if t is not None else None,
                               activeforeground=(t.texto_primario
                                                 if t is not None else None),
                               disabledforeground=(t.texto_secundario
                                                   if t is not None else None),
                               relief=tk.FLAT, bd=0, padx=10, pady=4,
                               font=t.fonte if t is not None else None,
                               highlightthickness=0, takefocus=0)
        botao_menu.configure(command=lambda: alternar(botao_menu, fabrica))
        botao_menu.pack(side=tk.LEFT)
        return botao_menu

    for rotulo, fabrica in (("Arquivo", _itens_arquivo), ("Ir para", _itens_ir),
                            ("Exibir", _itens_exibir), ("Texto", _itens_texto),
                            ("Ajuda", _itens_ajuda)):
        _botao_faixa(rotulo, fabrica)
    faixa.grid(row=0, column=0, sticky="ew")


def montar_recentes(app) -> None:
    """Atualiza a lista de recentes na config e o contador da barra de status."""
    brutos = app.config.get("recentes", [])
    if not isinstance(brutos, list):
        brutos = []
    existentes = [c for c in brutos if isinstance(c, str) and Path(c).exists()]
    app.config["recentes"] = existentes

    if not existentes:
        app.var_recentes.set("")
        return
    app.var_recentes.set(f"{len(existentes)} recente(s)")


def limpar_recentes(app) -> None:
    """Esvazia a lista de recentes e grava as preferências."""
    app.config["recentes"] = []
    config.salvar(app.config)
    montar_recentes(app)
