"""Trava de arquitetura do design system (ds.md §5).

Regras verificáveis por AST (não grep):
1. Nenhum componente/tela importa `tokens` direto — só `ui/estilos` pode.
2. Nenhum hex literal fora de `ui/estilos/tokens.py`.
3. `tokens.py` sem tkinter, sem I/O, sem lógica de runtime.
4. `tema.py` não importa widgets.
5. `pdf/` não importa `core/` (a dependência não volta).

Uso: python tests/test_arquitetura.py
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SRC = RAIZ / "src" / "editepdf"
ESTILOS = SRC / "ui" / "estilos"
TOKENS = ESTILOS / "tokens.py"

HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")
FALHAS: list[str] = []


def _py_arquivos(pasta: Path):
    return sorted(p for p in pasta.rglob("*.py") if p.is_file())


def checar(condicao: bool, descricao: str, detalhe: str = "") -> None:
    marca = "ok  " if condicao else "FALHA"
    print(f"[{marca}] {descricao}" + (f" -> {detalhe}" if detalhe else ""))
    if not condicao:
        FALHAS.append(descricao)


def regra_import_tokens() -> None:
    violacoes = []
    for arq in _py_arquivos(SRC):
        if ESTILOS in arq.parents or arq == ESTILOS / "__init__.py":
            continue
        try:
            arvore = ast.parse(arq.read_text("utf-8"))
        except SyntaxError as e:
            violacoes.append(f"{arq}:{e}")
            continue
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom) and (no.module or "").endswith("tokens"):
                violacoes.append(f"{arq.relative_to(RAIZ)}:{no.lineno}")
            elif isinstance(no, ast.Import):
                for alias in no.names:
                    if alias.name.endswith(".tokens") or alias.name == "tokens":
                        violacoes.append(f"{arq.relative_to(RAIZ)}:{no.lineno}")
    checar(not violacoes, "nenhum componente importa tokens direto",
           "; ".join(violacoes[:5]))


def regra_hex_so_em_tokens() -> None:
    violacoes = []
    for arq in _py_arquivos(SRC):
        if arq == TOKENS:
            continue
        try:
            arvore = ast.parse(arq.read_text("utf-8"))
        except SyntaxError:
            continue
        for no in ast.walk(arvore):
            if isinstance(no, ast.Constant) and isinstance(no.value, str):
                v = no.value.strip()
                if HEX.match(v):
                    violacoes.append(f"{arq.relative_to(RAIZ)}:{no.lineno} {v}")
    checar(not violacoes, "nenhum hex fora de tokens.py", "; ".join(violacoes[:5]))


def regra_tokens_puro() -> None:
    texto = TOKENS.read_text("utf-8")
    arvore = ast.parse(texto)
    tem_tk = "tkinter" in texto or "ttk" in texto
    tem_io = any(isinstance(no, ast.Call) and getattr(no.func, "id", "") == "open"
                 for no in ast.walk(arvore))
    checar(not tem_tk, "tokens.py sem tkinter")
    checar(not tem_io, "tokens.py sem I/O")


def _luminancia(hex_: str) -> float:
    hex_ = hex_.lstrip("#")
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def canal(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = canal(r), canal(g), canal(b)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _razao(frente: str, fundo: str) -> float:
    l1, l2 = sorted((_luminancia(frente), _luminancia(fundo)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def regra_contraste() -> None:
    sys.path.insert(0, str(RAIZ / "src"))
    import editepdf.ui.estilos.tokens as T
    ruins = []
    for nome, frente, fundo, minimo in T.PARES_TEXTO:
        razao = _razao(frente, fundo)
        if razao < minimo:
            ruins.append(f"{nome}: {razao:.2f} < {minimo}")
    checar(not ruins, "todo par texto/fundo passa no mínimo",
           "; ".join(ruins[:5]))


def regra_glifos() -> None:
    """Todo glifo de tokens existe na Segoe UI Symbol (teste diferencial).

    Ausente renderiza igual a U+E000 — foi assim que pasta/lupa/cadeado
    viraram botão em branco. Pula sem display (manter arquitetura headless).
    """
    try:
        import tkinter as tk
        import tkinter.font as _F
        raiz = tk.Tk()
        raiz.withdraw()
    except tk.TclError:
        print("[pula] sem display para medir glifos")
        return
    try:
        sys.path.insert(0, str(RAIZ / "src"))
        import editepdf.ui.estilos.tokens as T
        fonte = _F.Font(family=T.FAMILIA["simbolo"], size=T.TAMANHO["icone"])
        ref = fonte.measure("\ue000")
        faltando = [nome for nome, glifo in T.GLIFO.items()
                    if fonte.measure(glifo) == ref]
        checar(not faltando, "todo glifo existe na fonte de símbolo",
               "ausentes: " + ",".join(faltando) if faltando else "")
    finally:
        raiz.destroy()
    sys.path.insert(0, str(RAIZ / "src"))
    import editepdf.ui.estilos.tokens as T
    ruins = []
    for nome, frente, fundo, minimo in T.PARES_TEXTO:
        razao = _razao(frente, fundo)
        if razao < minimo:
            ruins.append(f"{nome}: {razao:.2f} < {minimo}")
    checar(not ruins, "todo par texto/fundo passa no mínimo",
           "; ".join(ruins[:5]))


def regra_tema_nao_conhece_widget() -> None:
    violacoes = []
    for arq in _py_arquivos(ESTILOS):
        arvore = ast.parse(arq.read_text("utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom) and (no.module or "").find("widgets") >= 0:
                violacoes.append(f"{arq.name}:{no.lineno}")
    checar(not violacoes, "tema não importa widgets")


def _menciona_core(modulo: str) -> bool:
    """``core`` é o nome de um segmento do caminho, não umasubstringa."""
    return "core" in modulo.removeprefix("editepdf.").split(".")


def regra_pdf_nao_conhece_core() -> None:
    """A camada do PDF não importa ``core``.

    ``core/`` conhece ``pdf/`` — é o aplicativo que decide o que girar. Se a
    dependência voltasse, os dois virariam um nó só e a camada do PDF deixaria
    de poder ser testada sem uma janela.

    O que já existe e é aceito: ``pdf/`` importa ``ui.estilos`` para o tema do
    palco e das telas de busca. É um caso conhecido e documentado; a regra aqui
    trava só a volta, que é a perigosa.
    """
    violacoes = []
    for arq in _py_arquivos(SRC / "pdf"):
        arvore = ast.parse(arq.read_text("utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom):
                if _menciona_core(no.module or ""):
                    violacoes.append(f"{arq.name}:{no.lineno}")
            elif isinstance(no, ast.Import):
                for alias in no.names:
                    if _menciona_core(alias.name):
                        violacoes.append(f"{arq.name}:{no.lineno}")
    checar(not violacoes, "pdf/ não importa core/", "; ".join(violacoes[:5]))


def main() -> int:
    regra_import_tokens()
    regra_hex_so_em_tokens()
    regra_tokens_puro()
    regra_tema_nao_conhece_widget()
    regra_pdf_nao_conhece_core()
    regra_contraste()
    regra_glifos()
    # tokens tem o essencial do ds?
    sys.path.insert(0, str(RAIZ / "src"))
    import editepdf.ui.estilos.tokens as T
    import editepdf.ui.estilos.tema as M
    checar(hasattr(T, "ESCURO") and hasattr(T, "ACAO"), "tokens tem ESCURO+ACAO")
    checar(hasattr(T, "BUSCA"), "tokens tem BUSCA sombria")
    checar(hasattr(T, "ACEITE") and hasattr(T, "PARES_TEXTO"), "tokens tem ACEITE+PARES")
    checar(hasattr(T, "CANDIDATAS"), "tokens tem CANDIDATAS")
    checar(len(T.PARES_TEXTO) >= 10, "PARES_TEXTO tem os 5 pares BUSCA",
           f"{len(T.PARES_TEXTO)} pares")
    checar(callable(getattr(M, "resolver_familias", None)), "tema tem resolver_familias pura")
    checar(callable(getattr(M, "construir_estilo", None)), "tema tem construir_estilo")
    r = M.resolver_familias(["Segoe UI", "Segoe UI Symbol", "Consolas", "Georgia"])
    checar(r.get("simbolo") == "Segoe UI Symbol", "fallback resolve símbolo", str(r))
    r2 = M.resolver_familias(["Arial"])
    checar(r2.get("simbolo") == "Segoe UI", "fallback sem glifo cai no sans", str(r2))
    r3 = M.resolver_familias(["Segoe UI", "Bahnschrift SemiBold Condensed"])
    checar(r3.get("instrumento") == "Bahnschrift SemiBold Condensed",
           "instrumento resolve Bahnschrift", str(r3))
    r4 = M.resolver_familias(["Segoe UI"])
    checar(r4.get("instrumento") == "Segoe UI",
           "instrumento sem Bahnschrift cai no sans", str(r4))
    checar(M.TEMA_ESCURO.superficie == T.BUSCA["barra"] and
           M.TEMA_ESCURO.palco == T.BUSCA["fundo"],
           "tema escuro usa paleta BUSCA")
    print()
    if FALHAS:
        print(f"{len(FALHAS)} regra(s) quebradas.")
        return 1
    print("Arquitetura ds.md íntegra.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
