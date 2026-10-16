"""Visualizador de páginas: rolagem contínua, zoom, seleção e realces.

Cada página é um ``Canvas`` próprio, criado só quando entra perto do campo de
visão e destruído quando sai. Assim um PDF de 5.000 páginas abre instantaneamente
e a memória fica limitada às páginas visíveis.
"""

from __future__ import annotations

import tkinter as tk
from bisect import bisect_right
from dataclasses import dataclass, field

from PIL import ImageTk

from .documento import ZOOM_MAXIMO, ZOOM_MINIMO, Documento, Ocorrencia
from .selecao import (
    Caixa,
    Selecao,
    montar_selecao,
    montar_texto,
    normalizar,
    palavra_em,
)
from editepdf.ui.estilos import tema

# Métricas estruturais de layout: não variam entre temas, vêm da escala de
# tokens via tema (camada 2). Componente nunca importa tokens direto (ds.md).
ESPACO_ENTRE_PAGINAS = tema.tema_ativo.espaco_entre_paginas
ESPACO_FUNDO = tema.tema_ativo.espaco_fundo

# Páginas montadas além do campo de visão, para o arraste não "piscar".
MARGEM = 2

# Páginas renderizadas por tique de ociosidade:Fewer work por vez = rolagem suave.
LOTE_RENDER = 2


@dataclass
class PaginaVista:
    """Uma página montada na tela."""

    indice: int
    tela: tk.Canvas
    item_imagem: int
    carregada: bool = False
    foto: ImageTk.PhotoImage | None = None
    itens_busca: list[int] = field(default_factory=list)
    itens_selecao: list[int] = field(default_factory=list)


