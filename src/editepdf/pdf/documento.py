"""Camada de acesso ao arquivo PDF, sobre o pypdfium2 (motor PDFium).

Responsabilidades:
  * abrir/fechar o documento (com suporte a senha);
  * renderizar páginas em imagens (com superamostragem para ficar nítido);
  * expor as palavras de uma página em coordenadas da página;
  * procurar texto e devolver os retângulos das ocorrências;
  * girar páginas e gravar o resultado em outro arquivo.

O giro é só de visualização: ``girar`` mexe na memória e ``salvar`` é quem
escreve no disco. São passos separados para que a rotação, que é instantânea e
descartável, nunca toque o arquivo do usuário por conta própria.

Convenção de coordenadas
------------------------
O PDFium devolve as caixas de caractere em coordenadas *não rotacionadas* da
página e com o eixo Y apontando **para cima**; a renderização, por outro lado,
já sai girada e com Y para baixo. Para que os realces caiam em cima do texto,
``transformacao()`` devolve a matriz que leva coordenadas de texto até pixels
da página na tela.

A normalização acontece já na extração: ``_extrair_palavras`` inverte o eixo Y
ao converter as caixas do PDFium, de modo que daqui para a frente tudo usa a
mesma convenção de antes (Y para baixo, página não girada).
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_raw
from PIL import Image

ZOOM_MINIMO = 0.1
ZOOM_MAXIMO = 10.0

# Teto de pixels por página renderizada (~120 MB de RGB). Evita que um PDF
# com páginas gigantes e zoom alto estoure a memória.
_LIMITE_PIXELS = 40_000_000

# Quantas páginas de texto ficam em cache (indice de busca / seleção).
_CACHE_PALAVRAS = 8

# Nº máximo de ocorrências devolvidas por busca (protege a interface).
_MAX_OCORRENCIAS = 5000

# Teto do termo de busca: um "Ctrl+V" de 1 MB viraria um regex de 1 MB
# varrendo todas as páginas. Corta na entrada.
_MAX_CHARS_TERMO = 200

# Teto de caracteres extraídos por página: sem isso um PDF fuzzado com
# 500k chars sem espaço vira 500k chamadas FFI get_charbox (travamento).
_MAX_CHARS_PAGINA = 200_000

# Duas palavras entram na mesma linha se a base delas diferir menos que isto
# (em pontos). Cobre variação de fontes e de baselines dentro de uma linha.
_TOLERANCIA_LINHA = 2.5

# Folga (em pontos) ao descartar texto que transborda da página. Pequena o
# bastante para não deixar passar palavra de fora, grande o bastante para
# não cortar acento ou rabinho que puxe um pouco do limite.
_FOLGA = 2.0

# Código de erro do PDFium quando o documento pede senha.
_ERRO_SENHA = pdfium_raw.FPDF_ERR_PASSWORD


class ErroSenha(Exception):
    """O PDF exige senha e ela não foi informada ou não confere."""


class ErroGravacao(Exception):
    """O PDF não pôde ser gravado (destino ocupado, sem permissão, disco cheio)."""


@dataclass(frozen=True)
class Rect:
    """Retângulo no espaço de texto da página (Y para baixo)."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0

    def __or__(self, outro: "Rect") -> "Rect":
        return Rect(
            min(self.x0, outro.x0), min(self.y0, outro.y0),
            max(self.x1, outro.x1), max(self.y1, outro.y1),
        )


@dataclass(frozen=True)
class Matriz:
    """Matriz afim ``x' = a*x + c*y + e`` / ``y' = b*x + d*y + f``."""

    a: float
    b: float
    c: float
    d: float
    e: float
    f: float


@dataclass(frozen=True)
class Ocorrencia:
    """Uma ocorrência de texto localizada no documento."""

    pagina: int
    rect: Rect

    def __repr__(self) -> str:  # pragma: no cover - apenas para depuração
        r = self.rect
        return f"Ocorrencia(pagina={self.pagina}, rect=({r.x0:.0f},{r.y0:.0f},{r.x1:.0f},{r.y1:.0f}))"


@dataclass
class _PaginaEmCache:
    """Palavras de uma página + índice de texto, guardado em memória."""

    palavras: list[tuple]
    indice: PaginaTexto | None = None

    def __post_init__(self) -> None:
        self.palavras.sort(key=lambda p: (p[5], p[6], p[7]))


