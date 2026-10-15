#!/usr/bin/env python3
"""EditePDF — ponto de entrada.

Uso:
    python main.py                (abre o último arquivo lido)
    python main.py contrato.pdf   (abre um arquivo específico)
"""

import sys
from pathlib import Path

# Só insere src/ no path se o pacote não estiver instalado. Num ambiente
# instalado (pip install -e .), o pacote já é importável e deixar o sys.path
# apontando para a árvore do código permitiria sequestrar o import caso essa
# pasta fosse gravável por outro usuário.
try:  # pragma: no cover - depende do ambiente de execução
    import editepdf  # noqa: F401
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from editepdf.core.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())