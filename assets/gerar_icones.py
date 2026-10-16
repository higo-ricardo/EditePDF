"""Gera os ícones do EditePDF a partir da arte-mestre.

Entradas e saídas (tudo em ``assets/``):

    editepdf-master.png   arte quadrada, com transparência — a FONTE
    editepdf.png          256x256, para Linux (hicolor, .desktop)
    editepdf.ico          multi-resolução (16..256), para o .exe

O ``.ico`` e o ``.png`` são **artefatos reproduzíveis** a partir do mestre; este
script guarda a receita no repositório, na mesma ideia do ``EditePDF.spec`` —
versionar a receita, não só a saída.

Se ``assets/editepdf-fonte.png`` existir (a arte crua, ainda com fundo), ele é
limpo primeiro: o fundo xadrez é removido por *flood fill* a partir das bordas,
de modo que só sai o que está **conectado à borda**. As linhas cinzas internas
do documento ficam, porque estão cercadas de branco e de verde escuro.

Uso:
    python assets/gerar_icones.py            # usa/atualiza a partir do fonte, se houver
    python assets/gerar_icones.py FONTE.png  # limpa esta fonte e regenera tudo
"""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
MESTRE = AQUI / "editepdf-master.png"
FONTE_PADRAO = AQUI / "editepdf-fonte.png"
PNG_SAIDA = AQUI / "editepdf.png"
ICO_SAIDA = AQUI / "editepdf.ico"

LADO_MESTRE = 1024
LADO_PNG = 256
# Tamanhos que o Windows usa em cada contexto (barra de tarefas, Alt+Tab,
# Explorador, atalho). 16 no .ico é obrigatório; 256 é o "extra grande".
TAMANHOS_ICO = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                (128, 128), (256, 256)]
MARGEM = 0.06  # respiro em volta da arte, para o ícone não encostar na borda


def limpar_fundo(imagem: Image.Image) -> Image.Image:
    """Torna transparente o fundo conectado às bordas (remove o xadrez).

    Um pixel é candidato a fundo se for **neutro** (canais próximos) e de
    luminosidade média — o que cobre os dois tons do xadrez. O preenchimento
    parte das bordas; o que não alcança a borda permanece.
    """
    rgb = imagem.convert("RGB")
    largura, altura = rgb.size
    px = rgb.load()

    def neutro(p: tuple[int, int, int]) -> bool:
        mx, mn = max(p), min(p)
        return (mx - mn) <= 24 and 100 <= mx <= 236

    visto = bytearray(largura * altura)
    fila: deque[tuple[int, int]] = deque()

    def semear(x: int, y: int) -> None:
        i = y * largura + x
        if not visto[i] and neutro(px[x, y]):
            visto[i] = 1
            fila.append((x, y))

    for x in range(largura):
        semear(x, 0)
        semear(x, altura - 1)
    for y in range(altura):
        semear(0, y)
        semear(largura - 1, y)

    while fila:
        x, y = fila.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < largura and 0 <= ny < altura:
                i = ny * largura + nx
                if not visto[i] and neutro(px[nx, ny]):
                    visto[i] = 1
                    fila.append((nx, ny))

    saida = rgb.convert("RGBA")
    op = saida.load()
    for y in range(altura):
        base = y * largura
        for x in range(largura):
            if visto[base + x]:
                op[x, y] = (0, 0, 0, 0)
    return saida


def preparar_mestre(imagem: Image.Image) -> Image.Image:
    """Recorta a margem transparente, centraliza com respiro e redimensiona."""
    caixa = imagem.getbbox()
    if caixa:
        imagem = imagem.crop(caixa)
    lado = max(imagem.size)
    respiro = round(lado * MARGEM)
    tela = Image.new("RGBA", (lado + 2 * respiro, lado + 2 * respiro),
                     (0, 0, 0, 0))
    tela.paste(imagem, ((tela.width - imagem.width) // 2,
                        (tela.height - imagem.height) // 2))
    return tela.resize((LADO_MESTRE, LADO_MESTRE), Image.Resampling.LANCZOS)


def exportar(mestre: Image.Image) -> None:
    """Escreve o .png (256) e o .ico multi-resolução a partir do mestre."""
    mestre.resize((LADO_PNG, LADO_PNG), Image.Resampling.LANCZOS).save(
        PNG_SAIDA, format="PNG", optimize=True)
    mestre.resize((LADO_PNG, LADO_PNG), Image.Resampling.LANCZOS).save(
        ICO_SAIDA, format="ICO", sizes=TAMANHOS_ICO)
    print(f"ok: {PNG_SAIDA.name} ({LADO_PNG}px) e {ICO_SAIDA.name} "
          f"({', '.join(str(s[0]) for s in TAMANHOS_ICO)})")


def main(argv: list[str]) -> int:
    fonte = Path(argv[1]) if len(argv) > 1 else FONTE_PADRAO
    if fonte.exists():
        print(f"limpando o fundo de {fonte.name} ...")
        mestre = preparar_mestre(limpar_fundo(Image.open(fonte)))
        mestre.save(MESTRE, format="PNG", optimize=True)
        print(f"ok: {MESTRE.name} ({LADO_MESTRE}px, transparencia)")
    elif MESTRE.exists():
        mestre = Image.open(MESTRE).convert("RGBA")
    else:
        print(f"erro: nao ha {MESTRE.name} nem {fonte.name}", file=sys.stderr)
        return 1
    exportar(mestre)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
