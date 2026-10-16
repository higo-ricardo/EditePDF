"""Janela principal do EditePDF: menus, barras, atalhos e integração."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from .abertura import abrir_protegido
from . import abertura
from .config import carregar, salvar, registrar_recente, caminho_config
from . import config
from ..ui import menus, dialogo, dica
from ..ui.estilos import tema
from ..pdf.busca import BarraBusca, MotorBusca
from ..ui.dialogo import mostrar_lista, pedir_giro, pedir_numero
from ..ui.dica import Dica
from ..pdf.documento import Documento, ErroGravacao
from ..pdf.visualizador import Visualizador
from ..widgets import aplicar_estilos
from ..ui.barra_ferramentas import BarraFerramentas
from ..ui.barra_status import BarraStatus
from ..ui.estado_vazio import EstadoVazio
from ..ui.popover_zoom import PopoverZoom

TITULO = "EditePDF"

# Busca fatiada: páginas por fatia e pausa entre elas (ms). Mantém a janela
# responsiva durante a varredura; pequeno o bastante para não haver atraso
# perceptível, grande o bastante para não virar overhead de agendamento.
_BUSCA_PAGINAS_POR_FATIA = 10
_BUSCA_INTERVALO_MS = 8

# Teto global de ocorrências mantidas na memória durante a busca.
_BUSCA_MAX_TOTAL = 50_000

FILTRO_ARQUIVOS = [
    ("Documentos PDF", "*.pdf"),
    ("Todos os arquivos", "*.*"),
]


class Aplicativo:
    """A janela do leitor."""

    def __init__(self, raiz: tk.Tk, arquivo_inicial: str | None = None,
                 estilo: ttk.Style | None = None):
        self.raiz = raiz
        self.config = config.carregar()

        # Aplica o tema salvo ANTES de montar qualquer widget: tudo lê as cores
        # de tema.tema_ativo na construção. self.tema guarda o tema ativo para
        # injetá-lo nos widgets (eles não lêem o global; o compositor decide).
        tema.usar_tema_por_nome(self.config.get("tema", "claro"))
        self.tema = tema.tema_ativo
        # Estado da reconstrução por troca de tema (ver main()).
        self._reiniciar = False
        self._reabrir: str | None = None
        self._sequencias_atalhos: list[str] = []

        self.documento: Documento | None = None
        self.motor = MotorBusca()
        self._dicas = Dica(raiz)
        self._id_busca: str | None = None
        self._id_aviso: str | None = None
        self._em_tela_cheia = False
        self._retomar_pendente: int | None = None

        # Estilos ttk do tema atual. Se um Style foi injetado (main()), reaplica
        # aqui; senão cria um próprio.
        self._estilo = estilo or ttk.Style(raiz)
        if estilo is None and "vista" in self._estilo.theme_names():
            self._estilo.theme_use("vista")
        aplicar_estilos(self._estilo, self.tema)

        self._ultimo_arquivo_salvo = self.config.get("ultimo_arquivo")
        try:
            self._pagina_salva = int(self.config.get("ultima_pagina") or 1)
        except (TypeError, ValueError):
            # config.json editado à mão com lixo: carregar() já valida, isto é
            # defesa em profundidade para nunca quebrar o arranque.
            self._pagina_salva = 1

        self._montar_interface()
        self._montar_menu()
        self._ligar_atalhos()
        self._restaurar_janela()
        self._montar_recentes()

        # Estado da busca em andamento (fatias). Mantido aqui para que a
        # janela não trave varrendo milhares de páginas de uma vez.
        self._busca_em_andamento = False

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
        self.raiz.configure(bg=tema.tema_ativo.superficie)
        self.raiz.minsize(620, 460)
        self.raiz.columnconfigure(0, weight=1)
        # Linha 0 = faixa de menus (montada em _montar_menu); 1 = toolbar.
        self.raiz.rowconfigure(3, weight=1)

        # O visualizador é criado antes da barra de ferramentas, porque os
        # botões chamam métodos dele.
        self.visualizador = Visualizador(
            self.raiz,
            ao_mudar_pagina=self._ao_mudar_pagina,
            ao_aviso=self.aviso,
            ao_zoom=self._ao_mudar_zoom,
            ao_progresso=self._ao_progresso,
        )
        self.visualizador.grid(row=3, column=0, sticky="nsew")

        # Barra de ferramentas: componente desacoplado; expõe as StringVars e
        # botões que o app consulta. O app apenas os re-referencia.
        self.barra_ferramentas = BarraFerramentas(
            self.raiz,
            tema=self.tema,
            dicas=self._dicas,
            ao_abrir=self.escolher_arquivo,
            ao_anterior=self.visualizador.pagina_anterior,
            ao_proximo=self.visualizador.pagina_seguinte,
            ao_zoom_menos=self.visualizador.zoom_menor,
            ao_zoom_maior=self.visualizador.zoom_maior,
            ao_buscar=self.abrir_busca,
            ao_abrir_zoom=self.abrir_popover_zoom,
        )
        self.barra_ferramentas.grid(row=1, column=0, sticky="ew")
        self.var_zoom = self.barra_ferramentas.var_zoom
        self.var_titulo = self.barra_ferramentas.var_titulo
        self.btn_anterior = self.barra_ferramentas.btn_anterior
        self.btn_proximo = self.barra_ferramentas.btn_proximo

        # Estado vazio: mesma célula do visualizador (row 3), trazido à frente
        # quando não há documento. Evita o vão cinza sem explicação.
        self.estado_vazio = EstadoVazio(self.raiz, tema=self.tema,
                                        ao_abrir=self.escolher_arquivo,
                                        dicas=self._dicas)
        self.estado_vazio.grid(row=3, column=0, sticky="nsew")

        # Popover de zoom: presets e modos, ancorado ao rótulo de zoom.
        self.popover_zoom = PopoverZoom(
            self.raiz,
            tema=self.tema,
            ao_preset=self.visualizador.definir_zoom,
            ao_ajustar_largura=self.visualizador.ajustar_a_largura,
            ao_ajustar_pagina=self.visualizador.ajustar_a_pagina,
            ao_mostrar_tudo=self.visualizador.mostrar_tudo,
        )

        self.barra_busca = BarraBusca(
            self.raiz,
            ao_ir_para=self._navegar_resultado,
            ao_fechar=self.fechar_busca,
            ao_texto_alterado=self._agendar_busca,
        )
        self.var_busca_visivel = tk.BooleanVar(value=False)

        self.barra_status = BarraStatus(
            self.raiz,
            tema=self.tema,
            ao_ir_pagina=self._ir_para_pagina_digitada,
            ao_sincronizar=self._sincronizar_pagina,
        )
        self.barra_status.grid(row=4, column=0, sticky="ew")
        self.var_pagina = self.barra_status.var_pagina
        self.var_total = self.barra_status.var_total
        self.var_mensagem = self.barra_status.var_mensagem
        self.var_recentes = self.barra_status.var_recentes
        self.entrada_pagina = self.barra_status.entrada_pagina

        # Barra de progresso de leitura: filete de 3px na base, cor de acento.
        # A fração vem do visualizador (ao_progresso).
        self._barra_progresso = tk.Canvas(self.raiz, height=3, bd=0,
                                          highlightthickness=0,
                                          bg=tema.tema_ativo.palco)
        self._barra_progresso.grid(row=5, column=0, sticky="ew")
        self._progresso_fracao = 0.0

    # ------------------------------------------------------------------ #
    # Menus
    # ------------------------------------------------------------------ #

    def _montar_menu(self) -> None:
        # A construção do menu mora em menus.montar_menu; este só delega.
        menus.montar_menu(self.raiz, self, self.tema)

    def _montar_recentes(self) -> None:
        menus.montar_recentes(self)

    def _limpar_recentes(self) -> None:
        menus.limpar_recentes(self)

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
            "<Alt-Shift-Left>": self.girar_esquerda,
            "<Alt-Shift-Right>": self.girar_direita,
            # Com Shift, o Tk casa o keysym em maiúscula: "Ctrl+Shift-s" nunca dispararia
# (medido por event_generate), enquanto "Ctrl+Shift-S" dispara.
"<Control-Shift-R>": self.girar_paginas,
            "<Control-Shift-S>": self.salvar_como,
            "<Escape>": self._tecla_escape,
        }
        for sequencia, acao in atalhos.items():
            self.raiz.bind_all(sequencia, self._atalho(acao))
        # Guarda as sequências: bind_all vive no bindtag "all", que sobrevive à
        # destruição dos widgets. Na reconstrução por troca de tema é preciso
        # desligá-las, senão os atalhos ficam duplicados.
        self._sequencias_atalhos = list(atalhos.keys())

    def _desligar_atalhos(self) -> None:
        """Remove os atalhos globais (bind_all) antes de reconstruir a janela."""
        for sequencia in self._sequencias_atalhos:
            try:
                self.raiz.unbind_all(sequencia)
            except tk.TclError:
                pass
        self._sequencias_atalhos = []

    def _tecla_escape(self) -> None:
        if self.var_busca_visivel.get():
            self.fechar_busca()
        else:
            self.visualizador.limpar_selecao()

    # ------------------------------------------------------------------ #
    # Abrir, fechar e estado
    # ------------------------------------------------------------------ #

    def escolher_arquivo(self) -> None:
        brutos = self.config.get("recentes", [])
        if not isinstance(brutos, list):
            brutos = []
        recentes = [c for c in brutos if isinstance(c, str) and Path(c).exists()]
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
        # documento.titulo já vem filtrado de caracteres de controle/bidi na
        # camada do PDF (Documento._ler_titulo).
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
        self.estado_vazio.esconder()
        return True

    def _abrir_com_senha(self, caminho: Path) -> Documento | None:
        # O fluxo de senha (limite de tentativas, mensagens) mora em abertura.
        return abertura.abrir_protegido(self.raiz, caminho)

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
        self._reiniciar = False
        self._encerrar_documento()
        self._cancelar_temporizadores()
        config.salvar(self.config)
        self.raiz.destroy()

    # ------------------------------------------------------------------ #
    # Tema (P2): troca claro/escuro reconstruindo a janela
    # ------------------------------------------------------------------ #

    def trocar_tema(self, nome: str) -> None:
        """Salva o tema e sinaliza reconstrução. ``main()`` remonta a janela.

        Não repinta no lugar: os widgets leem as cores na construção, e o
        ``bind_all`` dos atalhos precisa ser refeito. Reconstruir é mais seguro
        que caminhar a árvore de widgets.
        """
        if nome == self.config.get("tema") and self._reiniciar is False and self.documento is None:
            return
        self.config["tema"] = nome
        self._var_tema.set(nome)
        # Guarda geometria + documento + página para a janela nova restaurar.
        self._salvar_estado()
        config.salvar(self.config)
        self._reabrir = self.documento.caminho if self.documento else None
        self._reiniciar = True
        # quit() sai do mainloop SEM destruir o interpretador — permite remontar
        # na mesma raiz. (destroy() mataria a janela de vez.)
        self.raiz.quit()

    def _desmontar(self) -> None:
        """Desliga atalhos globais e destrói os widgets, para remontar do zero."""
        self._desligar_atalhos()
        try:
            self.raiz.config(menu=None)
        except tk.TclError:
            pass
        for widget in (self.popover_zoom,):
            try:
                widget.destroy()
            except tk.TclError:
                pass
        for filho in self.raiz.winfo_children():
            try:
                filho.destroy()
            except tk.TclError:
                pass

    def _cancelar_temporizadores(self) -> None:
        # A busca fatiada depende de várias fatias encadeadas; sem esta bandeira
        # uma fatia já agendada tentaria varrer um documento fechado.
        self._busca_em_andamento = False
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
        janela = self.config.get("janela")
        if not isinstance(janela, dict):
            janela = {}
        tela_larg, tela_alt = self.raiz.winfo_screenwidth(), self.raiz.winfo_screenheight()

        # int() com try: config.json editado à mão nunca pode quebrar o arranque.
        try:
            largura = int(janela.get("largura") or 1100)
        except (TypeError, ValueError):
            largura = 1100
        try:
            altura = int(janela.get("altura") or 820)
        except (TypeError, ValueError):
            altura = 820
        largura = max(620, min(largura, tela_larg - 80))
        altura = max(460, min(altura, tela_alt - 80))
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
        try:
            self._pagina_salva = int(self.config.get("ultima_pagina") or 1)
        except (TypeError, ValueError):
            self._pagina_salva = 1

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
            self.barra_busca.grid(row=2, column=0, sticky="ew")
        self.barra_busca.focar()

    def fechar_busca(self) -> None:
        if self._id_busca is not None:
            try:
                self.raiz.after_cancel(self._id_busca)
            except tk.TclError:
                pass  # janela já destruída: nada a cancelar
            self._id_busca = None
        self._busca_em_andamento = False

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
        self.motor.limpar()
        # Limpa os realces da busca anterior antes de varrer tudo de novo:
        # sem isso, páginas que não têm ocorrência do termo novo ficariam com
        # o retângulo amarelo do termo antigo.
        self.visualizador.limpar_realces()

        termo = self.barra_busca.termo
        self.motor.termo = termo
        if not termo or self.documento is None:
            self._busca_em_andamento = False
            self.barra_busca.mostrar_resultado(0, -1)
            return

        # Busca fatiada: um pedaço por tique de ``after``. Cada fatia devolve o
        # controle do mainloop, então a janela continua rolando e redesenha
        # durante a varredura — um PDF de 2000 páginas não congela a interface.
        self._busca_em_andamento = True
        self._busca_opcoes = (
            self.barra_busca.var_ignorar.get(),
            self.barra_busca.var_inteira.get(),
        )
        self._continuar_busca(0)

    def _continuar_busca(self, offset: int) -> None:
        self._id_busca = None
        if not self._busca_em_andamento or self.documento is None:
            return

        ignorar, inteira = self._busca_opcoes
        termo = self.motor.termo
        total_paginas = self.documento.n_paginas

        achados = self.documento.buscar(
            termo,
            ignorar_maiusculas=ignorar,
            palavra_inteira=inteira,
            limite_paginas=_BUSCA_PAGINAS_POR_FATIA,
            _offset=offset,
        )
        if achados:
            self.motor.resultados.extend(achados)
            for ocorrencia in achados:
                self.motor._por_pagina.setdefault(ocorrencia.pagina, []).append(ocorrencia)
            if self.motor.posicao < 0:
                self.motor.posicao = 0

        proximo = offset + _BUSCA_PAGINAS_POR_FATIA
        self.barra_busca.mostrar_resultado(self.motor.total, self.motor.posicao)

        if proximo < total_paginas and len(self.motor.resultados) < _BUSCA_MAX_TOTAL:
            self._id_busca = self.raiz.after(_BUSCA_INTERVALO_MS,
                                             lambda: self._continuar_busca(proximo))
            return

        self._busca_em_andamento = False
        self._pintar_todos_os_realces()
        self.barra_busca.mostrar_resultado(self.motor.total, self.motor.posicao)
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
        self.visualizador.pulsar_realce_atual()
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

    # ------------------------------------------------------------------ #
    # Rotação e gravação
    # ------------------------------------------------------------------ #

    def _exigir_documento(self) -> bool:
        if self.documento is None:
            self.aviso("Abra um documento primeiro.")
            return False
        return True

    def girar_esquerda(self) -> None:
        self._girar_rapido(-90)

    def girar_direita(self) -> None:
        self._girar_rapido(+90)

    def _girar_rapido(self, delta: int) -> None:
        """Giro relativo na página do topo — o que o botão de giro faz.

        Relativo e não absoluto porque o usuário pode apertar cinco vezes:
        somar é o que dá 450 em vez de 90 e matcher o que ele esperava.
        """
        if not self._exigir_documento():
            return
        pagina = self.visualizador.pagina_atual
        angulo = self.visualizador.girar([pagina], delta, relativo=True)[0]
        self.aviso(f"Página {pagina + 1} girada para {angulo}°.")

    def girar_paginas(self) -> None:
        """Giro em lote: ângulo absoluto e páginas escolhidas, num só diálogo."""
        if not self._exigir_documento():
            return

        atual = self.visualizador.pagina_atual
        resposta = pedir_giro(
            self.raiz, self.documento.n_paginas, self.documento.rotacao(atual))
        if resposta is None:
            return

        angulo, indices = resposta
        self.visualizador.girar(indices, angulo)
        alvo = "página" if len(indices) == 1 else "páginas"
        self.aviso(f"{len(indices)} {alvo} na orientação {angulo}°.")

    def salvar_como(self) -> None:
        """Grava uma cópia do documento como ele está na tela.

        A rotação é só visual: o disco só muda aqui, e só porque o usuário
        pediu — é isso que mantém o giro instantâneo, reversível e sem risco.
        Salvar reescreve o PDF inteiro, então assinatura digital e carimbo de
        tempo não sobrevivem; a confirmação diz isso, porque o usuário não tem
        como saber sozinho.
        """
        if not self._exigir_documento():
            return

        origem = Path(self.documento.caminho)
        caminho = filedialog.asksaveasfilename(
            title="Salvar cópia como",
            initialdir=str(origem.parent),
            initialfile=f"{origem.stem}-girado.pdf",
            defaultextension=".pdf",
            filetypes=FILTRO_ARQUIVOS,
        )
        if not caminho:
            return

        destino = Path(caminho)
        avisos = []
        if destino.exists():
            # Caminho de Windows não distingue maiúsculas; sem o lower(), o
            # arquivo que está aberto passa por outro e o aviso some.
            mesmo = str(destino.resolve()).lower() == str(origem).lower()
            extra = " É o arquivo que está aberto." if mesmo else ""
            avisos.append(f"“{destino.name}” já existe e será substituído.{extra}")
        avisos.append(
            "Salvar reescreve o PDF inteiro: assinatura digital e carimbo de tempo "
            "não sobrevivem. O texto, as imagens e a senha são mantidos.")

        if not messagebox.askyesno(
            "Salvar a cópia?",
            "\n\n".join(avisos) + f"\n\nGravar em:\n{destino}",
            parent=self.raiz,
        ):
            return

        try:
            self.documento.salvar(destino)
        except ErroGravacao as erro:
            messagebox.showerror("Não foi possível salvar", str(erro), parent=self.raiz)
            return
        self.aviso(f"Salvo em {destino.name}.")

    def aviso(self, mensagem: str) -> None:
        """Mostra uma mensagem temporária na barra de status."""
        self.var_mensagem.set(mensagem)
        if self._id_aviso is not None:
            self.raiz.after_cancel(self._id_aviso)
        self._id_aviso = self.raiz.after(4000, lambda: self.var_mensagem.set(""))

    def _atualizar_tudo(self) -> None:
        self._ao_mudar_pagina(self.visualizador.pagina_atual)
        self.var_zoom.set(f"{self.visualizador.zoom * 100:.0f}%")
        # Sem documento, a cartela de boas-vindas assume a área de leitura.
        if self.documento is None:
            self.estado_vazio.mostrar()
        else:
            self.estado_vazio.esconder()

    def abrir_popover_zoom(self, rotulo) -> None:
        """Abre/fecha o popover de zoom ancorado ao rótulo."""
        self.popover_zoom.alternar(rotulo)

    def _ao_progresso(self, fracao: float) -> None:
        """Redesenha a barra de progresso de leitura (0..1)."""
        if fracao == self._progresso_fracao:
            return
        self._progresso_fracao = fracao
        try:
            self._barra_progresso.delete("all")
            largura = self._barra_progresso.winfo_width()
        except tk.TclError:
            return
        if largura > 1 and fracao > 0:
            self._barra_progresso.create_rectangle(
                0, 0, max(2, largura * fracao), 3,
                fill=tema.tema_ativo.acento, width=0)

    # ------------------------------------------------------------------ #
    # Ajuda
    # ------------------------------------------------------------------ #

    def mostrar_atalhos(self) -> None:
        mostrar_lista(self.raiz, "Atalhos de teclado", menus.ATALHOS)

    def mostrar_sobre(self) -> None:
        from .. import __version__

        # O credito ao FreeType nao e cortesia: a Clasula 2 do FTL (em
        # licenses/FreeType-FTL.txt) exige que a redistribuicao em binario
        # declare, na documentacao, que o software se baseia em parte no
        # trabalho do FreeType Team — e a secao "Introduction" pede o credito
        # em "your documentation". Este dialogo e a documentacao visivel ao
        # usuario final.
        #
        # O CNPJ abaixo e um PLACEHOLDER (padrao 12.345.678/0001-95, escolhido
        # por ser obviamente ficticio). Deve ser trocado pelo CNPJ real da
        # AltCode Solucoes Digitais LTDA antes de qualquer distribuicao.
        messagebox.showinfo(
            f"Sobre o {TITULO}",
            f"{TITULO} {__version__}\n\n"
            "Um leitor de PDF simples, escrito em Python com Tkinter.\n"
            "Navegue, amplie, busque e copie texto do documento.\n\n"
            "Desenvolvido com pypdfium2 (PDFium).\n\n"
            "© 2026 AltCode Soluções Digitais LTDA\n"
            "CNPJ 12.345.678/0001-95\n\n"
            "Este programa usa, em parte, o trabalho do FreeType Team.\n"
            "Portions of this software are copyright\n"
            "© The FreeType Project (https://freetype.org).\n"
            "All rights reserved.",
            parent=self.raiz,
        )


def autoteste(caminho: str) -> int:
    """Verificação headless do motor congelado, sem criar janela.

    Abre o PDF, extrai o texto e rasteriza a 1ª página. Existe porque, no
    formato onefile, o ``pdfium.dll`` (ou ``libpdfium.so``) viaja *dentro* do
    pacote e não aparece em ``build/`` — a única prova confiável de que o
    empacotamento deu certo é rodar o próprio binário. Devolve 0 em sucesso;
    o código de retorno vira o do processo (o ``.exe`` é ``console=False``,
    então o CI não vê stdout, só o exit code).

    Códigos: 0 ok · 1 não abriu · 2 sem páginas · 3 não rasterizou.
    """
    from ..pdf.documento import Documento

    try:
        documento = Documento(caminho)
    except Exception:  # noqa: BLE001 - qualquer falha de abertura reprova
        return 1
    try:
        if len(documento) < 1:
            return 2
        try:
            documento.render(0, 1.0)
        except Exception:  # noqa: BLE001 - falha de rasterização reprova
            return 3
    finally:
        documento.fechar()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada. Aceita um caminho de PDF como argumento.

    Fica num laço para permitir a troca de tema: ``trocar_tema`` sinaliza
    reconstrução e sai do mainloop com ``quit()`` (sem destruir o interpretador),
    e aqui a janela é remontada na mesma raiz com o tema novo.

    ``--autoteste ARQUIVO`` roda o teste headless acima e sai sem abrir a janela.
    """
    argumentos = list(sys.argv[1:] if argv is None else argv)

    if argumentos and argumentos[0] == "--autoteste":
        if len(argumentos) < 2:
            return 2
        return autoteste(argumentos[1])

    arquivo = argumentos[0] if argumentos else None

    raiz = tk.Tk()

    estilo = ttk.Style(raiz)
    if "vista" in estilo.theme_names():
        estilo.theme_use("vista")

    while True:
        # Aplicativo aplica o tema salvo e reaplica os estilos ttk (aplicar_estilos
        # já cobre o cromo raiz "."), então cada volta do laço nasce com o tema certo.
        app = Aplicativo(raiz, arquivo, estilo=estilo)
        raiz.mainloop()
        if not app._reiniciar:
            return 0
        reabrir = app._reabrir
        app._desmontar()
        arquivo = reabrir