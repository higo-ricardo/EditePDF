"""Gera o PDF de exemplo usado pelos testes.

Uso:  python testes/criar_pdf_teste.py

``exemplo.pdf`` é montado pelo ``pdf_escrita``, em Python puro: o PDFium lê
PDF, mas não escreve, e assim o arquivo de teste não depende de biblioteca
nenhuma.

``protegido.pdf`` (uma página com senha) **não é gerado aqui** — ele é
versionado no repositório, porque cifrar PDF exigiria implementar o esquema
padrão de segurança e o resultado não era lido pelo PDFium. Este script apenas
confere que ele continua se comportando.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from pdf_escrita import Documento, quebrar  # noqa: E402

SENHA = "segredo"

LOREM = (
    "O leitor de PDF foi criado para abrir documentos comuns, como contratos, "
    "artigos científicos e manuais de instruções. Esta página existe apenas "
    "para fornecer texto suficiente durante os testes de seleção e busca."
)


def criar_exemplo(destino: Path) -> None:
    """13 páginas: 12 de texto corrido e a última girada em 90 graus."""
    doc = Documento()
    margem, topo, util = 60.0, 90.0, 475.0

    for numero in range(1, 13):
        pagina = doc.nova_pagina()
        y = topo

        pagina.texto(margem, y, f"Documento de teste — página {numero}", fonte="F2", tamanho=20)
        y += 40

        for _ in range(6):
            for linha in quebrar(LOREM, util):
                pagina.texto(margem, y, linha)
                y += 18
            y += 12

        pagina.texto(margem, y + 20, "Palavra-chave: QUADRILATERO", fonte="F2", tamanho=11)
        pagina.retangulo(margem - 10, y - 5, margem + util, y + 32)

    # Página girada: confere o tratamento de coordenadas do visualizador.
    pagina = doc.nova_pagina(rotacao=90)
    pagina.texto(margem, topo, "Página rotacionada em 90 graus", fonte="F2", tamanho=18)
    pagina.texto(margem, topo + 40, LOREM)

    doc.titulo = "Documento de exemplo"
    doc.autor = "EditePDF"
    doc.salvar(destino)


def conferir_protegido(destino: Path) -> int:
    """Confere o arquivo protegido. Ele é versionado, não gerado aqui.

    Cifrar um PDF exige implementar o esquema padrão de segurança da
    ISO 32000-1. A implementação que fizemos aqui produzia arquivos
    corretos — conferimos /O, a chave e /U byte a byte contra o pypdf, e
    decifrámos os objetos à mão —, mas o PDFium não lia o resultado. Em vez
    de manter criptografia esperta e frágil, o arquivo vai pronto no
    repositório e os testes só o abrem.
    """
    import pypdfium2 as pdfium

    if not destino.exists():
        print(f"    protegido: {destino.name} não encontrado")
        print("      este arquivo é versionado; restaure-o com git checkout")
        return 1

    try:
        pdfium.PdfDocument(str(destino))
        print("    protegido: ABRIU sem senha (inesperado)")
        return 1
    except pdfium.PdfiumError:
        print("    protegido: recusa sem senha")

    pdf = pdfium.PdfDocument(str(destino), password=SENHA)
    print(f"    protegido: abre com a senha -> {pdf[0].get_textpage().get_text_range().strip()!r}")
    pdf.close()
    return 0


def conferir(exemplo: Path) -> int:
    """Abre os arquivos no PDFium, para não depender de inspeção manual."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(exemplo))
    print(f"  exemplo: {len(pdf)} páginas | título {pdf.get_metadata_dict().get('Title')!r}")
    print(f"    palavras na página 1: {len(pdf[0].get_textpage().get_text_range().split())}")
    print(f"    página 13 girada: {pdf[12].get_rotation()}° -> {pdf[12].get_size()}")
    pdf.close()
    return 0


def main() -> int:
    exemplo = RAIZ / "exemplo.pdf"
    protegido = RAIZ / "protegido.pdf"

    criar_exemplo(exemplo)
    print(f"Criado: {exemplo.name} ({exemplo.stat().st_size / 1024:.0f} KB, 13 páginas)")

    problema = conferir(exemplo)
    return problema or conferir_protegido(protegido)


if __name__ == "__main__":
    raise SystemExit(main())
