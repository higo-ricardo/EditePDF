"""Preferências e estado do programa, guardados em JSON entre execuções."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

LIMITE_RECENTES = 8

_PADRAO: dict = {
    "recentes": [],
    "ultimo_arquivo": None,
    "ultima_pagina": 1,
    "tema": "escuro",
    "janela": {"largura": 1100, "altura": 820, "x": None, "y": None},
}

# Temas aceitos em config["tema"] (ver editepdf.tema).
TEMAS_VALIDOS = ("claro", "escuro")


def pasta_config() -> Path:
    base = os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "EditePDF"


def caminho_config() -> Path:
    return pasta_config() / "config.json"


def _inteiro(valor, padrao: int, minimo: int, maximo: int) -> int:
    """Converte sem quebrar: qualquer lixo volta ao padrão (anti-DoS de config)."""
    try:
        numero = int(valor)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return padrao
    return max(minimo, min(numero, maximo))


def carregar() -> dict:
    """Lê as preferências; devolve as padrão se o arquivo não existir ou estiver ruim."""
    config = copy.deepcopy(_PADRAO)
    try:
        with caminho_config().open("r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return config

    if not isinstance(dados, dict):
        return config

    recentes = dados.get("recentes")
    if isinstance(recentes, list):
        config["recentes"] = [c for c in recentes if isinstance(c, str)][:LIMITE_RECENTES]
    # Qualquer outro tipo (str, dict, None...) é descartado: mantém o padrão [].

    ultimo = dados.get("ultimo_arquivo")
    config["ultimo_arquivo"] = ultimo if isinstance(ultimo, str) else None

    config["ultima_pagina"] = _inteiro(dados.get("ultima_pagina"), 1, 1, 100_000)

    tema = dados.get("tema")
    config["tema"] = tema if tema in TEMAS_VALIDOS else "escuro"

    janela = dados.get("janela")
    if isinstance(janela, dict):
        base = config["janela"]
        base["largura"] = _inteiro(janela.get("largura"), 1100, 620, 7680)
        base["altura"] = _inteiro(janela.get("altura"), 820, 460, 4320)
        x, y = janela.get("x"), janela.get("y")
        base["x"] = _inteiro(x, 0, -8000, 8000) if x is not None else None
        base["y"] = _inteiro(y, 0, -8000, 8000) if y is not None else None
    return config


def salvar(config: dict) -> None:
    """Grava as preferências. Falhas são ignoradas: não vale travar o leitor."""
    try:
        arquivo = caminho_config()
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        with arquivo.open("w", encoding="utf-8") as saida:
            json.dump(config, saida, indent=2, ensure_ascii=False)
    except (OSError, TypeError, ValueError):
        pass


def registrar_recente(config: dict, caminho: str) -> None:
    """Coloca o arquivo no topo da lista de recentes, sem duplicar."""
    anteriores = [c for c in config.get("recentes", []) if c != caminho]
    config["recentes"] = [caminho, *anteriores][:LIMITE_RECENTES]
    config["ultimo_arquivo"] = caminho