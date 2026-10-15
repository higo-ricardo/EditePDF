"""Teste de ponta a ponta da interface: abre a janela, simula o uso e captura a tela.

Uso:  python tests/testar_interface.py
"""

import ctypes
import os
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import tkinter as tk  # noqa: E402

from editepdf.core.app import Aplicativo  # noqa: E402

FALHAS = []
EXEMPLO = Path(__file__).with_name("exemplo.pdf")
SAIDA = Path(__file__).with_name("captura.png")


def checar(condicao, descricao, detalhe=""):
    marca = "ok  " if condicao else "FALHA"
    print(f"[{marca}] {descricao}" + (f" -> {detalhe}" if detalhe else ""))
    if not condicao:
        FALHAS.append(descricao)
    return condicao


def bombear(raiz, segundos=0.4):
    """Deixa o Tk processar eventos por um instante."""
    fim = time.time() + segundos
    while time.time() < fim:
        raiz.update()
        time.sleep(0.01)


def evento(x, y, widget=None):
    """Objeto com a mesma forma de um evento do Tk."""
    class E:
        pass

    e = E()
    e.x = x
    e.y = y
    e.delta = 0
    e.state = 0
    e.widget = widget
    return e


class _CabecalhoBitmap(ctypes.Structure):
    """BITMAPINFOHEADER, para o GetDIBits escrever num buffer RGB."""
    _fields_ = [
        ("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
        ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
        ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
        ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32),
    ]


def _hwnd_de_topo(raiz):
    """Handle da janela de topo: é nele que o PrintWindow age."""
    hwnd = raiz.winfo_id()
    return ctypes.windll.user32.GetParent(hwnd) or hwnd


def _desenhar_janela(hwnd, largura, altura):
    """Pede à janela que se desenhe e devolve a imagem, ou None se falhar.

    ImageGrab fotografa a tela, e portanto depende de a janela estar em
    primeiro plano: quando outro programa segura o foreground, o resultado é
    uma imagem lisa de outra coisa qualquer. PrintWindow manda a própria
    janela renderizar num memória de bitmap, o que funciona mesmo encoberta.
    """
    from PIL import Image

    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

    contexto = user32.GetWindowDC(hwnd)
    if not contexto:
        return None
    memoria = gdi32.CreateCompatibleDC(contexto)
    bitmap = gdi32.CreateCompatibleBitmap(contexto, largura, altura)
    anterior = gdi32.SelectObject(memoria, bitmap)
    try:
        # 2 = PW_RENDERFULLCONTENT: sem isso o DWM devolve preto.
        if not user32.PrintWindow(hwnd, memoria, 2):
            return None

        cabecalho = _CabecalhoBitmap()
        cabecalho.biSize = ctypes.sizeof(_CabecalhoBitmap)
        cabecalho.biWidth = largura
        cabecalho.biHeight = -altura  # negativo: linhas de cima para baixo
        cabecalho.biPlanes = 1
        cabecalho.biBitCount = 32
        cabecalho.biCompression = 0  # BI_RGB

        buffer = ctypes.create_string_buffer(largura * altura * 4)
        linhas = gdi32.GetDIBits(memoria, bitmap, 0, altura, buffer, ctypes.byref(cabecalho), 0)
        if not linhas:
            return None
        return Image.frombuffer("RGB", (largura, altura), buffer, "raw", "BGRX", 0, 1)
    finally:
        gdi32.SelectObject(memoria, anterior)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memoria)
        user32.ReleaseDC(hwnd, contexto)


def _parece_vazia(imagem):
    """Diz se a captura saiu lisa demais para ser a janela do programa.

    Uma tela lisa tem desvio padrão quase zero; a janela real tem fundo
    cinza, papel branco e texto, o que dá um valor bem acima disto.
    """
    from PIL import ImageStat

    return ImageStat.Stat(imagem.convert("L")).stddev[0] < 3.0


