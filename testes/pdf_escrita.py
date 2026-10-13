"""Escrita de PDF em Python puro, para gerar o arquivo de teste.

O PDFium lê PDF, mas não escreve. Para o ``exemplo.pdf`` não depender de
biblioteca nenhuma, este módulo monta o arquivo do zero: só a biblioteca
padrão é usada.

Cobre o necessário:
  * texto com as fontes base-14 Helvetica e Helvetica-Bold (sem embutir);
  * quebra de linha usando as larguras oficiais AFM, para o texto sair igual
    ao de um escritor de verdade;
  * retângulo de contorno;
  * ``/Rotate`` em página;
  * metadados.

O arquivo protegido por senha **não** é gerado aqui: ver ``criar_pdf_teste.py``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

# --------------------------------------------------------------------------- #
# Larguras oficiais das fontes base-14 (unidades/1000 do tamanho da fonte).
# Sem elas a quebra de linha sai diferente a cada renderer, e os testes que
# contam caracteres de uma linha ficariam instáveis.
# --------------------------------------------------------------------------- #

_HELV = (
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 "
    "556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 "
    "1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 "
    "667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 "
    "333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 "
    "556 556 333 500 278 556 500 722 500 500 500 334 260 334 584"
)

_HELV_BOLD = (
    "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 "
    "556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 "
    "975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 "
    "667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 "
    "333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 "
    "611 611 389 556 333 611 556 778 556 556 500 389 280 389 584"
)

# Caracteres acentuados que os fixtures usam. Para medir a largura, cada um
# vale a da letra base mais parecida — é aproximação, mas suficiente e, o que
# importa, estável: o mesmo texto quebra sempre no mesmo ponto.
_ACENTUADOS = {
    "á": "a", "à": "a", "â": "a", "ã": "a", "ä": "a",
    "ç": "c",
    "é": "e", "è": "e", "ê": "e", "ë": "e",
    "í": "i", "ì": "i", "î": "i", "ï": "i",
    "ó": "o", "ò": "o", "ô": "o", "õ": "o", "ö": "o",
    "ú": "u", "ù": "u", "û": "u", "ü": "u",
    "ñ": "n",
    "Á": "A", "À": "A", "Â": "A", "Ã": "A", "Ä": "A",
    "Ç": "C",
    "É": "E", "È": "E", "Ê": "E", "Ë": "E",
    "Í": "I", "Ì": "I", "Î": "I", "Ï": "I",
    "Ó": "O", "Ò": "O", "Ô": "O", "Õ": "O", "Ö": "O",
    "Ú": "U", "Ù": "U", "Û": "U", "Ü": "U",
    "Ñ": "N",
    "—": " ", "–": " ", "…": " ",
}

_ESPELHOS = {ord(k): v for k, v in _ACENTUADOS.items()}


def _tabela(texto: str) -> dict[str, int]:
    """Índica caractere -> largura, a partir dos números do AFM."""
    numeros = [int(n) for n in texto.split()]
    return {chr(32 + i): w for i, w in enumerate(numeros)}


LARGURAS = {
    "F1": _tabela(_HELV),
    "F2": _tabela(_HELV_BOLD),
}


def largura(texto: str, fonte: str = "F1", tamanho: float = 11.0) -> float:
    """Largura do texto em pontos, como o PDF viewer vai medir."""
    tabela = LARGURAS[fonte]
    total = 0
    for caractere in texto.translate(_ESPELHOS):
        total += tabela.get(caractere, tabela.get("n", 556))
    return total * tamanho / 1000.0


def quebrar(texto: str, limite: float, fonte: str = "F1", tamanho: float = 11.0) -> list[str]:
    """Quebra o texto em linhas que cabem em ``limite`` pontos."""
    linhas: list[str] = []
    atual = ""
    for palavra in texto.split():
        tentativa = f"{atual} {palavra}".strip()
        if atual and largura(tentativa, fonte, tamanho) > limite:
            linhas.append(atual)
            atual = palavra
        else:
            atual = tentativa
    if atual:
        linhas.append(atual)
    return linhas or [""]


# --------------------------------------------------------------------------- #
# Montagem do arquivo
# --------------------------------------------------------------------------- #


def _escapar(texto: str) -> bytes:
    """Escapa uma string para literal PDF e codifica em WinAnsi."""
    trocas = {"\\": r"\\", "(": r"\(", ")": r"\)", "\r": r"\r"}
    # WinAnsiEncoding tem posições próprias para estes; o Latin-1 não.
    winansi = {"—": "\x97", "–": "\x96", "…": "\x85", "“": "\x93",
               "”": "\x94", "‘": "\x91", "’": "\x92"}
    saida = []
    for caractere in texto:
        if caractere in trocas:
            saida.append(trocas[caractere])
        elif caractere in winansi:
            saida.append(winansi[caractere])
        elif ord(caractere) < 256:
            saida.append(caractere)
        else:
            saida.append("?")
    return "".join(saida).encode("latin-1", "replace")


def _literal(texto: str) -> str:
    """Versão em texto de um literal PDF, já escapado."""
    return _escapar(texto).decode("latin-1")


class Pagina:
    """Uma página A4 com o conteúdo acumulado.

    A coordenada ``y`` que esta classe recebe é medida **de cima para baixo**,
    como quem escreve o fixture espera. O espaço do PDF tem a origem embaixo à
    esquerda, então a conversão acontece aqui.
    """

    def __init__(self, largura: float = 595.0, altura: float = 842.0, rotacao: int = 0):
        self.largura = largura
        self.altura = altura
        self.rotacao = rotacao
        self.operacoes: list[str] = []

    def _de_baixo(self, y: float) -> float:
        return self.altura - y

    def texto(self, x: float, y: float, texto: str, *, fonte: str = "F1", tamanho: float = 11.0) -> None:
        self.operacoes.append(
            f"BT /{fonte} {tamanho} Tf 1 0 0 1 {x:.2f} {self._de_baixo(y):.2f} Tm ({_literal(texto)}) Tj ET"
        )

    def retangulo(self, x0: float, y0: float, x1: float, y1: float,
                  *, cor=(0.2, 0.4, 0.8), espessura: float = 1.0) -> None:
        r, g, b = cor
        # y0 vem de cima e é menor que y1; no espaço do PDF é o contrário.
        baixo = self._de_baixo(y1)
        self.operacoes.append(
            f"{r} {g} {b} RG {espessura} w {x0:.2f} {baixo:.2f} {x1 - x0:.2f} {y1 - y0:.2f} re S"
        )

    def conteudo(self) -> bytes:
        return ("\n".join(self.operacoes) + "\n").encode("latin-1", "replace")


class Documento:
    """Um PDF montado objeto a objeto, com xref no fim.

    Sem criptografia: o PDF protegido é versionado no repositório e apenas
    aberto pelos testes, ver ``criar_pdf_teste.py``.
    """

    def __init__(self):
        self.paginas: list[Pagina] = []
        self.titulo: str = ""
        self.autor: str = ""
        self.produtor: str = "criar_pdf_teste.py"

    def nova_pagina(self, largura: float = 595.0, altura: float = 842.0, rotacao: int = 0) -> Pagina:
        pagina = Pagina(largura, altura, rotacao)
        self.paginas.append(pagina)
        return pagina

    def _serializar(self, identificador: bytes) -> bytes:
        # Primeiro monta cada objeto como par (número, corpo). Só depois é
        # que dá para saber o deslocamento de cada um e escrever o xref.
        objetos: list[tuple[int, bytes]] = []

        # 1 catálogo, 2 páginas, 3 e 4 fontes; depois página+conteúdo por folha.
        ids_paginas = []
        proximo = 5
        for _ in self.paginas:
            ids_paginas.append(proximo)
            proximo += 2

        objetos.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
        objetos.append((
            2,
            ("<< /Type /Pages /Kids [" + " ".join(f"{i} 0 R" for i in ids_paginas)
             + f"] /Count {len(self.paginas)} >>").encode("latin-1"),
        ))
        objetos.append((3, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"))
        objetos.append((4, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"))

        numero_info = proximo
        for numero, pagina in zip(ids_paginas, self.paginas):
            dicionario = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pagina.largura:.0f} {pagina.altura:.0f}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {numero + 1} 0 R"
            )
            if pagina.rotacao:
                dicionario += f" /Rotate {pagina.rotacao}"
            objetos.append((numero, (dicionario + " >>").encode("latin-1")))

            conteudo = pagina.conteudo()
            objetos.append((
                numero + 1,
                f"<< /Length {len(conteudo)} >>\nstream\n".encode("latin-1") + conteudo + b"\nendstream",
            ))

        info = (
            f"<< /Title ({_literal(self.titulo)}) "
            f"/Author ({_literal(self.autor)}) "
            f"/Producer ({_literal(self.produtor)}) >>"
        ).encode("latin-1")
        objetos.append((numero_info, info))

        # Escreve cada objeto e anota onde ele começa.
        saida = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
        posicoes: dict[int, int] = {}
        for numero, corpo in objetos:
            posicoes[numero] = len(saida)
            saida += f"{numero} 0 obj\n".encode("ascii") + corpo + b"\nendobj\n"

        # xref: uma entrada por objeto, na ordem 0, 1, 2, ...
        maior = max(posicoes)
        xref = [f"xref\n0 {maior + 1}\n", "0000000000 65535 f \n"]
        for numero in range(1, maior + 1):
            pos = posicoes.get(numero)
            xref.append(f"{pos:010d} 00000 n \n" if pos is not None else "0000000000 65535 f \n")

        # O startxref aponta para o começo da tabela, que vem antes do trailer.
        inicio = len(saida)
        saida += "".join(xref).encode("ascii")

        # .hex() já devolve str; codificar de novo faria a f-string imprimir
        # "b'...'" dentro do trailer.
        id_pdf = identificador.hex()
        saida += (
            f"trailer\n<< /Size {maior + 1} /Root 1 0 R /Info {numero_info} 0 R "
            f"/ID [<{id_pdf}> <{id_pdf}>] >>\n"
        ).encode("latin-1")

        saida += f"startxref\n{inicio}\n%%EOF\n".encode("ascii")
        return bytes(saida)

    def salvar(self, caminho: Path) -> None:
        identificador = hashlib.md5(f"{caminho.name}{len(self.paginas)}".encode("utf-8")).digest()
        caminho.write_bytes(self._serializar(identificador))
