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
    "janela": {"largura": 1100, "altura": 820, "x": None, "y": None},
}


def pasta_config() -> Path:
    base = os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "EditePDF"


def caminho_config() -> Path:
    return pasta_config() / "config.json"


def carregar() -> dict:
    """Lê as preferências; devolve as padrão se o arquivo não existir ou estiver ruim."""
    config = copy.deepcopy(_PADRAO)
    try:
        with caminho_config().open("r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return config

    if isinstance(dados, dict):
        for chave, valor in dados.items():
            if chave in config:
                config[chave] = valor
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