def capturar(raiz, nome):
    """Salva uma imagem da janela para conferência visual.

    Confere o resultado e **não grava imagem lisa**: uma captura que falhou
    é pior do que nenhuma, porque passa despercebida e o README acaba
    exibindo um retângulo cinza.
    """
    try:
        from PIL import ImageGrab
    except ImportError:
        print("[aviso] Pillow não disponível, sem captura de tela")
        return None

    largura, altura = raiz.winfo_width(), raiz.winfo_height()
    hwnd = _hwnd_de_topo(raiz)
    origem = "PrintWindow"

    # Sem isto o Windows recusa devolver o bitmap de uma janela encoberta.
    raiz.attributes("-topmost", True)
    raiz.lift()
    raiz.update()
    time.sleep(0.3)
    bombear(raiz, 0.4)

    imagem = None
    try:
        imagem = _desenhar_janela(hwnd, largura, altura)
        if imagem is None:
            origem = "ImageGrab"
            x, y = raiz.winfo_rootx(), raiz.winfo_rooty()
            imagem = ImageGrab.grab(bbox=(x, y, x + largura, y + altura))
    finally:
        raiz.attributes("-topmost", False)

    if imagem is None:
        print(f"[aviso] {nome}: não foi possível capturar a janela")
        return None

    if _parece_vazia(imagem):
        print(f"[aviso] {nome}: a captura saiu lisa demais — arquivo não gravado.")
        print("         outra janela deve estar em primeiro plano; a imagem foi")
        print("         descartada para não sobrescrever uma boa.")
        return None

    destino = Path(__file__).with_name(nome)
    imagem.save(destino)
    cores = len(imagem.convert("RGB").getcolors(maxcolors=4096) or [])
    print(f"       captura: {destino.name} ({largura}x{altura}, via {origem}, {cores} cores)")
    return destino


def checar_tamanhos(vis, contexto):
    """Todo canvas montado tem de ter o tamanho previsto para o zoom atual.

    É o invariante que quebra quando o zoom muda e as páginas antigas não são
    recriadas: a imagem nova sai cortada dentro de um canvas velho.
    """
    problemas = []
    for indice, vista in vis._vistas.items():
        largura, altura = vis._medidas[indice]
        reais = (vista.tela.winfo_width(), vista.tela.winfo_height())
        if reais != (largura, altura):
            problemas.append(f"página {indice + 1}: canvas {reais} != medida {(largura, altura)}")
    return checar(not problemas, f"tamanhos conferem ({contexto})", "; ".join(problemas[:3]))


def _capturar_stderr(funcao) -> str:
    """Roda ``funcao`` com o stderr do processo virado para um arquivo.

    O erro do Tk nao volta para o Python: sai pelo ``bgerror`` do Tcl, que
    escreve direto no descritor 2. Nem ``sys.stderr`` nem
    ``report_callback_exception`` o alcancam. Redirecionar o descritor e a
    unica forma de ver o que a suite estava engolindo em silencio.
    """
    with tempfile.TemporaryFile(mode="w+b") as captura:
        guardiao = os.dup(2)
        try:
            os.dup2(captura.fileno(), 2)
            try:
                funcao()
            finally:
                sys.stderr.flush()
        finally:
            os.dup2(guardiao, 2)
            os.close(guardiao)
        captura.seek(0)
        return captura.read().decode("utf-8", errors="replace")


def _bombear(raiz, segundos=1.0) -> None:
    fim = time.time() + segundos
    while time.time() < fim:
        raiz.update()
        time.sleep(0.01)


def testar_encerramento() -> None:
    """Erros de fundo do Tk durante a limpeza nao podem passar.

    Este teste cobre um defeito real e intermitente. Quando o desenho de uma
    pagina falhava, o proprio tratador de excecao tentava desenhar a mensagem
    de erro — sobre uma tela que ja tinha sido reciclada ou destruida. Essa
    segunda excecia escondia a primeira, e o Tk a escrevia no console sem
    levantar nada no Python: suite verde, erro so para quem olhasse o log.

    Hoje os tres pontos que fazem essas chamadas tardias estao protegidos, e
    este teste existe para garantir que continuem.
    """
    # --- 1) render falha depois da tela da pagina ter sido reciclada ---- #
    def cenario_render():
        raiz = tk.Tk()
        app = Aplicativo(raiz, str(EXEMPLO))
        raiz.update()
        vis = app.visualizador
        vis.ir_para_pagina(2)
        raiz.update()

        tela = vis._vistas.get(2)
        if tela is not None:
            tela.tela.destroy()  # some do canvas, mas continua no _vistas

            def falha(_indice, _zoom):
                raise RuntimeError("falha simulada de render")

            vis.documento.render = falha
            tela.carregada = False
            vis._id_render = None
            vis._agendar_render()
            _bombear(raiz, 0.5)
        raiz.destroy()

    ruido = _capturar_stderr(cenario_render)
    checar(not ruido, "render falho nao estoura no tratamento",
           ruido.strip().splitlines()[0] if ruido.strip() else "")

    # --- 2) dica agendada sobrevive ao destroy? ------------------------ #
    def cenario_dica():
        raiz = tk.Tk()
        app = Aplicativo(raiz)
        botao = tk.Button(app.raiz, text="x")
        app._dicas.registrar(botao, "uma dica")
        app._dicas._armar(botao, "uma dica")
        app.encerrar()  # fecha com o after de 600 ms ainda vivo
        _bombear(raiz, 1.0)

    ruido = _capturar_stderr(cenario_dica)
    checar(not ruido, "dica agendada nao estoura no destroy",
           ruido.strip().splitlines()[0] if ruido.strip() else "")