class Visualizador(tk.Frame):
    """Área de leitura."""

    def __init__(self, master, *, ao_mudar_pagina=None, ao_aviso=None, ao_zoom=None,
                 ao_progresso=None):
        super().__init__(master, bg=tema.tema_ativo.palco)

        self._ao_mudar_pagina = ao_mudar_pagina or (lambda *_: None)
        self._ao_aviso = ao_aviso or (lambda mensagem: None)
        self._ao_zoom = ao_zoom or (lambda: None)
        self._ao_progresso = ao_progresso or (lambda _fracao: None)

        self.documento: Documento | None = None
        self.zoom = 1.0

        self._medidas: list[tuple[int, int]] = []
        self._posicoes: list[int] = []          # deslocamento Y de cada página
        self._altura_total = 0
        self._vistas: dict[int, PaginaVista] = {}

        self._realces: dict[int, list[tuple[Caixa, bool]]] = {}
        self._pagina_selecionada: int | None = None
        self._rects_selecao: list[Caixa] = []
        self._texto_selecionado = ""

        self._arrasto: tuple[int, float, float] | None = None
        self._banda: tuple[int, int] | None = None
        self._id_render: str | None = None
        self._id_pulso: str | None = None
        self._item_realce_atual: int | None = None
        self._realce_atual_pagina: int | None = None
        self._ultima_pagina_notificada = -1

        # "largura" e "pagina": o zoom se refaz sozinho quando a janela muda de
        # tamanho. "livre": o usuário escolheu um nível e ele é mantido.
        self.modo_zoom = "largura"

        # Primeiro ajuste de verdade depois de carregar: ele começa no topo do
        # documento em vez de preservar o ponto sob o cursor.
        self._ajuste_inicial_pendente = False

        self._montar_widgets()

    # ------------------------------------------------------------------ #
    # Montagem
    # ------------------------------------------------------------------ #

    def _montar_widgets(self) -> None:
        self._barra_y = tk.Scrollbar(self, orient=tk.VERTICAL, command=self._rolar_y)
        self._barra_y.grid(row=0, column=1, sticky="ns")

        self._barra_x = tk.Scrollbar(self, orient=tk.HORIZONTAL, command=self._rolar_x)
        self._barra_x.grid(row=1, column=0, sticky="ew")

        self._tela = tk.Canvas(self, bg=tema.tema_ativo.palco, highlightthickness=0, bd=0,
                               xscrollcommand=self._barra_x.set, yscrollcommand=self._barra_y.set)
        self._tela.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._fundo = tk.Frame(self._tela, bg=tema.tema_ativo.palco)
        self._janela = self._tela.create_window(0, 0, anchor=tk.NW, window=self._fundo)

        self._tela.bind("<Configure>", self._ao_redimensionar)
        self._tela.bind("<MouseWheel>", self._ao_roda)
        self._tela.bind("<Shift-MouseWheel>", self._ao_roda_horizontal)
        self._tela.bind("<Prior>", lambda _e: self.rolar(-1))
        self._tela.bind("<Next>", lambda _e: self.rolar(+1))

    # ------------------------------------------------------------------ #
    # Documento
    # ------------------------------------------------------------------ #

    def carregar(self, documento: Documento) -> None:
        """Aponta o visualizador para outro documento e mede todas as páginas."""
        self._limpar_selecao()
        self.limpar_realces()
        self._descartar_todas()

        self.documento = documento
        self._remedir()
        self._posicionar()
        self._tela.xview_moveto(0.0)
        self._tela.yview_moveto(0.0)
        self._garantir_visiveis()
        self._agendar_render()
        self._notificar_pagina(forcar=True)

        # Se a janela ainda não tem tamanho medido, o ajuste fica para o primeiro
        # <Configure>; senão, é feito agora.
        self.modo_zoom = "largura"
        if self._tela.winfo_width() > 200:
            self.ajustar_a_largura(manter_ponto=False)
        else:
            self._ajuste_inicial_pendente = True

    def fechar_documento(self) -> None:
        self._limpar_selecao()
        self.limpar_realces()
        self._descartar_todas()
        self.documento = None
        self._medidas = []
        self._posicoes = []
        self._altura_total = 0
        self._ultima_pagina_notificada = -1
        self._ajuste_inicial_pendente = False

    @property
    def total_paginas(self) -> int:
        return len(self._medidas)

    @property
    def pagina_atual(self) -> int:
        """Índice (base 0) da página no topo da tela."""
        if not self._posicoes:
            return 0
        y = self._tela.canvasy(0) + ESPACO_ENTRE_PAGINAS / 2
        i = bisect_right(self._posicoes, y) - 1
        return max(0, min(len(self._posicoes) - 1, i))

    # ------------------------------------------------------------------ #
    # Medidas e posicionamento
    # ------------------------------------------------------------------ #

    def _remedir(self) -> None:
        if self.documento is None:
            self._medidas = []
            self._posicoes = []
            self._altura_total = 0
            return

        self._medidas = [self.documento.tamanho(i, self.zoom) for i in range(self.documento.n_paginas)]
        posicoes = []
        y = ESPACO_ENTRE_PAGINAS
        for altura in (m[1] for m in self._medidas):
            posicoes.append(y)
            y += altura + ESPACO_ENTRE_PAGINAS
        self._posicoes = posicoes
        self._altura_total = y

    def _largura_util(self) -> int:
        return max(200, self._tela.winfo_width() - 2 * ESPACO_FUNDO)

    def _posicao_x(self, indice: int) -> int:
        largura_pagina = self._medidas[indice][0]
        return max(ESPACO_FUNDO, (self._largura_util() - largura_pagina) // 2)

    def _largura_total(self) -> int:
        if not self._medidas:
            return max(1, self._tela.winfo_width())
        return max(self._tela.winfo_width(),
                   max(m[0] for m in self._medidas) + 2 * ESPACO_FUNDO)

    def _posicionar(self) -> None:
        if not self._medidas:
            self._fundo.configure(width=max(1, self._tela.winfo_width()), height=1)
            self._tela.configure(scrollregion=(0, 0, 0, 0))
            return

        largura = self._largura_total()
        altura = max(1, self._altura_total)
        self._fundo.configure(width=largura, height=altura)
        self._tela.itemconfigure(self._janela, width=largura, height=altura)
        self._tela.configure(scrollregion=(0, 0, largura, altura))

        for indice, vista in self._vistas.items():
            vista.tela.place(x=self._posicao_x(indice), y=self._posicoes[indice])

    def remedir_geometria(self) -> None:
        """Refaz o layout depois que a geometria das páginas mudou.

        Ponto único de coerência com ``Documento``. Girar uma página troca a
        largura pela altura, o que muda a altura do documento inteiro, a
        posição de todas as páginas seguintes e o tamanho das telas já montadas
        — que ficariam com a proporção amassada se continuassem vivas.

        Só ``carregar`` e este método montam as telas do zero; ``definir_zoom``
        não serve, porque com o mesmo zoom ele retorna sem refazer nada.
        """
        if self.documento is None:
            return

        # Âncora: a página no topo da tela e quantos pixels dela estão à
        # mostra. Girar troca a altura das páginas acima, então voltar à mesma
        # posição em pixels mostraria outra página — o usuário perderia o lugar
        # no documento sem nenhum aviso.
        pagina = self.pagina_atual
        deslocamento = self._tela.canvasy(0) - self._posicoes[pagina] if self._posicoes else 0

        self._descartar_todas()
        self._remedir()
        self._posicionar()
        # _rolar_para encerra o serviço: cria as telas visíveis, agenda o
        # render e atualiza a barra de status e a de progresso.
        self._rolar_para(y=self._posicoes[pagina] + deslocamento)

    def girar(self, indices: list[int], angulo: int, *, relativo: bool = False) -> list[int]:
        """Gira as páginas indicadas e devolve as orientações finais.

        Operação de visualização: mexe só na memória do documento. Gravar é
        outro passo, explícito, em ``Documento.salvar`` — é o que mantém a
        rotação reversível e sem risco para o arquivo do usuário.
        """
        if self.documento is None or not indices:
            return []
        angulos = [self.documento.girar(i, angulo, relativo=relativo) for i in indices]
        self.remedir_geometria()
        return angulos

    # ------------------------------------------------------------------ #
    # Páginas visíveis (criação e descarte preguiçosos)
    # ------------------------------------------------------------------ #

    def _limites_visiveis(self) -> tuple[int, int]:
        if not self._posicoes:
            return (0, 0)

        altura_tela = max(1, self._tela.winfo_height())
        topo = self._tela.canvasy(0) - ESPACO_ENTRE_PAGINAS
        base = topo + altura_tela + ESPACO_ENTRE_PAGINAS

        inicio = bisect_right(self._posicoes, topo) - 1
        inicio = max(0, min(len(self._posicoes) - 1, inicio))

        fim = inicio
        while fim < len(self._posicoes) and self._posicoes[fim] <= base:
            fim += 1

        return inicio, max(inicio, min(fim, len(self._posicoes) - 1))

    def _garantir_visiveis(self) -> None:
        if not self._medidas:
            return

        primeiro, ultimo = self._limites_visiveis()
        limite_inf = max(0, primeiro - MARGEM)
        limite_sup = min(self.total_paginas - 1, ultimo + MARGEM)

        for indice in list(self._vistas):
            if indice < limite_inf or indice > limite_sup:
                self._descartar(indice)

        for indice in range(limite_inf, limite_sup + 1):
            if indice not in self._vistas:
                self._criar_vista(indice)

    def _criar_vista(self, indice: int) -> None:
        largura, altura = self._medidas[indice]
        # Cinza enquanto a página não é desenhada: branco daria a impressão
        # de que o conteúdo já carregou.
        tela = tk.Canvas(self._fundo, width=largura, height=altura, bg=tema.tema_ativo.aguardando,
                         highlightthickness=0, bd=0, takefocus=0)
        item = tela.create_image(0, 0, anchor=tk.NW)

        vista = PaginaVista(indice=indice, tela=tela, item_imagem=item)
        self._vistas[indice] = vista

        tela.place(x=self._posicao_x(indice), y=self._posicoes[indice])

        tela.bind("<Button-1>", lambda e, i=indice: self._arrastar_inicio(e, i))
        tela.bind("<B1-Motion>", self._arrastar_movimento)
        tela.bind("<ButtonRelease-1>", self._arrastar_fim)
        tela.bind("<Double-Button-1>", lambda e, i=indice: self._selecionar_palavra(e, i))

        self._desenhar_realces(indice)
        self._desenhar_selecao()

    def _descartar(self, indice: int) -> None:
        vista = self._vistas.pop(indice, None)
        if vista is None:
            return
        if self._banda is not None and self._banda[0] == indice:
            self._banda = None
            self._arrasto = None
        vista.tela.destroy()

    def _descartar_todas(self) -> None:
        for indice in list(self._vistas):
            self._descartar(indice)
        self._vistas.clear()
        self._banda = None
        self._arrasto = None

    # ------------------------------------------------------------------ #
    # Renderização
    # ------------------------------------------------------------------ #

    def _agendar_render(self) -> None:
        if self._id_render is not None:
            return
        self._id_render = self.after_idle(self._renderizar_lote)

    def _renderizar_lote(self) -> None:
        self._id_render = None
        if self.documento is None:
            return

        pendentes = [i for i in sorted(self._vistas) if not self._vistas[i].carregada]
        for indice in pendentes[:LOTE_RENDER]:
            # Se a janela fecha no meio do lote, os callbacks adiados ainda
            # podem disparar contra uma aplicação destruída.
            try:
                self._renderizar(indice)
            except tk.TclError:
                return

        if len(pendentes) > LOTE_RENDER:
            try:
                self._id_render = self.after(1, self._renderizar_lote)
            except tk.TclError:
                self._id_render = None

    def _renderizar(self, indice: int) -> None:
        vista = self._vistas.get(indice)
        if vista is None or self.documento is None:
            return

        try:
            imagem = self.documento.render(indice, self.zoom)
            vista.foto = ImageTk.PhotoImage(imagem)
        except Exception as erro:  # página problemática: segue sem quebrar
            self._falhar_render(vista, indice, erro)
            return

        try:
            vista.tela.itemconfigure(vista.item_imagem, image=vista.foto)
            vista.carregada = True
            self._desenhar_realces(indice)
            self._desenhar_selecao()
        except tk.TclError:
            # A tela desta página foi reciclada ou a janela fechou enquanto
            # renderizava. Não é erro de leitura: é só o desenho que perdeu
            # o destino.
            return

    def _falhar_render(self, vista, indice: int, erro: Exception) -> None:
        """Avise que a página não pôde ser desenhada, sem propagar erro.

        Este caminho roda dentro de um except: se ele próprio lançar, a
        exceção original se perde e o traceback aponta para cá em vez de
        apontar para a causa.
        """
        try:
            largura = max(50, vista.tela.winfo_width() - 40)
        except tk.TclError:
            largura = 300
        try:
            vista.tela.delete(vista.item_imagem)
            vista.tela.create_text(
                20, 20, anchor=tk.NW,
                text="Não foi possível desenhar esta página.",
                fill=tema.tema_ativo.erro, width=largura,
            )
            vista.carregada = True
        except tk.TclError:
            pass
        try:
            self._ao_aviso(f"Erro ao desenhar a página {indice + 1}: {erro}")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ #
    # Rolagem
    # ------------------------------------------------------------------ #

    def _rolar_y(self, *args) -> None:
        self._tela.yview(*args)
        self._depois_de_rolar()

    def _rolar_x(self, *args) -> None:
        self._tela.xview(*args)
        self._depois_de_rolar()

    def _ao_roda(self, evento) -> str:
        if evento.state & 0x0004:  # Ctrl + roda = zoom
            if evento.delta > 0:
                self.zoom_maior()
            else:
                self.zoom_menor()
            return "break"

        passos = -1 if evento.delta > 0 else 1
        self._tela.yview_scroll(passos * 3, "units")
        self._depois_de_rolar()
        return "break"

    def rolar(self, unidades: int) -> str:
        """Rola a área de leitura em ``unidades`` (usado por Page Up/Down)."""
        if not unidades:
            return "break"
        passo = unidades * max(1, self._tela.winfo_height() // 40)
        self._tela.yview_scroll(passo, "units")
        self._depois_de_rolar()
        return "break"

    def focar(self) -> None:
        """Dá o foco de volta à área de leitura (após usar a barra de busca)."""
        try:
            self._tela.focus_set()
        except tk.TclError:
            pass

    def cancelar_pendencias(self) -> None:
        """Cancela o lote de renderização agendado, se houver.

        A janela chama isto antes de se destruir. Deixar o ``after`` vivo
        significa um callback disparando contra uma aplicação destruída.
        """
        self._parar_render()
        self._parar_pulso()

    def destroy(self) -> None:
        """Cancela os laços pendentes antes de fechar os widgets."""
        self._parar_render()
        self._parar_pulso()
        super().destroy()

    def _parar_render(self) -> None:
        if self._id_render is not None:
            try:
                self.after_cancel(self._id_render)
            except tk.TclError:
                pass
            self._id_render = None

    def _parar_pulso(self) -> None:
        if self._id_pulso is not None:
            try:
                self.after_cancel(self._id_pulso)
            except tk.TclError:
                pass
            self._id_pulso = None

    def pulsar_realce_atual(self) -> None:
        """Pisca o destaque da ocorrência atual ao navegar, sutilmente.

        Lê o item a cada tique, porque um repinte (rolagem) recria o retângulo.
        Se o item sumir (página fora de vista), o pulso segue sem mexer nele —
        nunca levanta erro.
        """
        self._parar_pulso()
        normal = tema.tema_ativo.realce_ativo
        claro = tema.tema_ativo.realce_pulso
        passos = [(claro, 240), (normal, 160), (claro, 160), (normal, 0)]

        def proximo(passo: int = 0) -> None:
            if passo >= len(passos):
                self._id_pulso = None
                return
            cor, ms = passos[passo]
            if self._item_realce_atual is not None and self._realce_atual_pagina is not None:
                vista = self._vistas.get(self._realce_atual_pagina)
                if vista is not None:
                    try:
                        vista.tela.itemconfig(self._item_realce_atual, fill=cor)
                    except tk.TclError:
                        pass  # item ou canvas já destruído
            try:
                self._id_pulso = self.after(ms, lambda: proximo(passo + 1))
            except tk.TclError:
                self._id_pulso = None

        proximo(0)

    def _ao_roda_horizontal(self, evento) -> str:
        passos = -1 if evento.delta > 0 else 1
        self._tela.xview_scroll(passos * 3, "units")
        return "break"

    def _depois_de_rolar(self) -> None:
        self._garantir_visiveis()
        self._agendar_render()
        self._notificar_pagina()
        self._notificar_progresso()

    def _notificar_progresso(self) -> None:
        """Informa a fração lida (0..1) do documento, para a barra de progresso."""
        visivel = self._tela.winfo_height()
        if self._altura_total <= visivel or visivel <= 0:
            fracao = 0.0
        else:
            fracao = self._tela.canvasy(0) / (self._altura_total - visivel)
        self._ao_progresso(max(0.0, min(1.0, fracao)))

    def _rolar_para(self, x: float | None = None, y: float | None = None) -> None:
        # Atenção: no Tk, ``moveto(f)`` posiciona o topo em ``f * altura_total``
        # (e não ``f * área rolável``). O Tk só limita o final do documento.
        if y is not None:
            total = max(1, self._altura_total)
            self._tela.yview_moveto(max(0.0, min(1.0, y / total)))
        if x is not None:
            total = self._largura_total()
            if total <= self._tela.winfo_width():
                # Nada a rolar: uma página mais larga que a tela (paisagem,
                # por exemplo) define a largura do conteúdo, mas não obriga
                # a rolagem quando a página em si cabe na tela.
                self._tela.xview_moveto(0.0)
            else:
                self._tela.xview_moveto(max(0.0, min(1.0, x / max(1, total))))
        self._depois_de_rolar()

    def ir_para_pagina(self, indice: int) -> None:
        """Coloca o topo de uma página no topo da área de leitura."""
        if not self._posicoes:
            return
        indice = max(0, min(self.total_paginas - 1, indice))
        self._rolar_para(y=self._posicoes[indice])

    def ir_para_ocorrencia(self, ocorrencia: Ocorrencia) -> None:
        """Traz a ocorrência da busca para a área de leitura."""
        if self.documento is None or not self._posicoes:
            return
        self.ir_para_texto(ocorrencia.pagina,
                           self.documento.para_pixels(ocorrencia.pagina, ocorrencia.rect, self.zoom)[1])

    def ir_para_texto(self, pagina: int, y_na_pagina: float) -> None:
        """Mostra um ponto de uma página sem nunca rolar para fora dela.

        O texto fica logo abaixo do topo visível, e a rolagem nunca passa do
        início da própria página. É o que garante duas coisas ao mesmo tempo:
        o trecho aparece na tela *e* a barra de status continua apontando para
        a página que o contém.
        """
        if not self._posicoes:
            return
        pagina = max(0, min(self.total_paginas - 1, pagina))

        folga = ESPACO_ENTRE_PAGINAS + 8
        deslocamento = max(0.0, y_na_pagina - folga)

        self._rolar_para(y=self._posicoes[pagina] + deslocamento)

    def ir_para_primeiro(self) -> None:
        self.ir_para_pagina(0)

    def ir_para_ultimo(self) -> None:
        if self._medidas:
            self.ir_para_pagina(self.total_paginas - 1)

    def pagina_anterior(self) -> None:
        atual = self.pagina_atual
        if atual > 0:
            self.ir_para_pagina(atual - 1)

    def pagina_seguinte(self) -> None:
        if self.pagina_atual < self.total_paginas - 1:
            self.ir_para_pagina(self.pagina_atual + 1)

    def _ao_redimensionar(self, evento) -> None:
        if evento.widget is not self._tela:
            return

        # Nos modos automáticos, o zoom refaz o cálculo a cada mudança de
        # tamanho da janela.
        if self.documento is not None and self.modo_zoom in ("largura", "pagina"):
            manter = not self._ajuste_inicial_pendente
            self._ajuste_inicial_pendente = False
            if self.modo_zoom == "largura":
                self.ajustar_a_largura(manter_ponto=manter)
            else:
                self.ajustar_a_pagina(manter_ponto=manter)
            return

        self._posicionar()
        for indice in list(self._vistas):
            self._vistas[indice].tela.place(x=self._posicao_x(indice), y=self._posicoes[indice])
        self._garantir_visiveis()
        self._agendar_render()

    # ------------------------------------------------------------------ #
    # Zoom
    # ------------------------------------------------------------------ #

    def definir_zoom(self, novo: float, manter_ponto: bool = True) -> None:
        """Muda o zoom.

        Com ``manter_ponto`` (padrão), o ponto sob o centro da tela continua
        no mesmo lugar — é o que se espera ao aproximar ou afastar. Sem ele,
        a rolagem volta ao início, que é o certo ao abrir um documento.
        """
        if self.documento is None:
            self.zoom = novo
            return

        novo = max(ZOOM_MINIMO, min(ZOOM_MAXIMO, novo))
        if abs(novo - self.zoom) < 0.0005:
            return

        ax, ay = self._tela.winfo_width() / 2, self._tela.winfo_height() / 2
        pagina, dentro = self._localizar(self._tela.canvasx(ax), self._tela.canvasy(ay)) \
            if manter_ponto else (self.pagina_atual, (0.0, 0.0))

        self.zoom = novo
        # As páginas montadas têm o tamanho em pixels do zoom anterior:
        # precisam ser descartadas e recriadas, senão a imagem nova aparece
        # cortada dentro de um canvas velho.
        self._descartar_todas()
        self._remedir()
        self._posicionar()

        if manter_ponto:
            # Só vale manter a âncora na horizontal se a página for mais larga
            # que a tela. Caso contrário, a rolagem tiraria a página do lugar.
            precisa_scroll_x = self._medidas[pagina][0] > self._tela.winfo_width()
            self._rolar_para(
                x=(self._posicao_x(pagina) + dentro[0] * novo - ax) if precisa_scroll_x else None,
                y=self._posicoes[pagina] + dentro[1] * novo - ay,
            )
        else:
            self._rolar_para(y=0)

        self._ao_zoom()

    def zoom_maior(self) -> None:
        self.modo_zoom = "livre"
        self.definir_zoom(self.zoom * 1.25)

    def zoom_menor(self) -> None:
        self.modo_zoom = "livre"
        self.definir_zoom(self.zoom / 1.25)

    def ajustar_a_largura(self, manter_ponto: bool = True) -> None:
        """Faz a largura da página acompanhar a largura da janela."""
        if self.documento is None:
            return
        self.modo_zoom = "largura"
        largura = self.documento.dimensoes_pt()[self.pagina_atual][0]
        if largura > 0:
            self.definir_zoom(self._largura_util() / largura, manter_ponto)

    def ajustar_a_pagina(self, manter_ponto: bool = True) -> None:
        if self.documento is None:
            return
        self.modo_zoom = "pagina"
        largura, altura = self.documento.dimensoes_pt()[self.pagina_atual]
        if largura <= 0 or altura <= 0:
            return
        escala = min(self._largura_util() / largura,
                     max(1, self._tela.winfo_height() - 2 * ESPACO_ENTRE_PAGINAS) / altura)
        self.definir_zoom(escala, manter_ponto)

    def mostrar_tudo(self) -> None:
        """Menor zoom em que as páginas mais largas cabem na tela."""
        if self.documento is None or not self._medidas:
            return
        self.modo_zoom = "livre"
        mais_larga = max(self.documento.dimensoes_pt()[i][0]
                         for i in range(self.documento.n_paginas))
        if mais_larga > 0:
            self.definir_zoom(self._largura_util() / mais_larga)

    def _localizar(self, x: float, y: float) -> tuple[int, tuple[float, float]]:
        """Qual página contém o ponto e onde ele está dentro dela."""
        if not self._posicoes:
            return (0, (0.0, 0.0))
        i = bisect_right(self._posicoes, y) - 1
        i = max(0, min(len(self._posicoes) - 1, i))
        return i, (x - self._posicao_x(i), y - self._posicoes[i])

    def _notificar_pagina(self, forcar: bool = False) -> None:
        if not self._medidas:
            return
        atual = self.pagina_atual
        if atual != self._ultima_pagina_notificada or forcar:
            self._ultima_pagina_notificada = atual
            self._ao_mudar_pagina(atual)

    # ------------------------------------------------------------------ #
    # Seleção de texto
    # ------------------------------------------------------------------ #

    @property
    def texto_selecionado(self) -> str:
        return self._texto_selecionado

    @property
    def pagina_selecionada(self) -> int | None:
        return self._pagina_selecionada

    def _transformador(self, pagina: int):
        documento = self.documento
        zoom = self.zoom

        def transformar(palavra) -> Caixa:
            return documento.para_pixels(pagina, palavra, zoom)

        return transformar

    def _arrastar_inicio(self, evento, indice: int) -> None:
        vista = self._vistas.get(indice)
        if vista is None:
            return
        self._arrasto = (indice, evento.x, evento.y)
        self._limpar_selecao()
        self._banda = (indice, vista.tela.create_rectangle(
            evento.x, evento.y, evento.x, evento.y,
            outline=tema.tema_ativo.faixa, dash=(4, 3), width=1.5))

    def _arrastar_movimento(self, evento) -> None:
        if self._arrasto is None:
            return
        indice, x0, y0 = self._arrasto
        vista = self._vistas.get(indice)
        if vista is None:
            return

        if self._banda is not None and self._banda[0] == indice:
            vista.tela.coords(self._banda[1], x0, y0, evento.x, evento.y)

        # Arrastando para fora da página: rola a área de leitura.
        limite = vista.tela.winfo_height()
        if evento.y < 15:
            self._tela.yview_scroll(-1, "units")
            self._depois_de_rolar()
        elif evento.y > limite - 15:
            self._tela.yview_scroll(1, "units")
            self._depois_de_rolar()

    def _arrastar_fim(self, evento) -> str:
        if self._arrasto is None:
            return "break"
        indice, x0, y0 = self._arrasto
        self._arrasto = None
        self._remover_banda()

        if abs(evento.x - x0) < 4 and abs(evento.y - y0) < 4:
            # Toque simples sem arrastar: limpa a seleção.
            self._limpar_selecao()
            self._publicar_selecao("")
            return "break"

        selecao = self._selecionar_retangulo(indice, x0, y0, evento.x, evento.y)
        self._publicar_selecao(selecao.texto)
        return "break"

    def _selecionar_palavra(self, evento, indice: int) -> str:
        """Duplo clique seleciona a linha inteira."""
        if self.documento is None:
            return "break"
        palavras = self.documento.palavras(indice)
        if not palavras:
            self._ao_aviso("Esta página não tem texto selecionável (pode ser digitalizada).")
            return "break"

        alvo = palavra_em(palavras, self._transformador(indice), evento.x, evento.y)
        if alvo is None:
            self._limpar_selecao()
            self._publicar_selecao("")
            return "break"

        x0, y0, x1, y1 = self._transformador(indice)(palavras[alvo])
        linha = (palavras[alvo][5], palavras[alvo][6])
        limites = [p for p in palavras if (p[5], p[6]) == linha]
        selecao = self._selecionar_indices(indice, limites, (x0, y0, x1, y1))
        self._publicar_selecao(selecao.texto)
        return "break"

    def selecionar_pagina_inteira(self) -> str:
        """Seleciona todo o texto da página visível."""
        if self.documento is None:
            return "break"
        indice = self.pagina_atual
        palavras = self.documento.palavras(indice)
        if not palavras:
            self._ao_aviso("Esta página não tem texto selecionável (pode ser digitalizada).")
            return "break"
        selecao = self._selecionar_indices(indice, palavras, None)
        self._publicar_selecao(selecao.texto)
        return "break"

    def _selecionar_retangulo(self, indice, x0, y0, x1, y1) -> Selecao:
        if self.documento is None:
            return Selecao("", (), ())
        palavras = self.documento.palavras(indice)
        return self._selecionar_indices(
            indice, palavras, normalizar(x0, y0, x1, y1), por_retangulo=True
        )

    def _selecionar_indices(self, indice, palavras, caixa, por_retangulo: bool = False) -> Selecao:
        if self.documento is None:
            return Selecao("", (), ())

        transformar = self._transformador(indice)
        if por_retangulo:
            selecao = montar_selecao(palavras, transformar, caixa)
        else:
            indices = tuple(range(len(palavras)))
            selecao = Selecao(montar_texto(palavras, indices),
                              indices,
                              tuple(transformar(p) for p in palavras))

        if selecao:
            self._pagina_selecionada = indice
            self._rects_selecao = list(selecao.rects)
            self._desenhar_selecao()
        else:
            self._limpar_selecao()
        return selecao

    def limpar_selecao(self) -> None:
        """Descarta a seleção atual (sem avisar ninguém)."""
        self._limpar_selecao()
        self._publicar_selecao("")

    def _limpar_selecao(self) -> None:
        self._pagina_selecionada = None
        self._rects_selecao = []
        self._desenhar_selecao()

    def _remover_banda(self) -> None:
        if self._banda is None:
            return
        indice, item = self._banda
        self._banda = None
        vista = self._vistas.get(indice)
        if vista is not None:
            try:
                vista.tela.delete(item)
            except tk.TclError:
                pass

    def _desenhar_selecao(self, pagina: int | None = None) -> None:
        """Repinta os realces da seleção. Sem ``pagina``, repinta todas."""
        if pagina is None:
            for indice in list(self._vistas):
                self._desenhar_selecao(indice)
            return

        vista = self._vistas.get(pagina)
        if vista is None:
            return

        for item in vista.itens_selecao:
            try:
                vista.tela.delete(item)
            except tk.TclError:
                pass  # canvas já destruído durante o teardown
        vista.itens_selecao.clear()

        if self._pagina_selecionada != pagina:
            return

        self._pintar_selecao(vista)

    def _pintar_selecao(self, vista: PaginaVista) -> None:
        """Desenha a seleção na tela, por cima dos realces de busca."""
        for x0, y0, x1, y1 in self._rects_selecao:
            item = vista.tela.create_rectangle(
                x0, y0, x1, y1, fill=tema.tema_ativo.selecao,
                outline=tema.tema_ativo.selecao_borda, width=0.5)
            vista.itens_selecao.append(item)

    def _publicar_selecao(self, texto: str) -> None:
        self._texto_selecionado = texto
        if texto:
            self.copiar(texto)
            palavras = len(texto.split())
            plural = "s" if palavras != 1 else ""
            self._ao_aviso(f"{palavras} palavra{plural} copiada{plural} para a área de transferência.")

    def copiar(self, texto: str | None = None) -> bool:
        texto = self._texto_selecionado if texto is None else texto
        if not texto:
            return False
        try:
            self.clipboard_clear()
            self.clipboard_append(texto)
            # Em Windows o clipboard pertence ao processo; enquanto o leitor estiver
            # aberto, a cópia continua válida.
            self.update_idletasks()
        except tk.TclError:
            # Outro app travou o clipboard: avisa em vez de quebrar a seleção.
            self._ao_aviso("Não consegui acessar a área de transferência.")
            return False
        return True

    # ------------------------------------------------------------------ #
    # Realces da busca
    # ------------------------------------------------------------------ #

    def definir_realces(self, pagina: int, realces: list[tuple[Caixa, bool]]) -> None:
        self._realces[pagina] = list(realces)
        self._desenhar_realces(pagina)

    def limpar_realces(self) -> None:
        self._realces.clear()
        for indice in list(self._vistas):
            self._desenhar_realces(indice)

    def _desenhar_realces(self, indice: int) -> None:
        vista = self._vistas.get(indice)
        if vista is None:
            return

        for item in vista.itens_busca:
            try:
                vista.tela.delete(item)
            except tk.TclError:
                pass  # canvas já destruído durante o teardown
        vista.itens_busca.clear()
        self._item_realce_atual = None

        for caixa, eh_atual in self._realces.get(indice, ()):
            x0, y0, x1, y1 = caixa
            # Realce pontilhado: cobre a ocorrência sem esconder o texto.
            if eh_atual:
                item = vista.tela.create_rectangle(
                    x0, y0, x1, y1, fill=tema.tema_ativo.realce_ativo,
                    outline=tema.tema_ativo.realce_ativo_borda, width=1.5)
                # Guarda a referência para o pulso de navegação. Um repinte
                # recria o item, então o pulso lê este valor a cada tique.
                self._item_realce_atual = item
                self._realce_atual_pagina = indice
            else:
                item = vista.tela.create_rectangle(
                    x0, y0, x1, y1, fill=tema.tema_ativo.realce,
                    outline=tema.tema_ativo.realce_borda, width=0.8)
            vista.itens_busca.append(item)

        # A seleção do usuário fica acima dos realces de busca.
        if self._pagina_selecionada == indice:
            self._pintar_selecao(vista)

    # ------------------------------------------------------------------ #
    # Cola do clipboard sobre uma página
    # ------------------------------------------------------------------ #

    def colar(self) -> str:
        """Mostra o texto da área de transferência na página atual.

        Sem editor de anotações, Serve para conferir rapidamente se a cópia
        funcionou: o texto aparece destacado no lugar onde foi colado.
        """
        if self.documento is None:
            return "break"
        try:
            texto = self.clipboard_get()
        except tk.TclError:
            self._ao_aviso("A área de transferência está vazia.")
            return "break"

        texto = texto.strip()
        if not texto:
            self._ao_aviso("A área de transferência está vazia.")
            return "break"

        indice = self.pagina_atual

        # Procura um trecho já presente na página para colar por cima dele;
        # senão, escreve numa área livre logo abaixo do texto existente.
        alvo = self._achar_local(texto, indice)
        if alvo is None:
            self._ao_aviso("Não encontrei um lugar nesta página para mostrar o texto.")
            return "break"

        self._pagina_selecionada = indice
        self._rects_selecao = list(alvo)
        self._texto_selecionado = texto
        self._desenhar_selecao()
        self.ir_para_texto(indice, min(r[1] for r in alvo))
        self._ao_aviso(f"Texto colado ({len(texto)} caracteres).")
        return "break"

    def _achar_local(self, texto: str, indice: int) -> list[Caixa] | None:
        """Localiza onde o texto colado pode ser desenhado."""
        pagina_texto = self.documento.indice_texto(indice)
        palavras = self.documento.palavras(indice)
        if not pagina_texto.texto or not palavras:
            return None

        trecho = " ".join(texto.split()[:40])
        pos = pagina_texto.texto.find(trecho)
        if pos < 0:
            pos = pagina_texto.texto.find(texto.split()[0]) if texto.split() else -1
        if pos < 0:
            return None

        transformar = self._transformador(indice)
        return [transformar(palavras[i]) for i in pagina_texto.indices_das_palavras(pos, pos + 1)]