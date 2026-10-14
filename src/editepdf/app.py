"""Janela principal do EditePDF: menus, barras, atalhos e integração."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from . import config
from .busca import BarraBusca, MotorBusca
from .dialogo import mostrar_lista, pedir_numero, pedir_senha
from .dica import Dica
from .documento import Documento, ErroSenha
from .tema import BARRA, BORDA, TEXTO, TEXTO_FRACO
from .visualizador import Visualizador

TITULO = "EditePDF"

FILTRO_ARQUIVOS = [
    ("Documentos PDF", "*.pdf"),
    ("Todos os arquivos", "*.*"),
]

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


class Aplicativo:
    """A janela do leitor."""

    def __init__(self, raiz: tk.Tk, arquivo_inicial: str | None = None):
        self.raiz = raiz
        self.config = config.carregar()
        self.documento: Documento | None = None
        self.motor = MotorBusca()
        self._dicas = Dica(raiz)
        self._id_busca: str | None = None
        self._id_aviso: str | None = None
        self._em_tela_cheia = False
        self._retomar_pendente: int | None = None

        self._ultimo_arquivo_salvo = self.config.get("ultimo_arquivo")
        self._pagina_salva = int(self.config.get("ultima_pagina") or 1)

        self._montar_interface()
        self._montar_menu()
        self._ligar_atalhos()
        self._restaurar_janela()
        self._montar_recentes()

        raiz.protocol("WM_DELETE_WINDOW", self.encerrar)

        destino = arquivo_inicial or self._ultimo_arquivo_salvo
        if destino and Path(destino).exists():
            self.abrir(destino)
        else:
            self._atualizar_tudo()

    # ------------------------------------------------------------------ #
    # Montagem da interface
    # ------------------------------------------------------------------ #

    def _montar_interface(self) -> None:
        self.raiz.title(TITULO)
        self.raiz.configure(bg=BARRA)
        self.raiz.minsize(620, 460)
        self.raiz.columnconfigure(0, weight=1)
        self.raiz.rowconfigure(2, weight=1)

        # O visualizador é criado antes da barra de ferramentas, porque os
        # botões chamam métodos dele.
        self.visualizador = Visualizador(
            self.raiz,
            ao_mudar_pagina=self._ao_mudar_pagina,
            ao_aviso=self.aviso,
            ao_zoom=self._ao_mudar_zoom,
        )
        self.visualizador.grid(row=2, column=0, sticky="nsew")

        self._montar_barra_ferramentas()

        self.barra_busca = BarraBusca(
            self.raiz,
            ao_ir_para=self._navegar_resultado,
            ao_fechar=self.fechar_busca,
            ao_texto_alterado=self._agendar_busca,
        )
        self.var_busca_visivel = tk.BooleanVar(value=False)

        self._montar_barra_status()

    def _montar_barra_ferramentas(self) -> None:
        barra = tk.Frame(self.raiz, bg=BARRA, padx=6, pady=4)
        barra.grid(row=0, column=0, sticky="ew")

        ttk.Style().configure("Edite.TButton", padding=(8, 3))

        def botao(texto: str, comando: Callable[[], None], dica: str, largura: int = 0):
            widget = ttk.Button(barra, text=texto, command=comando, style="Edite.TButton",
                                width=largura or 0)
            widget.pack(side=tk.LEFT, padx=1)
            self._dicas.registrar(widget, dica)
            return widget

        def separador():
            ttk.Separator(barra, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        botao("📂 Abrir", self.escolher_arquivo, "Abrir um PDF  (Ctrl+O)")
        separador()
        self.btn_anterior = botao("◀", self.visualizador.pagina_anterior, "Página anterior", 3)
        self.btn_proximo = botao("▶", self.visualizador.pagina_seguinte, "Próxima página", 3)
        separador()
        botao("−", self.visualizador.zoom_menor, "Reduzir  (Ctrl+-)", 3)

        self.var_zoom = tk.StringVar(value="100%")
        rotulo = tk.Label(barra, textvariable=self.var_zoom, bg=BARRA, fg=TEXTO,
                          width=6, anchor=tk.CENTER, font=("Segoe UI", 9))
        rotulo.pack(side=tk.LEFT)
        self._dicas.registrar(rotulo, "Clique para ajustar à largura da janela")
        rotulo.bind("<Button-1>", lambda _e: self.visualizador.ajustar_a_largura())

        botao("+", self.visualizador.zoom_maior, "Aumentar  (Ctrl++)", 3)
        separador()
        botao("BUSCAR", self.abrir_busca, "Buscar texto  (Ctrl+F)")

        self.var_titulo = tk.StringVar()
        tk.Label(barra, textvariable=self.var_titulo, bg=BARRA, fg=TEXTO_FRACO,
                 anchor=tk.E, font=("Segoe UI", 9)).pack(side=tk.RIGHT, padx=(10, 0))

    def _montar_barra_status(self) -> None:
        barra = tk.Frame(self.raiz, bg=BARRA)
        barra.grid(row=3, column=0, sticky="ew")
        tk.Frame(barra, bg=BORDA, height=1).pack(side=tk.TOP, fill=tk.X)

        tk.Label(barra, text="Página", bg=BARRA, fg=TEXTO,
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(8, 3), pady=3)

        self.var_pagina = tk.StringVar()
        self.var_total = tk.StringVar()
        self.entrada_pagina = tk.Entry(barra, textvariable=self.var_pagina, width=5,
                                      justify=tk.RIGHT, font=("Segoe UI", 9),
                                      relief=tk.SUNKEN, bd=1)
        self.entrada_pagina.pack(side=tk.LEFT, pady=3)
        self.entrada_pagina.bind("<Return>", self._ir_para_pagina_digitada)
        self.entrada_pagina.bind("<FocusOut>", self._sincronizar_pagina)
        self.entrada_pagina.bind("<Escape>", lambda _e: self.entrada_pagina.focus_set())

        tk.Label(barra, textvariable=self.var_total, bg=BARRA, fg=TEXTO,
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(4, 0))

        self.var_mensagem = tk.StringVar()
        tk.Label(barra, textvariable=self.var_mensagem, bg=BARRA, fg=TEXTO_FRACO,
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=18)

        self.var_recentes = tk.StringVar()
        tk.Label(barra, textvariable=self.var_recentes, bg=BARRA, fg=TEXTO_FRACO,
                 font=("Segoe UI", 9)).pack(side=tk.RIGHT, padx=8)

    # ------------------------------------------------------------------ #
    # Menus
    # ------------------------------------------------------------------ #

    def _montar_menu(self) -> None:
        barra = tk.Menu(self.raiz)

        arquivo = tk.Menu(barra, tearoff=0)
        arquivo.add_command(label="Abrir...", accelerator="Ctrl+O", command=self.escolher_arquivo)
        self.menu_recentes = tk.Menu(arquivo, tearoff=0)
        arquivo.add_cascade(label="Arquivos recentes", menu=self.menu_recentes)
        arquivo.add_separator()
        arquivo.add_command(label="Fechar documento", accelerator="Ctrl+W",
                            command=self.fechar_documento)
        arquivo.add_separator()
        arquivo.add_command(label="Sair", command=self.encerrar)
        barra.add_cascade(label="Arquivo", menu=arquivo)

        ir = tk.Menu(barra, tearoff=0)
        ir.add_command(label="Página anterior", accelerator="Alt+←",
                       command=self.visualizador.pagina_anterior)
        ir.add_command(label="Próxima página", accelerator="Alt+→",
                       command=self.visualizador.pagina_seguinte)
        ir.add_separator()
        ir.add_command(label="Primeira página", accelerator="Home",
                       command=self.visualizador.ir_para_primeiro)
        ir.add_command(label="Última página", accelerator="End",
                       command=self.visualizador.ir_para_ultimo)
        ir.add_separator()
        ir.add_command(label="Ir para a página...", accelerator="Ctrl+G", command=self._pedir_pagina)
        barra.add_cascade(label="Ir para", menu=ir)

        exibir = tk.Menu(barra, tearoff=0)
        exibir.add_command(label="Aumentar zoom", accelerator="Ctrl++",
                           command=self.visualizador.zoom_maior)
        exibir.add_command(label="Reduzir zoom", accelerator="Ctrl+-",
                           command=self.visualizador.zoom_menor)
        exibir.add_separator()
        exibir.add_command(label="Ajustar à largura", accelerator="Ctrl+0",
                           command=self.visualizador.ajustar_a_largura)
        exibir.add_command(label="Ajustar à página", accelerator="Ctrl+1",
                           command=self.visualizador.ajustar_a_pagina)
        exibir.add_command(label="Mostrar todas as páginas", accelerator="Ctrl+2",
                           command=self.visualizador.mostrar_tudo)
        exibir.add_separator()
        exibir.add_command(label="Tela cheia", accelerator="F11", command=self.alternar_tela_cheia)
        barra.add_cascade(label="Exibir", menu=exibir)

        texto = tk.Menu(barra, tearoff=0)
        texto.add_command(label="Buscar...", accelerator="Ctrl+F", command=self.abrir_busca)
        texto.add_separator()
        texto.add_command(label="Copiar seleção", accelerator="Ctrl+C",
                          command=self.visualizador.copiar)
        texto.add_command(label="Selecionar página inteira", accelerator="Ctrl+A",
                          command=self.visualizador.selecionar_pagina_inteira)
        texto.add_command(label="Mostrar texto copiado", accelerator="Ctrl+V",
                          command=self.visualizador.colar)
        barra.add_cascade(label="Texto", menu=texto)

        ajuda = tk.Menu(barra, tearoff=0)
        ajuda.add_command(label="Atalhos de teclado", accelerator="F1", command=self.mostrar_atalhos)
        ajuda.add_command(label="Sobre o EditePDF", command=self.mostrar_sobre)
        barra.add_cascade(label="Ajuda", menu=ajuda)

        self.raiz.config(menu=barra)

    def _montar_recentes(self) -> None:
        self.menu_recentes.delete(0, tk.END)
        existentes = [c for c in self.config.get("recentes", []) if Path(c).exists()]
        self.config["recentes"] = existentes

        if not existentes:
            self.menu_recentes.add_command(label="(nenhum)", state=tk.DISABLED)
            self.var_recentes.set("")
            return

        for caminho in existentes:
            self.menu_recentes.add_command(
                label=Path(caminho).name, command=lambda c=caminho: self.abrir(c))
        self.menu_recentes.add_separator()
        self.menu_recentes.add_command(label="Limpar lista", command=self._limpar_recentes)
        self.var_recentes.set(f"{len(existentes)} recente(s)")

    def _limpar_recentes(self) -> None:
        self.config["recentes"] = []
        config.salvar(self.config)
        self._montar_recentes()

    # ------------------------------------------------------------------ #
    # Atalhos
    # ------------------------------------------------------------------ #

    @staticmethod
    def _atalho(acao: Callable[[], None]):
        """Adapta um método para um handler de teclado do Tkinter."""
        def tratar(_evento):
            acao()
            return "break"
        return tratar

    def _ligar_atalhos(self) -> None:
        atalhos = {
            "<Control-o>": self.escolher_arquivo,
            "<Control-w>": self.fechar_documento,
            "<Control-f>": self.abrir_busca,
            "<Control-g>": self._pedir_pagina,
            "<F3>": lambda: self._navegar_resultado(+1),
            "<Shift-F3>": lambda: self._navegar_resultado(-1),
            "<Control-plus>": self.visualizador.zoom_maior,
            "<Control-Key-equal>": self.visualizador.zoom_maior,
            "<Control-minus>": self.visualizador.zoom_menor,
            "<Control-Key-0>": self.visualizador.ajustar_a_largura,
            "<Control-Key-1>": self.visualizador.ajustar_a_pagina,
            "<Control-Key-2>": self.visualizador.mostrar_tudo,
            "<Control-a>": self.visualizador.selecionar_pagina_inteira,
            "<Control-v>": self.visualizador.colar,
            "<F11>": self.alternar_tela_cheia,
            "<F1>": self.mostrar_atalhos,
            "<Home>": self.visualizador.ir_para_primeiro,
            "<End>": self.visualizador.ir_para_ultimo,
            "<Alt-Left>": self.visualizador.pagina_anterior,
            "<Alt-Right>": self.visualizador.pagina_seguinte,
            "<Control-Prior>": self.visualizador.pagina_anterior,
            "<Control-Next>": self.visualizador.pagina_seguinte,
            "<Escape>": self._tecla_escape,
        }
        for sequencia, acao in atalhos.items():
            self.raiz.bind_all(sequencia, self._atalho(acao))

    def _tecla_escape(self) -> None:
        if self.var_busca_visivel.get():
            self.fechar_busca()
        else:
            self.visualizador.limpar_selecao()

    # ------------------------------------------------------------------ #
    # Abrir, fechar e estado
    # ------------------------------------------------------------------ #

    def escolher_arquivo(self) -> None:
        recentes = [c for c in self.config.get("recentes", []) if Path(c).exists()]
        inicial = str(Path(recentes[0]).parent) if recentes else str(Path.home())

        caminho = filedialog.askopenfilename(
            title="Abrir documento PDF",
            initialdir=inicial,
            filetypes=FILTRO_ARQUIVOS,
        )
        if caminho:
            self.abrir(caminho)

    def abrir(self, caminho: str | Path) -> bool:
        caminho = Path(caminho)
        if not caminho.is_file():
            messagebox.showerror(
                "Não foi possível abrir",
                f"O arquivo não existe:\n{caminho}", parent=self.raiz)
            return False

        pagina_salva = self._pagina_salva
        arquivo_salvo = self._ultimo_arquivo_salvo
        retomando = bool(arquivo_salvo) and caminho.resolve() == Path(arquivo_salvo).resolve()

        documento = self._abrir_com_senha(caminho)
        if documento is None:
            return False

        self._encerrar_documento()

        self.documento = documento
        self.motor.definir_documento(documento)
        self.visualizador.carregar(documento)
        self.raiz.title(f"{documento.titulo} — {TITULO}")
        self.var_titulo.set(documento.nome)

        config.registrar_recente(self.config, documento.caminho)
        self._montar_recentes()
        self.fechar_busca()

        if retomando and 1 <= pagina_salva <= documento.n_paginas:
            # Se o ajuste de zoom ficou pendente (janela ainda sem tamanho),
            # _ao_mudar_zoom reaplica esta posição em seguida.
            self._retomar_pendente = pagina_salva
            self.visualizador.ir_para_pagina(pagina_salva - 1)
            self.aviso(f"Retomando de onde você parou (página {pagina_salva}).")

        self._atualizar_tudo()
        return True

    def _abrir_com_senha(self, caminho: Path) -> Documento | None:
        senha: str | None = None
        while True:
            try:
                return Documento(caminho, senha=senha)
            except ErroSenha:
                senha = pedir_senha(self.raiz, caminho.name)
                if senha is None:
                    return None
            except Exception as erro:
                messagebox.showerror(
                    "Não foi possível abrir o documento",
                    f"Ocorreu um erro ao ler o arquivo:\n\n{erro}", parent=self.raiz)
                return None

    def fechar_documento(self) -> None:
        self._encerrar_documento()
        self._atualizar_tudo()

    def _encerrar_documento(self) -> None:
        if self.documento is None:
            return
        self._salvar_estado()
        self.documento.fechar()
        self.documento = None
        self.motor.definir_documento(None)
        self.visualizador.fechar_documento()
        self.fechar_busca()
        self.raiz.title(TITULO)
        self.var_titulo.set("")

    def encerrar(self) -> None:
        self._encerrar_documento()
        self._cancelar_temporizadores()
        config.salvar(self.config)
        self.raiz.destroy()

    def _cancelar_temporizadores(self) -> None:
        for atributo in ("_id_busca", "_id_aviso"):
            identificador = getattr(self, atributo, None)
            if identificador is not None:
                try:
                    self.raiz.after_cancel(identificador)
                except tk.TclError:
                    pass
                setattr(self, atributo, None)

        # Os filhos também agendam callbacks (o visualizador renderiza em
        # lotes, a dica mostra tooltip 600 ms depois do hover). Sem cancelar
        # aqui, um callback adiado pode disparar durante o destroy e lançar
        # TclError na janela principal.
        for filho in (self.visualizador, self._dicas):
            cancelar = getattr(filho, "cancelar_pendencias", None)
            if callable(cancelar):
                try:
                    cancelar()
                except tk.TclError:
                    pass

    def _restaurar_janela(self) -> None:
        janela = self.config.get("janela") or {}
        tela_larg, tela_alt = self.raiz.winfo_screenwidth(), self.raiz.winfo_screenheight()

        largura = max(620, min(int(janela.get("largura") or 1100), tela_larg - 80))
        altura = max(460, min(int(janela.get("altura") or 820), tela_alt - 80))
        x, y = janela.get("x"), janela.get("y")

        dentro_da_tela = (
            isinstance(x, int) and isinstance(y, int)
            and 0 <= x <= tela_larg - 80 and 0 <= y <= tela_alt - 60
        )
        if dentro_da_tela:
            self.raiz.geometry(f"{largura}x{altura}+{x}+{y}")
        else:
            self.raiz.geometry(f"{largura}x{altura}")

    def _salvar_estado(self) -> None:
        self.config["janela"] = {
            "largura": self.raiz.winfo_width(),
            "altura": self.raiz.winfo_height(),
            "x": self.raiz.winfo_x(),
            "y": self.raiz.winfo_y(),
        }
        if self.documento is not None:
            self.config["ultimo_arquivo"] = self.documento.caminho
            self.config["ultima_pagina"] = self.visualizador.pagina_atual + 1
        self._ultimo_arquivo_salvo = self.config.get("ultimo_arquivo")
        self._pagina_salva = int(self.config.get("ultima_pagina") or 1)

    def alternar_tela_cheia(self) -> None:
        self._em_tela_cheia = not self._em_tela_cheia
        self.raiz.attributes("-fullscreen", self._em_tela_cheia)

    # ------------------------------------------------------------------ #
    # Busca
    # ------------------------------------------------------------------ #

    def abrir_busca(self) -> None:
        if self.documento is None:
            self.aviso("Abra um documento antes de buscar.")
            return
        if not self.var_busca_visivel.get():
            self.var_busca_visivel.set(True)
            self.barra_busca.grid(row=1, column=0, sticky="ew")
        self.barra_busca.focar()

    def fechar_busca(self) -> None:
        if self._id_busca is not None:
            self.raiz.after_cancel(self._id_busca)
            self._id_busca = None

        self.motor.limpar()
        self.visualizador.limpar_realces()
        self.barra_busca.limpar_campos()

        if self.var_busca_visivel.get():
            self.var_busca_visivel.set(False)
            self.barra_busca.grid_forget()
            self.visualizador.focar()

    def _agendar_busca(self) -> None:
        if self._id_busca is not None:
            self.raiz.after_cancel(self._id_busca)
        self._id_busca = self.raiz.after(300, self._executar_busca)

    def _executar_busca(self) -> None:
        self._id_busca = None
        self.visualizador.limpar_realces()
        self.motor.limpar()

        termo = self.barra_busca.termo
        self.motor.termo = termo
        if not termo or self.documento is None:
            self.barra_busca.mostrar_resultado(0, -1)
            return

        total = self.motor.buscar(
            termo,
            ignorar_maiusculas=self.barra_busca.var_ignorar.get(),
            palavra_inteira=self.barra_busca.var_inteira.get(),
        )
        self._pintar_todos_os_realces()
        self.barra_busca.mostrar_resultado(total, self.motor.posicao)

        if self.motor.ativo:
            self.visualizador.ir_para_ocorrencia(self.motor.ocorrencia_atual())
        else:
            self.aviso(f"Nada encontrado para “{termo}”.")

    def _navegar_resultado(self, direcao: int) -> None:
        if not self.motor.ativo:
            if self.barra_busca.termo:
                self.aviso("Nenhuma ocorrência para percorrer.")
            return

        anterior = self.motor.ocorrencia_atual()
        ocorrencia = self.motor.proximo() if direcao > 0 else self.motor.anterior()
        if ocorrencia is None:
            return

        if anterior is not None and anterior.pagina != ocorrencia.pagina:
            self._pintar_realce(anterior.pagina)
        self._pintar_realce(ocorrencia.pagina)
        self.visualizador.ir_para_ocorrencia(ocorrencia)
        self.barra_busca.mostrar_resultado(self.motor.total, self.motor.posicao)

    def _realces_da_pagina(self, pagina: int) -> list:
        documento = self.documento
        zoom = self.visualizador.zoom

        def para_pixels(rect):
            return documento.para_pixels(pagina, rect, zoom)

        return self.motor.realces_da_pagina(pagina, para_pixels)

    def _pintar_realce(self, pagina: int) -> None:
        if self.documento is not None:
            self.visualizador.definir_realces(pagina, self._realces_da_pagina(pagina))

    def _pintar_todos_os_realces(self) -> None:
        for pagina in sorted({o.pagina for o in self.motor.resultados}):
            self._pintar_realce(pagina)

    # ------------------------------------------------------------------ #
    # Reações
    # ------------------------------------------------------------------ #

    def _ao_mudar_zoom(self) -> None:
        """O zoom mudou: rótulo, realces e retomada de leitura precisam acompanhar."""
        self.var_zoom.set(f"{self.visualizador.zoom * 100:.0f}%")
        self._pintar_todos_os_realces()

        if self._retomar_pendente:
            pagina, self._retomar_pendente = self._retomar_pendente, None
            self.visualizador.ir_para_pagina(pagina - 1)

    def _ao_mudar_pagina(self, indice: int) -> None:
        self.var_pagina.set(str(indice + 1))
        self.var_total.set(f"de {self.visualizador.total_paginas}")

        tem_documento = self.documento is not None
        ultimo = self.visualizador.total_paginas - 1
        self.btn_anterior.configure(
            state=tk.NORMAL if tem_documento and indice > 0 else tk.DISABLED)
        self.btn_proximo.configure(
            state=tk.NORMAL if tem_documento and indice < ultimo else tk.DISABLED)

    def _sincronizar_pagina(self, _evento=None) -> None:
        self.var_pagina.set(str(self.visualizador.pagina_atual + 1))

    def _ir_para_pagina_digitada(self, _evento=None) -> str:
        try:
            numero = int(self.var_pagina.get())
        except ValueError:
            self._sincronizar_pagina()
            self.aviso("Digite um número de página válido.")
            return "break"

        if not 1 <= numero <= self.visualizador.total_paginas:
            self._sincronizar_pagina()
            self.aviso(f"A página deve estar entre 1 e {self.visualizador.total_paginas}.")
            return "break"

        self.visualizador.ir_para_pagina(numero - 1)
        return "break"

    def _pedir_pagina(self) -> None:
        if self.documento is None:
            self.aviso("Abra um documento primeiro.")
            return

        numero = pedir_numero(
            self.raiz, "Ir para a página",
            f"Digite o número da página (1 a {self.visualizador.total_paginas}):",
            self.visualizador.pagina_atual + 1,
            self.visualizador.total_paginas,
        )
        if numero:
            self.visualizador.ir_para_pagina(numero - 1)

    def aviso(self, mensagem: str) -> None:
        """Mostra uma mensagem temporária na barra de status."""
        self.var_mensagem.set(mensagem)
        if self._id_aviso is not None:
            self.raiz.after_cancel(self._id_aviso)
        self._id_aviso = self.raiz.after(4000, lambda: self.var_mensagem.set(""))

    def _atualizar_tudo(self) -> None:
        self._ao_mudar_pagina(self.visualizador.pagina_atual)
        self.var_zoom.set(f"{self.visualizador.zoom * 100:.0f}%")

    # ------------------------------------------------------------------ #
    # Ajuda
    # ------------------------------------------------------------------ #

    def mostrar_atalhos(self) -> None:
        mostrar_lista(self.raiz, "Atalhos de teclado", ATALHOS)

    def mostrar_sobre(self) -> None:
        from . import __version__

        messagebox.showinfo(
            f"Sobre o {TITULO}",
            f"{TITULO} {__version__}\n\n"
            "Um leitor de PDF simples, escrito em Python com Tkinter.\n"
            "Navegue, amplie, busque e copie texto do documento.\n\n"
            "Desenvolvido com pypdfium2.",
            parent=self.raiz,
        )


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada. Aceita um caminho de PDF como argumento."""
    argumentos = list(sys.argv[1:] if argv is None else argv)
    arquivo = argumentos[0] if argumentos else None

    raiz = tk.Tk()

    estilo = ttk.Style(raiz)
    if "vista" in estilo.theme_names():
        estilo.theme_use("vista")

    Aplicativo(raiz, arquivo)
    raiz.mainloop()
    return 0