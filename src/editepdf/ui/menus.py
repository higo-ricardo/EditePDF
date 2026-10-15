"""Menus do EditePDF: barra de menus, atalhos e arquivos recentes.

Isolados do aplicativo: as funções recebem o ``app`` (compositor) e leem apenas
sua superfície pública — comandos, ``config`` e ``var_recentes``. Assim o menu é
uma unidade coesa, testável com um app falso, e o ``app.py`` não precisa
construir menus.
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
    ("Esc", "Fechar a busca / limpar a seleção"),
]


def montar_menu(raiz, app, tema=None) -> None:
    """Constrói a barra de menus em ``raiz``, usando os comandos do ``app``.

    Anexa ao ``app`` o que outros módulos consultam: ``menu_recentes``,
    ``_var_tema`` e ``_menu_tema``. O tema é controlado aqui, mas lido no
    ``app.trocar_tema``.
    """
    vis = app.visualizador
    barra = tk.Menu(raiz)

    arquivo = tk.Menu(barra, tearoff=0)
    arquivo.add_command(label="Abrir...", accelerator="Ctrl+O", command=app.escolher_arquivo)
    app.menu_recentes = tk.Menu(arquivo, tearoff=0)
    arquivo.add_cascade(label="Arquivos recentes", menu=app.menu_recentes)
    arquivo.add_separator()
    arquivo.add_command(label="Fechar documento", accelerator="Ctrl+W",
                        command=app.fechar_documento)
    arquivo.add_separator()
    arquivo.add_command(label="Sair", command=app.encerrar)
    barra.add_cascade(label="Arquivo", menu=arquivo)

    ir = tk.Menu(barra, tearoff=0)
    ir.add_command(label="Página anterior", accelerator="Alt+←",
                   command=vis.pagina_anterior)
    ir.add_command(label="Próxima página", accelerator="Alt+→",
                   command=vis.pagina_seguinte)
    ir.add_separator()
    ir.add_command(label="Primeira página", accelerator="Home",
                   command=vis.ir_para_primeiro)
    ir.add_command(label="Última página", accelerator="End",
                   command=vis.ir_para_ultimo)
    ir.add_separator()
    ir.add_command(label="Ir para a página...", accelerator="Ctrl+G", command=app._pedir_pagina)
    barra.add_cascade(label="Ir para", menu=ir)

    exibir = tk.Menu(barra, tearoff=0)
    exibir.add_command(label="Aumentar zoom", accelerator="Ctrl++",
                       command=vis.zoom_maior)
    exibir.add_command(label="Reduzir zoom", accelerator="Ctrl+-",
                       command=vis.zoom_menor)
    exibir.add_separator()
    exibir.add_command(label="Ajustar à largura", accelerator="Ctrl+0",
                       command=vis.ajustar_a_largura)
    exibir.add_command(label="Ajustar à página", accelerator="Ctrl+1",
                       command=vis.ajustar_a_pagina)
    exibir.add_command(label="Mostrar todas as páginas", accelerator="Ctrl+2",
                       command=vis.mostrar_tudo)
    exibir.add_separator()
    exibir.add_command(label="Tela cheia", accelerator="F11", command=app.alternar_tela_cheia)
    exibir.add_separator()

    app._var_tema = tk.StringVar(value=app.config.get("tema", "claro"))
    app._menu_tema = tk.Menu(exibir, tearoff=0)
    app._menu_tema.add_radiobutton(label="Claro", variable=app._var_tema,
                                   value="claro", command=lambda: app.trocar_tema("claro"))
    app._menu_tema.add_radiobutton(label="Escuro", variable=app._var_tema,
                                   value="escuro", command=lambda: app.trocar_tema("escuro"))
    exibir.add_cascade(label="Tema", menu=app._menu_tema)
    barra.add_cascade(label="Exibir", menu=exibir)

    texto = tk.Menu(barra, tearoff=0)
    texto.add_command(label="Buscar...", accelerator="Ctrl+F", command=app.abrir_busca)
    texto.add_separator()
    texto.add_command(label="Copiar seleção", accelerator="Ctrl+C",
                      command=vis.copiar)
    texto.add_command(label="Selecionar página inteira", accelerator="Ctrl+A",
                      command=vis.selecionar_pagina_inteira)
    texto.add_command(label="Mostrar texto copiado", accelerator="Ctrl+V",
                      command=vis.colar)
    barra.add_cascade(label="Texto", menu=texto)

    ajuda = tk.Menu(barra, tearoff=0)
    ajuda.add_command(label="Atalhos de teclado", accelerator="F1", command=app.mostrar_atalhos)
    ajuda.add_command(label="Sobre o EditePDF", command=app.mostrar_sobre)
    barra.add_cascade(label="Ajuda", menu=ajuda)

    raiz.config(menu=barra)


def montar_recentes(app) -> None:
    """Repreenche o submenu Arquivos recentes, descartando os que sumiram do disco."""
    app.menu_recentes.delete(0, tk.END)
    brutos = app.config.get("recentes", [])
    if not isinstance(brutos, list):
        brutos = []
    existentes = [c for c in brutos if isinstance(c, str) and Path(c).exists()]
    app.config["recentes"] = existentes

    if not existentes:
        app.menu_recentes.add_command(label="(nenhum)", state=tk.DISABLED)
        app.var_recentes.set("")
        return

    for caminho in existentes:
        app.menu_recentes.add_command(
            label=Path(caminho).name, command=lambda c=caminho: app.abrir(c))
    app.menu_recentes.add_separator()
    app.menu_recentes.add_command(label="Limpar lista",
                                  command=lambda: limpar_recentes(app))
    app.var_recentes.set(f"{len(existentes)} recente(s)")


def limpar_recentes(app) -> None:
    """Esvazia a lista de recentes, grava as preferências e repreenche o menu."""
    app.config["recentes"] = []
    config.salvar(app.config)
    montar_recentes(app)
