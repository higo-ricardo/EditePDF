"""Dicas (tooltips) que aparecem ao passar o mouse sobre um botão."""

from __future__ import annotations

import tkinter as tk

from editepdf.ui.estilos import tema

ATRASO = 600  # ms antes de mostrar


class Dica:
    """Gerencia as dicas de uma janela."""

    def __init__(self, raiz: tk.Misc):
        self._raiz = raiz
        self._janela: tk.Toplevel | None = None
        self._id: str | None = None

    def registrar(self, widget: tk.Widget, texto: str) -> None:
        widget.bind("<Enter>", lambda _e, w=widget, t=texto: self._armar(w, t))
        widget.bind("<Leave>", lambda _e: self._esconder())
        widget.bind("<ButtonPress>", lambda _e: self._esconder())

    def _armar(self, widget: tk.Widget, texto: str) -> None:
        self._esconder()
        self._id = self._raiz.after(ATRASO, lambda: self._mostrar(widget, texto))

    def _mostrar(self, widget: tk.Widget, texto: str) -> None:
        self._id = None
        # Este callback chega 600 ms depois do mouse passar pelo botão. Se a
        # janela fechou nesse meio-tempo, a aplicação inteira já foi
        # destruída e qualquer winfo_* levanta TclError — o guard antigo
        # cobria só o widget, não a aplicação.
        try:
            if not widget.winfo_exists():
                return
        except tk.TclError:
            return

        janela = tk.Toplevel(self._raiz)
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)
        tk.Label(
            janela, text=texto, bg=tema.tema_ativo.dica_fundo, fg=tema.tema_ativo.dica_texto,
            relief=tk.SOLID, borderwidth=1, padx=7, pady=4,
            font=tema.tema_ativo.fonte,
        ).pack()

        try:
            x = widget.winfo_rootx() + 12
            y = widget.winfo_rooty() + widget.winfo_height() + 6
        except tk.TclError:
            # A janela sumiu entre o guard acima e aqui.
            janela.destroy()
            return
        janela.geometry(f"+{x}+{y}")
        self._janela = janela

    def cancelar_pendencias(self) -> None:
        """Cancela o tooltip agendado, se houver.

        Chamado pela janela antes de se destruir: um ``after`` de 600 ms que
        sobra vivo vira um callback disparando contra uma aplicação que já
        não existe.
        """
        try:
            self._esconder()
        except tk.TclError:
            self._id = None

    def _esconder(self) -> None:
        if self._id is not None:
            try:
                self._raiz.after_cancel(self._id)
            except tk.TclError:
                pass
            self._id = None
        if self._janela is not None:
            try:
                self._janela.destroy()
            except tk.TclError:
                pass  # app já destruída: nada a esconder
            self._janela = None