class PaginaTexto:
    """Texto de uma página indexado por palavra, para busca e seleção.

    ``texto`` é a página remontada (palavras separadas por espaço ou
    quebra de linha) e ``mapa`` traduz posições do texto para palavras.
    """

    __slots__ = ("texto", "mapa", "_inicios")

    def __init__(self, texto: str, mapa: list[tuple[int, int, int]]):
        self.texto = texto
        self.mapa = mapa
        self._inicios = [m[0] for m in mapa]

    def indices_das_palavras(self, ini: int, fim: int) -> range | list[int]:
        """Índices das palavras que tocam o intervalo ``[ini, fim)``."""
        if not self.mapa:
            return []
        pos = bisect_right(self._inicios, ini) - 1
        if pos < 0:
            pos = 0
        total = len(self.mapa)
        while pos < total and self.mapa[pos][1] <= ini:
            pos += 1
        fim_lista = pos
        while fim_lista < total and self.mapa[fim_lista][0] < fim:
            fim_lista += 1
        return range(pos, fim_lista)


def _matriz_rotacao(rotacao: int, rect: Rect) -> Matriz:
    """Matriz que leva o texto (não girado) até a página como exibida.

    Mesma semântica do ``rotation_matrix`` do MuPDF, conferida contra ele.
    """
    x0, y0, x1, y1 = rect.x0, rect.y0, rect.x1, rect.y1
    if rotacao == 90:
        return Matriz(0.0, 1.0, -1.0, 0.0, x1, y0)
    if rotacao == 180:
        return Matriz(-1.0, 0.0, 0.0, -1.0, x1, y1)
    if rotacao == 270:
        return Matriz(0.0, -1.0, 1.0, 0.0, x0, y1)
    return Matriz(1.0, 0.0, 0.0, 1.0, -x0, -y0)


