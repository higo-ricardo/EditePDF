# EditePDF.spec — receita de build do PyInstaller.
#
# Este arquivo é FONTE, não artefato: é a única documentação de como o .exe é
# montado. Por isso o .gitignore NÃO o exclui (veja o comentário lá).
#
# Uso:
#     python -m PyInstaller EditePDF.spec --noconfirm
#         -> dist/EditePDF.exe            (portatil: 1 arquivo, vai no zip)
#
#     $env:EDITEPDF_MODO="onedir"; python -m PyInstaller EditePDF.spec --noconfirm
#         -> dist/EditePDF/EditePDF.exe   (pasta; base do instalador Inno)
#
# O Analysis e identico nos dois modos; muda so como a saida e disposta.

import os
import re
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

# O motor do PDFium nao esta dentro do pacote pypdfium2: vem num pacote
# separado, pypdfium2_raw, com o pdfium.dll ao lado do modulo. O proprio
# pypdfium2 resolve o caminho da DLL em relacao ao __file__ de bindings.py
# (linha 31), entao a DLL precisa continuar na pasta do pacote no executavel
# final. O mesmo vale para o version.json, lido por version.py.
dados_raw = collect_data_files("pypdfium2_raw")
# collect_dynamic_libs ja devolve pares (origem, destino); nao embrulhar de novo.
binarios_raw = collect_dynamic_libs("pypdfium2_raw")

# pypdfium2 usa __getattr__ e imports internos por nome em varios pontos;
# sem isso o PyInstaller nao enxerga o submodulo e o executavel quebra na
# hora de abrir o PDF.
ocultos = (
    collect_submodules("pypdfium2")
    + ["pypdfium2_raw", "pypdfium2_raw.bindings", "pypdfium2_raw.version"]
)

# O Pillow traz codecs que o leitor nao usa (JPEG de referencia, WebP, AVIF).
# Tirar de fora reduz o executavel sem afetar o que o programa faz.
excluidos = [
    "tkinter.test", "test", "unittest", "doctest", "pdb", "pydoc_data",
    "lib2to3", "distutils", "setuptools", "pip", "email", "xmlrpc",
    "multiprocessing", "concurrent", "asyncio", "sqlite3", "ssl",
    "http", "urllib.request", "ftplib", "telnetlib", "smtpd",
    "numpy", "pytest", "setuptools_scm",
]

# --------------------------------------------------------------------------- #
# Recurso de versao do Windows (.exe -> Propriedades -> Detalhes)
# --------------------------------------------------------------------------- #
# A versao tem UMA fonte: src/editepdf/__init__.py. O recurso e gerado aqui a
# partir dela e gravado em build/ (artefato, ignorado pelo git). O PyInstaller
# consome o arquivo via ``version=``. Sem isso o .exe nao tem fabricante, versao
# nem descricao — e o SmartScreen mostra um arquivo "sem editor".


def _versao_do_pacote() -> str:
    texto = (Path(SPECPATH) / "src" / "editepdf" / "__init__.py").read_text(
        encoding="utf-8")
    achado = re.search(r'^__version__\s*=\s*"([^"]+)"', texto, re.MULTILINE)
    if not achado:
        raise SystemExit("EditePDF.spec: __version__ nao encontrado no pacote")
    return achado.group(1)


VERSAO = _versao_do_pacote()
_QUAD = [int(n) for n in re.findall(r"\d+", VERSAO)][:4]
while len(_QUAD) < 4:
    _QUAD.append(0)
_QUAD = tuple(_QUAD)

_ARQUIVO_VERSAO = Path(SPECPATH) / "build" / "version_info.txt"
_ARQUIVO_VERSAO.parent.mkdir(parents=True, exist_ok=True)
_ARQUIVO_VERSAO.write_text(
    "VSVersionInfo(\n"
    f"  ffi=FixedFileInfo(filevers={_QUAD}, prodvers={_QUAD},\n"
    "    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),\n"
    "  kids=[\n"
    "    StringFileInfo([StringTable('040904B0', [\n"
    "      StringStruct('CompanyName', 'AltCode Soluções Digitais LTDA'),\n"
    "      StringStruct('FileDescription', 'EditePDF - leitor e editor de PDF'),\n"
    f"      StringStruct('FileVersion', '{VERSAO}'),\n"
    "      StringStruct('InternalName', 'EditePDF'),\n"
    "      StringStruct('LegalCopyright', "
    "'Copyright (C) 2026 AltCode Soluções Digitais LTDA'),\n"
    "      StringStruct('OriginalFilename', 'EditePDF.exe'),\n"
    "      StringStruct('ProductName', 'EditePDF'),\n"
    f"      StringStruct('ProductVersion', '{VERSAO}')\n"
    "    ])]),\n"
    "    VarFileInfo([VarStruct('Translation', [1033, 1200])])\n"
    "  ]\n"
    ")\n",
    encoding="utf-8",
)

aanalysis = Analysis(
    ["main.py"],
    pathex=[str(Path(SPECPATH) / "src")],
    binaries=binarios_raw,
    datas=dados_raw + [
        # As licencas dos componentes de terceiros acompanham o executavel: a
        # Clausula 8.2 do LICENSE e a propria Clausula 5 das licencias
        # (BSD-3, Apache-2.0, MIT-CMU) exigem isso em qualquer distribuicao.
        (str(Path(SPECPATH) / "licenses"), "licenses"),
    ],
    hiddenimports=ocultos,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excluidos,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(aanalysis.pure)

# Parametros comuns aos dois modos. O que muda entre onefile e onedir e apenas
# ONDE os binarios e dados entram: no proprio .exe (onefile) ou numa pasta ao
# lado dele (onedir), via COLLECT.
_parametros_comuns = dict(
    name="EditePDF",
    # Icone do .exe (barra de tarefas, Explorador, atalho). Multirresolucao
    # 16..256, gerado por assets/gerar_icones.py a partir da arte-mestre.
    icon=str(Path(SPECPATH) / "assets" / "editepdf.ico"),
    # Recurso de versao/fabricante (Propriedades -> Detalhes), gerado acima.
    version=str(_ARQUIVO_VERSAO),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    # Aplicativo grafico: sem janela de console. Um .exe que abre um terminal
    # preto atras da janela e o erro de Reports mais comum neste formato.
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

if os.environ.get("EDITEPDF_MODO", "onefile").lower() == "onedir":
    # Pasta: abre mais rapido (nao extrai para %TEMP% a cada uso) e deixa
    # licenses/ visivel ao lado do executavel — exigencia da Clausula 8.2.
    exe = EXE(pyz, aanalysis.scripts, [], exclude_binaries=True,
              runtime_tmpdir=None, **_parametros_comuns)
    coll = COLLECT(exe, aanalysis.binaries, aanalysis.datas,
                   strip=False, upx=False, name="EditePDF")
else:
    exe = EXE(pyz, aanalysis.scripts, aanalysis.binaries, aanalysis.datas, [],
              runtime_tmpdir=None, **_parametros_comuns)