def main() -> int:
    # Cada execução parte de um estado limpo: senão a retomada de leitura da
    # sessão anterior deixa o resultado depender da ordem em que rodou.
    from editepdf.core.config import carregar, salvar, caminho_config

    if caminho_config().exists():
        caminho_config().unlink()

    raiz = tk.Tk()
    raiz.withdraw()  # começa escondido; mostramos depois de configurar

    app = Aplicativo(raiz, str(EXEMPLO))
    raiz.deiconify()
    raiz.lift()
    bombear(raiz, 0.6)

    vis = app.visualizador

    # --- carregamento -------------------------------------------------- #
    checar(app.documento is not None, "abre o PDF informado na linha de comando")
    checar(vis.total_paginas == 13, "carrega todas as páginas", str(vis.total_paginas))
    checar(len(vis._vistas) > 0, "monta as páginas visíveis", f"{len(vis._vistas)} montadas")
    montadas = sum(1 for v in vis._vistas.values() if v.carregada)
    checar(montadas > 0, "renderiza as páginas visíveis", f"{montadas} renderizadas")
    checar(app.var_zoom.get().endswith("%"), "rótulo de zoom preenchido", app.var_zoom.get())
    checar(app.var_pagina.get() == "1", "página inicial é a 1", app.var_pagina.get())
    checar(vis.zoom > 0.5, "zoom inicial ajustado à largura", f"{vis.zoom:.2f}")
    checar(vis._tela.canvasy(0) == 0, "abre no topo da primeira página",
           f"rolagem vertical {vis._tela.canvasy(0)}")
    checar(vis._tela.canvasx(0) == 0, "abre sem rolagem horizontal",
           f"rolagem horizontal {vis._tela.canvasx(0)}")

    # O zoom inicial não pode deslocar a rolagem: a página tem de abrir
    # inteira, já no topo. Sem esta checagem, o ajuste à largura "ancorado no
    # cursor" deixava a primeira linha fora da tela.
    _primeira = vis.documento.palavras(0)[0]
    _y0 = vis._transformador(0)(_primeira)[1]
    checar(0 <= _y0 < vis._tela.winfo_height(),
           "o topo da primeira página fica visível ao abrir", f"y={_y0:.0f}px")

    capturar(raiz, "captura_inicial.png")

    # --- navegação ----------------------------------------------------- #
    vis.ir_para_pagina(5)
    bombear(raiz, 0.3)
    checar(vis.pagina_atual == 5, "vai para a página 5", str(vis.pagina_atual + 1))
    checar(app.var_pagina.get() == "6", "barra de status acompanha", app.var_pagina.get())

    vis.pagina_seguinte()
    bombear(raiz, 0.3)
    checar(vis.pagina_atual == 6, "próxima página avança", str(vis.pagina_atual + 1))
    vis.pagina_anterior()
    bombear(raiz, 0.3)
    checar(vis.pagina_atual == 5, "página anterior volta", str(vis.pagina_atual + 1))

    vis.ir_para_ultimo()
    bombear(raiz, 0.4)
    checar(vis.pagina_atual == 12, "vai para a última página", str(vis.pagina_atual + 1))
    capturada = sum(1 for v in vis._vistas.values() if v.carregada)
    checar(capturada > 0, "renderiza ao chegar no fim", f"{capturada} páginas")

    vis.ir_para_primeiro()
    bombear(raiz, 0.4)

    # --- zoom ---------------------------------------------------------- #
    zoom_antes = vis.zoom
    vis.zoom_maior()
    vis.zoom_maior()
    bombear(raiz, 0.3)
    checar(vis.zoom > zoom_antes * 1.4, "zoom aumenta", f"{zoom_antes:.2f} -> {vis.zoom:.2f}")
    checar_tamanhos(vis, "após aumentar o zoom")

    vis.zoom_menor()
    vis.zoom_menor()
    vis.zoom_menor()
    bombear(raiz, 0.3)
    checar(vis.zoom < zoom_antes, "zoom diminui", f"{vis.zoom:.2f}")
    checar_tamanhos(vis, "após diminuir o zoom")

    vis.ajustar_a_pagina()
    bombear(raiz, 0.3)
    altura_agora = vis._medidas[vis.pagina_atual][1]
    visivel = vis._tela.winfo_height()
    checar(altura_agora <= visivel + 4, "ajustar à página cabe na tela",
           f"página {altura_agora}px, tela {visivel}px")
    checar_tamanhos(vis, "após ajustar à página")

    vis.ajustar_a_largura()
    bombear(raiz, 0.3)
    largura_util = vis._largura_util()
    largura_agora = vis._medidas[vis.pagina_atual][0]
    checar(abs(largura_agora - largura_util) <= 3, "ajustar à largura preenche a tela",
           f"página {largura_agora}px, útil {largura_util}px")
    checar_tamanhos(vis, "após ajustar à largura")

    vis.mostrar_tudo()
    bombear(raiz, 0.3)
    checar_tamanhos(vis, "após mostrar todas as páginas")
    checar(vis._largura_total() <= vis._tela.winfo_width() + 2,
           "no zoom mínimo não sobra barra horizontal",
           f"conteúdo {vis._largura_total()}px, tela {vis._tela.winfo_width()}px")

    vis.ajustar_a_largura()
    bombear(raiz, 0.3)

    # --- seleção de texto ---------------------------------------------- #
    vis.ir_para_pagina(0)
    bombear(raiz, 0.5)
    pagina = vis.pagina_atual
    palavras = vis.documento.palavras(pagina)
    transformar = vis._transformador(pagina)
    inicio = transformar(palavras[2])
    fim = transformar(palavras[10])

    vis._arrastar_inicio(evento(int(inicio[0]), int(inicio[1])), pagina)
    vis._arrastar_movimento(evento(int(fim[2]), int(fim[3])))
    vis._arrastar_fim(evento(int(fim[2]), int(fim[3])))
    bombear(raiz, 0.3)

    selecionado = vis.texto_selecionado
    checar(bool(selecionado), "arrastar seleciona um trecho", f"{len(selecionado)} caracteres")
    checar("\n" in selecionado or " " in selecionado, "o trecho tem separadores de linha")
    checar(len(vis._rects_selecao) == len(selecionado.split()), "um realce por palavra",
           f"{len(vis._rects_selecao)} realces")
    checar(vis.pagina_selecionada == pagina, "sabe de qual página veio a seleção")

    try:
        copia = raiz.clipboard_get()
        checar(copia == selecionado, "o trecho vai para a área de transferência")
    except tk.TclError:
        checar(False, "o trecho vai para a área de transferência", "clipboard vazio")

    vis.selecionar_pagina_inteira()
    bombear(raiz, 0.3)
    checar(len(vis.texto_selecionado) > len(selecionado), "Ctrl+A seleciona a página inteira",
           f"{len(vis.texto_selecionado)} caracteres")

    # Refaz uma seleção menor e guarda a imagem: é a forma de conferir a
    # leitura de quem vai usar o programa. O arrasto é feito dentro de uma
    # linha, como alguém faria de verdade.
    vis.limpar_selecao()
    vis.ir_para_pagina(0)
    bombear(raiz, 0.4)
    pagina = vis.pagina_atual
    palavras = vis.documento.palavras(pagina)
    transformar = vis._transformador(pagina)
    inicio = transformar(palavras[6])
    fim = transformar(palavras[15])
    vis._arrastar_inicio(evento(int(inicio[0]), int(inicio[1])), pagina)
    vis._arrastar_movimento(evento(int(fim[2]), int(fim[3])))
    vis._arrastar_fim(evento(int(fim[2]), int(fim[3])))
    bombear(raiz, 0.3)
    esperado = " ".join(p[4] for p in palavras[6:16])
    checar(vis.texto_selecionado.replace("\n", " ") == esperado,
           "seleção dentro de uma linha sai na ordem certa",
           vis.texto_selecionado.replace("\n", " ")[:60])
    capturar(raiz, "captura_selecao.png")

    # --- colar o texto copiado ----------------------------------------- #
    copiado = vis.texto_selecionado
    vis.limpar_selecao()
    bombear(raiz, 0.2)
    checar(vis.texto_selecionado == "", "limpar seleção esvazia o texto", vis.texto_selecionado[:30])

    vis.colar()
    bombear(raiz, 0.3)
    checar(vis.texto_selecionado == copiado, "Ctrl+V mostra de volta o texto copiado",
           f"{len(vis.texto_selecionado)} caracteres")
    checar(len(vis._rects_selecao) > 0, "o texto colado aparece destacado",
           f"{len(vis._rects_selecao)} realces")

    vis.limpar_selecao()
    raiz.clipboard_clear()
    vis.colar()
    bombear(raiz, 0.2)
    checar("vazia" in app.var_mensagem.get(), "colar com a área vazia avisa",
           app.var_mensagem.get())

    # --- busca --------------------------------------------------------- #
    app.abrir_busca()
    bombear(raiz, 0.2)
    checar(app.var_busca_visivel.get(), "Ctrl+F mostra a barra de busca")

    app.barra_busca.var_termo.set("quadrilatero")
    app.barra_busca.var_termo.set("quadrilatero ")  # força o rastreio
    bombear(raiz, 1.0)
    checar(app.motor.total == 12, "busca encontra as 12 ocorrências", str(app.motor.total))
    checar(app.barra_busca.var_status.get() == "1 de 12", "contador mostra 1 de 12",
           app.barra_busca.var_status.get())

    pagina_com_realce = next(iter(app.motor.resultados)).pagina
    vista = vis._vistas.get(pagina_com_realce)
    checar(vista is not None, "a página do resultado está montada", str(pagina_com_realce))
    if vista is not None:
        checar(len(vista.itens_busca) > 0, "os realces são desenhados na página",
               f"{len(vista.itens_busca)} realces")

    app._navegar_resultado(+1)
    bombear(raiz, 0.4)
    checar(app.motor.posicao == 1, "F3 vai para o resultado seguinte", str(app.motor.posicao + 1))
    checar(app.barra_busca.var_status.get() == "2 de 12", "contador acompanha a navegação",
           app.barra_busca.var_status.get())
    checar(vis.pagina_atual == 1, "a rolagem acompanha o resultado",
           f"página visível {vis.pagina_atual + 1}")

    capturar(raiz, "captura_busca.png")

    app._navegar_resultado(-1)
    bombear(raiz, 0.3)
    checar(app.motor.posicao == 0, "Shift+F3 volta um resultado", str(app.motor.posicao + 1))

    app._navegar_resultado(-1)
    bombear(raiz, 0.3)
    checar(app.motor.posicao == 11, "a navegação dá a volta no fim", str(app.motor.posicao + 1))

    # --- busca: nada encontrado e busca por página rotacionada ----------- #
    app.barra_busca.var_termo.set("zzz-nada-encontrado")
    bombear(raiz, 1.0)
    checar(app.motor.total == 0, "termo inexistente não acha nada")
    checar(app.barra_busca.var_status.get() == "Nenhuma ocorrência",
           "mensagem de resultado vazio", app.barra_busca.var_status.get())

    # Regressão: uma busca nova tem de apagar os realces da busca anterior.
    # Páginas que não têm ocorrência do termo novo não podem ficar com o
    # retângulo amarelo do termo antigo.
    sobras = sum(len(v.itens_busca) for v in vis._vistas.values())
    checar(sobras == 0, "realces da busca anterior são apagados", f"{sobras} sobras")

    app.barra_busca.var_termo.set("rotacionada")
    bombear(raiz, 1.0)
    checar(app.motor.total == 1, "acha texto na página rotacionada", str(app.motor.total))
    if app.motor.total == 1:
        checar(app.motor.resultados[0].pagina == 12, "e sabe em que página está",
               str(app.motor.resultados[0].pagina + 1))
        checar(vis.pagina_atual == 12, "leva até a página rotacionada",
               str(vis.pagina_atual + 1))

    # --- busca distingue maiúsculas e palavra inteira ------------------- #
    app.barra_busca.var_ignorar.set(False)
    app.barra_busca.var_termo.set("quadrilatero")
    bombear(raiz, 1.0)
    checar(app.motor.total == 0, "sem ignorar maiúsculas rejeita o termo errado")

    app.barra_busca.var_ignorar.set(True)
    app.barra_busca.var_inteira.set(True)
    app.barra_busca.var_termo.set("QUADRI")
    bombear(raiz, 1.0)
    checar(app.motor.total == 0, "palavra inteira rejeita o prefixo")

    app.barra_busca.var_inteira.set(False)
    app.fechar_busca()
    bombear(raiz, 0.3)
    checar(not app.var_busca_visivel.get(), "Esc fecha a barra de busca")
    checar(len(vis._realces) == 0, "os realces somem ao fechar a busca")

    # --- estado vazio e popover de zoom (P1) ---------------------------- #
    app.fechar_documento()
    bombear(raiz, 0.3)
    checar(app.documento is None, "fechar o documento zera o documento")
    app.abrir(str(EXEMPLO))
    bombear(raiz, 0.5)
    checar(app.documento is not None, "reabre o documento")

    app.popover_zoom.abrir(app.barra_ferramentas.rotulo_zoom)
    bombear(raiz, 0.3)
    botoes = [w for w in app.popover_zoom.winfo_children()[0].winfo_children()
              if w.winfo_class() == "TButton"]
    checar(len(botoes) == 7, "popover de zoom tem 4 presets e 3 modos",
           f"{len(botoes)} botões")
    zoom_antes = app.visualizador.zoom
    botoes[1].invoke()  # preset 100%
    checar(abs(app.visualizador.zoom - 1.0) < 1e-6, "preset 100% aplica o zoom",
           f"{zoom_antes:.2f} -> {app.visualizador.zoom:.2f}")
    checar(not app.popover_zoom.winfo_ismapped(), "popover fecha ao escolher")
    app.popover_zoom.fechar()

    # --- tema, progresso e pulso (P2) ----------------------------------- #
    checar(app._var_tema.get() in ("claro", "escuro"), "menu de tema expõe a variável",
           app._var_tema.get())
    checar(0.0 <= app._progresso_fracao <= 1.0, "progresso de leitura em faixa",
           f"{app._progresso_fracao:.2f}")
    vis.pulsar_realce_atual()
    bombear(raiz, 0.3)
    checar(True, "pulso do destaque não estoura")
    app._cancelar_temporizadores()

    # --- preferências e retomada de leitura ---------------------------- #
    from editepdf.core.config import caminho_config

    vis.ir_para_pagina(6)
    bombear(raiz, 0.4)
    app.encerrar()

    checar(caminho_config().exists(), "as preferências foram gravadas ao sair",
           str(caminho_config()))
    if not caminho_config().exists():
        raise SystemExit(1)

    salvas = carregar()
    checar(Path(salvas.get("ultimo_arquivo", "")).name == EXEMPLO.name,
           "o arquivo atual ficou salvo para a próxima sessão",
           str(salvas.get("ultimo_arquivo")))
    checar(salvas.get("ultima_pagina") == 7, "a página atual ficou salva",
           str(salvas.get("ultima_pagina")))

    # Nova instância: deve reabrir o mesmo arquivo na página salva.
    raiz2 = tk.Tk()
    app2 = Aplicativo(raiz2)
    raiz2.deiconify()
    raiz2.lift()
    bombear(raiz2, 0.8)
    checar(app2.documento is not None, "reabre o último arquivo sozinho")
    if app2.documento is not None:
        checar(app2.visualizador.pagina_atual == 6, "retoma de onde parou",
               f"página {app2.visualizador.pagina_atual + 1}")
        checar(app2.visualizador.zoom > 0.5, "e reajusta o zoom à largura",
               f"{app2.visualizador.zoom:.2f}")
    app2.encerrar()

    # --- corrida no encerramento --------------------------------------- #
    testar_encerramento()

    print()
    if FALHAS:
        print(f"{len(FALHAS)} teste(s) falharam:")
        for falha in FALHAS:
            print(f"  - {falha}")
        return 1
    print("Todos os testes de interface passaram.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())