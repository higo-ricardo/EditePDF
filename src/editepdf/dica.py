"""Dicas (tooltips) que aparecem ao passar o mouse sobre um botão."""

from __future__ import annotations

import tkinter as tk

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
        if not widget.winfo_exists():
            return

        janela = tk.Toplevel(self._raiz)
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)
        tk.Label(
            janela, text=texto, bg="#ffffe1", fg="#1c1c1c",
            relief=tk.SOLID, borderwidth=1, padx=7, pady=4,
            font=("Segoe UI", 8),
        ).pack()

        x = widget.winfo_rootx() + 12
        y = widget.winfo_rooty() + widget.winfo_height() + 6
        janela.geometry(f"+{x}+{y}")
        self._janela = janela

    def _esconder(self) -> None:
        if self._id is not None:
            try:
                self._raiz.after_cancel(self._id)
            except tk.TclError:
                pass
            self._id = None
        if self._janela is not None:
            self._janela.destroy()
            self._janela = None