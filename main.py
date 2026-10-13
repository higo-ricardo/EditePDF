#!/usr/bin/env python3
"""EditePDF — ponto de entrada.

Uso:
    python main.py                (abre o último arquivo lido)
    python main.py contrato.pdf   (abre um arquivo específico)
"""

import sys
from pathlib import Path

# Permite executar o programa a partir de qualquer diretório.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from editepdf.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())