class Documento:
    """Um arquivo PDF aberto."""

    def __init__(self, caminho: str | Path, senha: str | None = None):
        self.caminho = str(Path(caminho).expanduser().resolve())
        self.nome = Path(self.caminho).name

        # O PDFium não expõe "o documento está protegido": ele simplesmente
        # recusa abrir. Senha errada e PDF corrompido chegam pelo mesmo
        # caminho, então separamos os dois pelo código de erro.
        try:
            doc = pdfium.PdfDocument(self.caminho, password=senha or None)
        except pdfium.PdfiumError as erro:
            if erro.err_code == _ERRO_SENHA:
                raise ErroSenha("O documento é protegido por senha.") from erro
            raise

        self._doc = doc
        try:
            self.n_paginas = len(doc)
        except Exception:
            doc.close()  # len() falhou (PDF malformado): não vaza o handle
            raise
        self._cache: OrderedDict[int, _PaginaEmCache] = OrderedDict()
        self._dimensoes: list[tuple[float, float]] | None = None

        if self.n_paginas == 0:
            self.fechar()
            raise ValueError("O arquivo não contém nenhuma página.")

    # ------------------------------------------------------------------ #
    # Ciclo de vida
    # ------------------------------------------------------------------ #

    def fechar(self) -> None:
        if getattr(self, "_doc", None) is not None:
            self._doc.close()
            self._doc = None

    @property
    def titulo(self) -> str:
        try:
            meta = self._doc.get_metadata_dict() or {}
        except Exception:  # metadados malformados não impedem a leitura
            meta = {}
        titulo = (meta.get("Title") or "").strip()
        # Metadado vem do arquivo: filtra controles/bidi que permitem
        # spoofing da barra de título (ex. "\n", U+202E) e limita o tamanho.
        titulo = "".join(c for c in titulo if c.isprintable()).strip()[:120]
        return titulo or Path(self.caminho).stem

    # ------------------------------------------------------------------ #
    # Geometria e coordenadas
    # ------------------------------------------------------------------ #

    def _page(self, indice: int):
        return self._doc[indice]

    def _rotacao(self, indice: int) -> int:
        return self._page(indice).get_rotation() % 360

    def rotacao(self, indice: int) -> int:
        """Orientação atual da página, em graus (0, 90, 180 ou 270)."""
        return self._rotacao(indice)

    def _tamanho_nao_rotacionado(self, indice: int) -> tuple[float, float]:
        """Largura e altura da página *antes* de aplicar a rotação.

        As caixas de caractere do PDFium vivem nesse espaço, então é ele que
        serve de base para inverter o eixo Y e para descartar o texto que
        transborda da página.
        """
        largura, altura = self._page(indice).get_size()  # já rotacionada
        if self._rotacao(indice) in (90, 270):
            return altura, largura
        return largura, altura

    def retangulo(self, indice: int) -> Rect:
        """Retângulo da página já no sistema exibido (com rotação)."""
        largura, altura = self._page(indice).get_size()
        return Rect(0.0, 0.0, largura, altura)

    def transformacao(self, indice: int, zoom: float) -> Matriz:
        """Matriz: coordenadas de texto -> pixels na tela (zoom aplicado).

        Atenção à ordem: giramos a página primeiro e só então escalamos para
        pixels.
        """
        giro = _matriz_rotacao(self._rotacao(indice), self.retangulo(indice))
        return Matriz(
            a=giro.a * zoom, b=giro.b * zoom,
            c=giro.c * zoom, d=giro.d * zoom,
            e=giro.e * zoom, f=giro.f * zoom,
        )

    def tamanho(self, indice: int, zoom: float) -> tuple[int, int]:
        """Dimensões da página renderizada, em pixels, para um dado zoom."""
        largura, altura = self.dimensoes_pt()[indice]
        return max(1, round(largura * zoom)), max(1, round(altura * zoom))

    def dimensoes_pt(self) -> list[tuple[float, float]]:
        """Largura e altura de cada página em pontos (com rotação), em cache.

        Usado para calcular o zoom de "ajustar à largura/página" sem precisar
        reler as páginas do disco a cada redimensionamento da janela.
        """
        if self._dimensoes is None:
            self._dimensoes = [self._page(i).get_size() for i in range(self.n_paginas)]
        return self._dimensoes

    def para_pixels(self, indice: int, rect, zoom: float) -> tuple[float, float, float, float]:
        """Converte um retângulo em coordenadas de texto para pixels da tela.

        Aceita um ``Rect`` ou uma tupla ``(x0, y0, x1, y1)``.
        """
        if isinstance(rect, Rect):
            x0, y0, x1, y1 = rect.x0, rect.y0, rect.x1, rect.y1
        else:
            x0, y0, x1, y1 = rect[0], rect[1], rect[2], rect[3]

        m = self.transformacao(indice, zoom)
        px0 = m.a * x0 + m.c * y0 + m.e
        py0 = m.b * x0 + m.d * y0 + m.f
        px1 = m.a * x1 + m.c * y1 + m.e
        py1 = m.b * x1 + m.d * y1 + m.f
        # Com giro de 90/270 graus os cantos se trocam; a ordem não importa
        # para desenhar, mas para testar interseção.
        return (min(px0, px1), min(py0, py1), max(px0, px1), max(py0, py1))

    # ------------------------------------------------------------------ #
    # Renderização
    # ------------------------------------------------------------------ #

    def render(self, indice: int, zoom: float) -> Image.Image:
        """Renderiza a página como imagem RGB no tamanho exato do zoom."""
        destino = self.tamanho(indice, zoom)

        # Teto absoluto no destino: página A0 com zoom 10x daria ~14k x 20k
        # px (~800 MB RGB) antes mesmo do resize. Encolhe o destino.
        pixels = destino[0] * destino[1]
        if pixels > _LIMITE_PIXELS:
            fator = (_LIMITE_PIXELS / pixels) ** 0.5
            destino = (max(1, int(destino[0] * fator)), max(1, int(destino[1] * fator)))

        # Superamostragem: renderiza acima do tamanho final e reduz com
        # LANCZOS, para o texto continuar nítido mesmo com zoom pequeno.
        escala = min(3.0, max(1.0, 1.6 / zoom))
        limite = (_LIMITE_PIXELS / max(1, destino[0] * destino[1])) ** 0.5
        escala = max(min(escala, limite), 0.05)

        # O render do PDFium já aplica a rotação da página, então a escala
        # precisa ser a do zoom final multiplicada pela superamostragem.
        bitmap = self._page(indice).render(scale=zoom * escala, may_draw_forms=False)
        try:
            imagem = bitmap.to_pil().convert("RGB")
        finally:
            bitmap.close()

        # Garante que a imagem tenha exatamente o tamanho do widget, mesmo
        # que o PDFium arredonde o bitmap para cima.
        if imagem.size != destino:
            imagem = imagem.resize(destino, Image.LANCZOS)
        return imagem

    # ------------------------------------------------------------------ #
    # Rotação e gravação
    # ------------------------------------------------------------------ #

    def girar(self, indice: int, angulo: int, *, relativo: bool = False) -> int:
        """Gira a página e devolve a orientação final, em graus.

        ``relativo=True`` soma ``angulo`` à orientação atual — é o que os botões
        girar à esquerda/direita usam, porque girar cinco vezes seguidas precisa
        dar 450 e não 90. ``relativo=False`` define a orientação final, que é o
        que o diálogo em lote usa: o PDFium documenta ``set_rotation`` como
        "absolute", e é a mesma escolha do PDF2ROTATE.

        O giro acontece só na memória. Nada toca o disco até ``salvar()``.
        """
        alvo = self._rotacao(indice) + angulo if relativo else angulo
        # /Rotate só existe em múltiplos de 90. Arredonda para o mais próximo
        # para não gravar um valor não conformante se alguém passar 45.
        alvo = int(round(alvo / 90.0)) * 90 % 360

        self._page(indice).set_rotation(alvo)

        # Girar 90/270 troca a largura pela altura, então a medida cacheada da
        # página ficou errada. Aqui não basta descartar o cache inteiro: girar
        # 5.000 páginas uma a uma reconstruiria a lista 5.000 vezes (25 milhões
        # de chamadas FFI). Só a entrada que mudou é refeita — O(1).
        #
        # Sem esta correção o defeito é visível, não sutil: render() dimensiona o
        # destino por tamanho() e reescalaria o bitmap já girado, amassando a
        # página (medido: 90° rendia 595x842 esticados em vez de 842x595).
        if self._dimensoes is not None:
            self._dimensoes[indice] = self._page(indice).get_size()
        return alvo

    def salvar(self, destino: str | Path) -> None:
        """Grava o documento em ``destino``, com os giros da sessão.

        Regrava o arquivo inteiro, então assinatura digital e carimbo de tempo
        não sobrevivem — quem chama precisa avisar isso, porque o usuário não tem
        como saber. A senha, ao contrário, é preservada pelo PDFium: o arquivo
        continua exigindo-a depois de gravado.
        """
        try:
            self._doc.save(str(Path(destino).expanduser()))
        except Exception as erro:
            raise ErroGravacao(f"Não foi possível gravar o arquivo: {erro}") from erro

    # ------------------------------------------------------------------ #
    # Texto
    # ------------------------------------------------------------------ #

    def palavras(self, indice: int) -> list[tuple]:
        """Palavras da página: ``(x0, y0, x1, y1, texto, bloco, linha, n)``."""
        return self._pagina_cache(indice).palavras

    def indice_texto(self, indice: int) -> PaginaTexto:
        """Texto remontado da página + mapa de posições -> palavras."""
        entrada = self._pagina_cache(indice)
        if entrada.indice is None:
            texto, mapa = _remontar(entrada.palavras)
            entrada.indice = PaginaTexto(texto, mapa)
        return entrada.indice

    def texto_da_pagina(self, indice: int) -> str:
        return self.indice_texto(indice).texto

    def _pagina_cache(self, indice: int) -> _PaginaEmCache:
        entrada = self._cache.get(indice)
        if entrada is not None:
            self._cache.move_to_end(indice)
            return entrada

        try:
            tamanho = self._tamanho_nao_rotacionado(indice)
            palavras = _extrair_palavras(self._page(indice), tamanho)
        except Exception:  # página corrompida: tratamos como sem texto
            palavras = []

        entrada = _PaginaEmCache(palavras)
        self._cache[indice] = entrada
        while len(self._cache) > _CACHE_PALAVRAS:
            self._cache.popitem(last=False)
        return entrada

    # ------------------------------------------------------------------ #
    # Busca
    # ------------------------------------------------------------------ #

    def buscar(
        self,
        termo: str,
        *,
        ignorar_maiusculas: bool = True,
        palavra_inteira: bool = False,
        limite_paginas: int | None = None,
        _offset: int = 0,
    ) -> list[Ocorrencia]:
        """Procura ``termo`` em todas as páginas e devolve os retângulos.

        ``limite_paginas`` / ``_offset`` permitem fatiar a busca: a interface usa
        isso para varrer o documento em pedaços e devolver o controle do
        ``mainloop`` entre eles, em vez de travar a janela por minutos num PDF
        de milhares de páginas.
        """
        termo = termo.strip()[:_MAX_CHARS_TERMO]
        if not termo:
            return []

        padrao = re.escape(termo)
        if palavra_inteira:
            padrao = r"(?<!\w)" + padrao + r"(?!\w)"
        flags = re.IGNORECASE if ignorar_maiusculas else 0
        regex = re.compile(padrao, flags)

        fim = self.n_paginas if limite_paginas is None else min(
            self.n_paginas, _offset + limite_paginas)
        achados: list[Ocorrencia] = []
        for indice in range(_offset, fim):
            pagina = self.indice_texto(indice)
            if not pagina.texto:
                continue
            palavras = self.palavras(indice)
            for achado in regex.finditer(pagina.texto):
                alvo = pagina.indices_das_palavras(achado.start(), achado.end())
                rect = _unir_rects(palavras[i] for i in alvo)
                if rect is not None:
                    achados.append(Ocorrencia(indice, rect))
                if len(achados) >= _MAX_OCORRENCIAS:
                    return achados
        return achados

    # ------------------------------------------------------------------ #
    # Navegação / conjuntos
    # ------------------------------------------------------------------ #

    def __len__(self) -> int:
        return self.n_paginas

    def __iter__(self) -> Iterator[int]:
        return iter(range(self.n_paginas))


