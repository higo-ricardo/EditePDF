"""Seleção de texto: transforma um retângulo arrastado pelo mouse em texto.

Trabalhamos em coordenadas de tela (pixels), porque é assim que o Tkinter
informa os eventos do mouse. Cada palavra do PDF tem suas coordenadas
originais; quem chama fornece a transformação para pixels.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

# Uma palavra do PDF: (x0, y0, x1, y1, texto, bloco, linha, ordem)
Palavra = tuple
Caixa = tuple[float, float, float, float]

Transformar = Callable[[Palavra], Caixa]


@dataclass(frozen=True)
class Selecao:
    """Trecho selecionado em uma página."""

    texto: str
    indices: tuple[int, ...]
    rects: tuple[Caixa, ...]

    def __bool__(self) -> bool:
        return bool(self.texto)


def normalizar(x0: float, y0: float, x1: float, y1: float) -> Caixa:
    """Garante canto superior-esquerdo primeiro, mesmo arrastando para trás."""
    return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def _intersecta(a: Caixa, b: Caixa) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def palavra_em(palavras: Sequence[Palavra], transformar: Transformar, x: float, y: float) -> int | None:
    """Índice da palavra sob o cursor, ou ``None``."""
    ponto = (x, y, x, y)
    for i, palavra in enumerate(palavras):
        if _intersecta(transformar(palavra), ponto):
            return i
    return None


def palavras_no_retangulo(
    palavras: Sequence[Palavra],
    transformar: Transformar,
    caixa: Caixa,
) -> list[int]:
    """Índices das palavras que tocam o retângulo, em ordem de leitura."""
    alvo = normalizar(*caixa)
    return [i for i, palavra in enumerate(palavras) if _intersecta(transformar(palavra), alvo)]


def montar_texto(palavras: Sequence[Palavra], indices: Sequence[int]) -> str:
    """Junta as palavras escolhidas respeitando quebras de linha e hifenização."""
    if not indices:
        return ""

    partes: list[str] = []
    chave_anterior: tuple[int, int] | None = None
    fim_anterior = ""

    for i in indices:
        palavra = palavras[i]
        texto = palavra[4]
        chave = (palavra[5], palavra[6])

        if chave_anterior is not None:
            if chave != chave_anterior:
                partes.append("\n")
            elif fim_anterior.endswith("-") and texto[:1].islower():
                # "admi-\nnistração" volta a ser "administração".
                partes[-1] = partes[-1][:-1]
            else:
                partes.append(" ")

        partes.append(texto)
        chave_anterior = chave
        fim_anterior = texto

    return "".join(partes)


def montar_selecao(
    palavras: Sequence[Palavra],
    transformar: Transformar,
    caixa: Caixa,
) -> Selecao:
    """Atalho: retângulo -> seleção completa (texto + índices + realces)."""
    indices = tuple(palavras_no_retangulo(palavras, transformar, caixa))
    texto = montar_texto(palavras, indices)
    rects = tuple(transformar(palavras[i]) for i in indices)
    return Selecao(texto, indices, rects)