# EditePDF.spec — receita de build do PyInstaller.
#
# Este arquivo é FONTE, não artefato: é a única documentação de como o .exe é
# montado. Por isso o .gitignore NÃO o exclui (veja o comentário lá).
#
# Uso:
#     python -m PyInstaller EditePDF.spec --noconfirm
#
# A saída vai para dist/EditePDF.exe.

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

exe = EXE(
    pyz,
    aanalysis.scripts,
    aanalysis.binaries,
    aanalysis.datas,
    [],
    name="EditePDF",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    # Aplicativo grafico: sem janela de console. Um .exe que abre um terminal
    # preto atras da janela e o erro de Reports mais comum neste formato.
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
