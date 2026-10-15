"""Widgets do EditePDF — camada 3 do design system.

Cada widget aqui consome só a camada semântica (`tema.tema_ativo`), nunca os
tokens crus nem valores embutidos. Assim um componente funciona nos dois temas
e a identidade vive em `tokens.py`/`tema.py`, não espalhada pelo código.

Componentes da interface (barra de ferramentas, barra de status, popover,
estado vazio) ficam em ``ui/`` — esses widgets são primitivos (botão, ícone)
e utilitários de estilo.
"""

from .botao import aplicar_estilos, botao, separador
from .icone import icone

__all__ = [
    "aplicar_estilos",
    "botao",
    "separador",
    "icone",
]