def _extrair_palavras(pagina, tamanho: tuple[float, float]) -> list[tuple]:
    """Palavras da página a partir das caixas de caractere do PDFium.

    O PDFium entrega o texto corrido e a caixa de cada caractere, em espaço
    não rotacionado e com Y para cima. Aqui as caixas viram palavras (a
    partir dos trechos separados por espaço) e o Y é invertido para ficar na
    mesma convenção usada pelo resto do programa.

    O PDFium também devolve o texto que transborda da página — o MuPDF
    descarta. Sem o filtro aqui, a busca encontraria palavras invisíveis e
    o realce cairia em cima de papel em branco.
    """
    largura, altura = tamanho
    pagina_texto = pagina.get_textpage()
    try:
        texto = pagina_texto.get_text_range()
        total = len(texto)

        # PDF fuzzado / sem espaços pode ter 500k+ chars numa "palavra":
        # cada char viraria uma chamada FFI get_charbox. Trunca a extração.
        if total > _MAX_CHARS_PAGINA:
            texto = texto[:_MAX_CHARS_PAGINA]
            total = len(texto)

        palavras: list[tuple] = []
        linha = -1
        base_anterior: float | None = None
        ordem = 0
        i = 0

        while i < total:
            if texto[i].isspace():
                i += 1
                continue

            inicio = i
            while i < total and not texto[i].isspace():
                i += 1

            esquerda = direita = base = topo = None
            for k in range(inicio, i):
                l, b, r, t = pagina_texto.get_charbox(k)
                if l is None:
                    continue
                esquerda = l if esquerda is None else min(esquerda, l)
                direita = r if direita is None else max(direita, r)
                base = b if base is None else min(base, b)
                topo = t if topo is None else max(topo, t)

            if esquerda is None:
                continue

            # Inverte o eixo Y: o PDFium mede de baixo para cima.
            y0 = altura - topo
            y1 = altura - base

            if (esquerda < -_FOLGA or direita > largura + _FOLGA
                    or y1 < -_FOLGA or y0 > altura + _FOLGA):
                ordem += 1
                continue  # não cabe na página: o leitor não a vê inteira

            if base_anterior is None or abs(y0 - base_anterior) > _TOLERANCIA_LINHA:
                linha += 1
                base_anterior = y0

            palavras.append((esquerda, y0, direita, y1, texto[inicio:i], 0, linha, ordem))
            ordem += 1

        return palavras
    finally:
        pagina_texto.close()


