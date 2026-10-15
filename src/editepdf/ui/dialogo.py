"""Diálogos do EditePDF: senha, ir para página e lista de atalhos."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from editepdf.ui.estilos import tema


class _Resposta:
    """Guarda o que o usuário respondeu no diálogo."""

    def __init__(self):
        self.valor = None


def pedir_senha(pai: tk.Misc, nome_arquivo: str) -> str | None:
    """Pede a senha de um PDF protegido.

    Devolve a senha digitada, ou ``None`` se o usuário desistiu.
    """
    resposta = _Resposta()

    janela = tk.Toplevel(pai)
    janela.title("Senha necessária")
    janela.transient(pai)
    janela.resizable(False, False)
    janela.configure(bg=tema.tema_ativo.superficie)

    marco = ttk.Frame(janela, padding=16)
    marco.pack(fill=tk.BOTH, expand=True)

    # "Segoe UI Symbol" traz o cadeado monocromático; com "Segoe UI" o Windows
    # entregaria o emoji colorido, fora do lugar num diálogo sóbrio.
    ttk.Label(marco, text="🔒", font=(tema.tema_ativo.familia_icone, 22)).pack()
    ttk.Label(
        marco,
        text=f"“{nome_arquivo}” está protegido por senha.",
        font=tema.tema_ativo.fonte,
    ).pack(pady=(4, 12))

    var = tk.StringVar()
    entrada = ttk.Entry(marco, textvariable=var, width=34, show="●", justify=tk.CENTER)
    entrada.pack()
    entrada.focus_set()

    def confirmar(_evento=None):
        resposta.valor = var.get()
        janela.destroy()

    def cancelar(_evento=None):
        resposta.valor = None
        janela.destroy()

    botoes = ttk.Frame(marco, padding=(0, 14, 0, 0))
    botoes.pack(fill=tk.X)
    ttk.Button(botoes, text="Cancelar", command=cancelar).pack(side=tk.RIGHT)
    ttk.Button(botoes, text="Abrir", command=confirmar).pack(side=tk.RIGHT, padx=(0, 6))

    entrada.bind("<Return>", confirmar)
    entrada.bind("<Escape>", cancelar)
    janela.protocol("WM_DELETE_WINDOW", cancelar)

    pai.wait_window(janela)
    return resposta.valor


def pedir_numero(
    pai: tk.Misc,
    titulo: str,
    mensagem: str,
    valor_inicial: int,
    maximo: int,
) -> int | None:
    """Pede um número de página. Devolve ``None`` se o usuário cancelar."""
    resposta = _Resposta()

    janela = tk.Toplevel(pai)
    janela.title(titulo)
    janela.transient(pai)
    janela.resizable(False, False)

    marco = ttk.Frame(janela, padding=16)
    marco.pack(fill=tk.BOTH, expand=True)
    ttk.Label(marco, text=mensagem).pack(anchor=tk.W, pady=(0, 8))

    var = tk.StringVar(value=str(valor_inicial))
    entrada = ttk.Entry(marco, textvariable=var, width=10, justify=tk.RIGHT, font=tema.tema_ativo.fonte_grande)
    entrada.pack(anchor=tk.W)
    entrada.select_range(0, tk.END)
    entrada.focus_set()

    def confirmar(_evento=None):
        try:
            numero = int(var.get())
        except ValueError:
            return
        if 1 <= numero <= maximo:
            resposta.valor = numero
            janela.destroy()

    def cancelar(_evento=None):
        resposta.valor = None
        janela.destroy()

    botoes = ttk.Frame(marco, padding=(0, 14, 0, 0))
    botoes.pack(fill=tk.X)
    ttk.Button(botoes, text="Cancelar", command=cancelar).pack(side=tk.RIGHT)
    ttk.Button(botoes, text="Ir", command=confirmar).pack(side=tk.RIGHT, padx=(0, 6))

    entrada.bind("<Return>", confirmar)
    entrada.bind("<Escape>", cancelar)
    janela.protocol("WM_DELETE_WINDOW", cancelar)

    pai.wait_window(janela)
    return resposta.valor


def mostrar_lista(pai: tk.Misc, titulo: str, itens: list[tuple[str, str]]) -> None:
    """Mostra uma janela com pares (tecla, descrição). Itens vazios são títulos."""
    janela = tk.Toplevel(pai)
    janela.title(titulo)
    janela.transient(pai)
    janela.geometry("420x520")
    janela.minsize(340, 320)

    moldura = ttk.Frame(janela, padding=10)
    moldura.pack(fill=tk.BOTH, expand=True)

    texto = tk.Text(moldura, wrap=tk.NONE, relief=tk.FLAT, background=tema.tema_ativo.papel,
                    font=tema.tema_ativo.fonte, padx=6, pady=6)
    barra = ttk.Scrollbar(moldura, orient=tk.VERTICAL, command=texto.yview)
    texto.configure(yscrollcommand=barra.set)
    barra.pack(side=tk.RIGHT, fill=tk.Y)
    texto.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    texto.tag_configure("titulo", font=tema.tema_ativo.fonte_forte,
                        foreground=tema.tema_ativo.acento, spacing1=8, spacing3=4)
    texto.tag_configure("tecla", font=tema.tema_ativo.fonte_numero)
    texto.tag_configure("descricao", foreground=tema.tema_ativo.texto_primario)

    for tecla, descricao in itens:
        if not tecla and descricao:
            texto.insert(tk.END, descricao + "\n", "titulo")
        elif not tecla:
            texto.insert(tk.END, "\n")
        else:
            texto.insert(tk.END, f"  {tecla:<28}", "tecla")
            texto.insert(tk.END, f"{descricao}\n", "descricao")

    texto.configure(state=tk.DISABLED)
    ttk.Button(janela, text="Fechar", command=janela.destroy).pack(pady=(0, 10))
    janela.protocol("WM_DELETE_WINDOW", janela.destroy)