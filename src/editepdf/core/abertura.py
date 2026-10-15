"""Abertura de documentos, incluindo o fluxo de senha.

Responsabilidade isolada: pedir senha até o usuário acertar/cancelar, com limite
de tentativas (anti brute-force de interface), e traduzir erro genérico em
mensagem amigável. Desacoplada da janela: recebe ``raiz`` só como pai de diálogo.
"""

from __future__ import annotations

import logging
from pathlib import Path
from tkinter import messagebox

from editepdf.ui.dialogo import pedir_senha
from editepdf.pdf.documento import Documento, ErroSenha

# Tentativas de senha antes de desistir (anti brute-force de interface).
MAX_TENTATIVAS_SENHA = 5


def abrir_protegido(raiz, caminho: Path) -> Documento | None:
    """Abre um PDF, pedindo senha quando necessário.

    Devolve o ``Documento`` aberto, ou ``None`` se o usuário cancelou ou o
    arquivo falhou. Falha após ``MAX_TENTATIVAS_SENHA`` senhas erradas.
    """
    senha: str | None = None
    tentativas = 0
    while True:
        try:
            return Documento(caminho, senha=senha)
        except ErroSenha:
            if tentativas >= MAX_TENTATIVAS_SENHA:
                messagebox.showerror(
                    "Não foi possível abrir o documento",
                    "Senha incorreta em muitas tentativas. Tente novamente mais tarde.",
                    parent=raiz)
                return None
            tentativas += 1
            senha = pedir_senha(raiz, caminho.name)
            if senha is None:
                return None
        except Exception:
            # Mensagem genérica ao usuário; detalhe vai para o log/terminal.
            logging.exception("Falha ao abrir %s", caminho)
            messagebox.showerror(
                "Não foi possível abrir o documento",
                "Ocorreu um erro ao ler o arquivo. "
                "O arquivo pode estar corrompido ou não ser um PDF válido.",
                parent=raiz)
            return None