def _remontar(palavras: list[tuple]) -> tuple[str, list[tuple[int, int, int]]]:
    """Junta as palavras em um texto corrido e mapeia offsets -> palavras."""
    pedacos: list[str] = []
    mapa: list[tuple[int, int, int]] = []
    pos = 0
    linha_anterior: tuple[int, int] | None = None
    fim_anterior = ""

    for i, palavra in enumerate(palavras):
        texto = palavra[4]
        chave = (palavra[5], palavra[6])

        if linha_anterior is None:
            separador = ""
        elif chave != linha_anterior:
            separador = "\n"
        elif fim_anterior.endswith("-") and texto[:1].islower():
            # Hifenização de fim de linha: "admi-\nnistração" -> "administração".
            pedacos[-1] = pedacos[-1][:-1]
            inicio, _, j = mapa[-1]
            mapa[-1] = (inicio, pos - 1, j)
            separador = ""
        else:
            separador = " "

        if separador:
            pedacos.append(separador)
            pos += len(separador)

        pedacos.append(texto)
        mapa.append((pos, pos + len(texto), i))
        pos += len(texto)
        fim_anterior = texto
        linha_anterior = chave

    return "".join(pedacos), mapa


def _unir_rects(palavras) -> Rect | None:
    """Retângulo envolvente de um conjunto de palavras."""
    uniao: Rect | None = None
    for palavra in palavras:
        r = Rect(palavra[0], palavra[1], palavra[2], palavra[3])
        uniao = r if uniao is None else (uniao | r)
    return uniao
