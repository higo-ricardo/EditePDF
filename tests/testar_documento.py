"""Testes rápidos da camada de acesso ao PDF (sem interface gráfica).

Uso:  python tests/testar_documento.py

Rode antes ``python tests/criar_pdf_teste.py``, que gera os arquivos usados
aqui. Nada nesta suíte depende de biblioteca externa: os fixtures são
escritos pelo próprio ``pdf_escrita``.
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from editepdf.pdf.documento import (  # noqa: E402
    Documento,
    ErroGravacao,
    ErroSenha,
    Rect,
)

FALHAS = []
ZOOM = 2.0


def checar(condicao, descricao, detalhe=""):
    marca = "ok  " if condicao else "FALHA"
    print(f"[{marca}] {descricao}" + (f" -> {detalhe}" if detalhe else ""))
    if not condicao:
        FALHAS.append(descricao)


def tem_tinta(imagem, caixa) -> bool:
    """Diz se há pixels escuros (texto) dentro da caixa informed."""
    recorte = imagem.crop(caixa).convert("L")
    return recorte.getextrema()[0] < 120


def testar_realce(doc, indice, palavra):
    """O realce da palavra tem de cair sobre os pixels onde há texto.

    É a checagem que vale: se a matriz de rotação estivesse errada, o
    retângulo apontaria para o lugar errado e aqui apareceria papel em branco.
    """
    x0, y0, x1, y1 = doc.para_pixels(indice, Rect(*palavra[:4]), ZOOM)
    imagem = doc.render(indice, ZOOM)
    largura, altura = imagem.size
    caixa = (max(0, round(x0)), max(0, round(y0)),
             min(largura, round(x1)), min(altura, round(y1)))
    if caixa[2] <= caixa[0] or caixa[3] <= caixa[1]:
        return False
    return tem_tinta(imagem, caixa)


def main() -> int:
    pdf = Path(__file__).with_name("exemplo.pdf")
    doc = Documento(pdf)

    checar(doc.n_paginas == 13, "abre e conta páginas", str(doc.n_paginas))
    checar(doc.titulo == "Documento de exemplo", "lê o título", doc.titulo)

    # --- dimensões ---------------------------------------------------- #
    checar(doc.tamanho(0, 1.0) == (595, 842), "tamanho em zoom 1.0", str(doc.tamanho(0, 1.0)))
    checar(doc.tamanho(0, 2.0) == (1190, 1684), "dobra no zoom 2.0", str(doc.tamanho(0, 2.0)))
    checar(doc.tamanho(0, 0.1) == (60, 84), "zoom mínimo", str(doc.tamanho(0, 0.1)))

    # --- renderização ------------------------------------------------- #
    checar(doc.render(0, 1.0).size == (595, 842), "render no tamanho exato")
    checar(doc.render(0, 0.5).size == (298, 421), "render com superamostragem", str(doc.render(0, 0.5).size))
    checar(doc.render(0, 3.7).size == (2202, 3115), "render com zoom fracionário", str(doc.render(0, 3.7).size))
    extrema = doc.render(0, 1.0).convert("L").getextrema()
    checar(extrema[0] < 200, "página renderizada tem conteúdo", str(extrema))

    # --- texto -------------------------------------------------------- #
    palavras = doc.palavras(0)
    checar(len(palavras) > 50, "extrai palavras", str(len(palavras)))
    checar(palavras == sorted(palavras, key=lambda p: (p[5], p[6], p[7])), "palavras em ordem de leitura")

    texto = doc.texto_da_pagina(0)
    checar("Documento de teste" in texto, "remonta o texto", f"{len(texto)} caracteres")
    checar("\n" in texto, "preserva quebras de linha")

    indice_texto = doc.indice_texto(0)
    pos = texto.find("QUADRILATERO")
    alvo = list(indice_texto.indices_das_palavras(pos, pos + 12))
    escolhidas = [palavras[i][4] for i in alvo]
    checar(bool(escolhidas) and escolhidas[0].startswith("QUADR"),
           "mapa aponta para a palavra certa", str(escolhidas))

    # --- busca -------------------------------------------------------- #
    checar(len(doc.buscar("quadrilatero")) == 12, "busca sem diferenciar maiúsculas")
    checar(len(doc.buscar("QUADRILATERO", ignorar_maiusculas=False)) == 12, "busca diferencia maiúsculas")
    checar(len(doc.buscar("quadrilátero")) == 0, "acentos contam", "0 como esperado")
    checar(len(doc.buscar("QUADRI", palavra_inteira=True)) == 0, "palavra inteira rejeita prefixo", "0 como esperado")
    checar(len(doc.buscar("QUADRILATERO", palavra_inteira=True)) == 12, "palavra inteira aceita o termo")
    checar(len(doc.buscar("Documento de teste")) == 12, "busca por frase", "12 como esperado")
    checar(len(doc.buscar("instruções.")) == 72, "busca com pontuação", "72 como esperado")
    checar(len(doc.buscar("   ")) == 0, "termo vazio não retorna nada")
    checar(len(doc.buscar("zzz-inexistente")) == 0, "termo ausente não retorna nada")
    rechecado = doc.buscar("quadrilatero")
    checar(all(o.pagina < doc.n_paginas for o in rechecado), "índices de página válidos")

    # --- coordenadas: a matriz de rotação se sustenta sozinha --------- #
    # A fórmula de para_pixels é escrita à mão (é usada milhares de vezes por
    # realce). Esta checagem a prende à matriz que a alimenta, para página
    # normal e rotacionada: se o giro estivesse errado, os cantos trocados
    # apareceriam aqui.
    for indice, rotulo in ((0, "normal"), (doc.n_paginas - 1, "rotacionada")):
        matriz = doc.transformacao(indice, 1.7)
        iguais = True
        for palavra in doc.palavras(indice)[:40]:
            x0, y0, x1, y1 = palavra[:4]
            r = Rect(x0, y0, x1, y1)
            esperado = (
                matriz.a * x0 + matriz.c * y0 + matriz.e,
                matriz.b * x0 + matriz.d * y0 + matriz.f,
                matriz.a * x1 + matriz.c * y1 + matriz.e,
                matriz.b * x1 + matriz.d * y1 + matriz.f,
            )
            obtido = doc.para_pixels(indice, r, 1.7)
            esperado = (min(esperado[0], esperado[2]), min(esperado[1], esperado[3]),
                        max(esperado[0], esperado[2]), max(esperado[1], esperado[3]))
            if (abs(esperado[0] - obtido[0]) > 0.01 or abs(esperado[1] - obtido[1]) > 0.01
                    or abs(esperado[2] - obtido[2]) > 0.01 or abs(esperado[3] - obtido[3]) > 0.01):
                iguais = False
                break
        checar(iguais, f"para_pixels concorda com a matriz (página {rotulo})")

    # --- o giro realmente põe o realce em cima da tinta ---------------- #
    # Fecha o ciclo: a matriz pode ser coerente e ainda assim estar errada se
    # o tamanho da página girada não bater com a altura usada na inversão do Y.
    ultima = doc.n_paginas - 1
    largura_rot, altura_rot = doc.retangulo(ultima).width, doc.retangulo(ultima).height
    checar(altura_rot < largura_rot, "a página girada é paisagem", f"{largura_rot:.0f}x{altura_rot:.0f}")

    # --- realce alinhado ao texto, inclusive em página rotacionada ---- #
    checar(testar_realce(doc, 0, palavras[3]), "realce acerta o texto (página 1)")
    palavras_rot = doc.palavras(ultima)
    checar(len(palavras_rot) > 5, "extrai texto da página rotacionada", str(len(palavras_rot)))
    achadas = [p for p in palavras_rot if testar_realce(doc, ultima, p)]
    checar(len(achadas) >= len(palavras_rot) - 1,
           "realce acerta o texto na página rotacionada",
           f"{len(achadas)}/{len(palavras_rot)}")

    doc.fechar()

    # --- rotação ------------------------------------------------------- #
    testar_rotacao(pdf)

    # --- senha -------------------------------------------------------- #
    testar_senha()

    print()
    if FALHAS:
        print(f"{len(FALHAS)} teste(s) falharam:")
        for falha in FALHAS:
            print(f"  - {falha}")
        return 1
    print("Todos os testes passaram.")
    return 0


def testar_rotacao(pdf: Path) -> None:
    """Giro de páginas: ângulo, coerência de geometria e gravação.

    O que vale aqui não é o ângulo — é a coerência. Girar sem invalidar a
    medida da página não dá erro nem aviso: dá uma página amassada na tela, o
    tipo de defeito que passa numa olhada rápida e só aparece quando alguém
    compara a proporção com a original. Por isso o teste olha a medida, e não
    só se o render levantou erro.
    """
    pasta = Path(tempfile.mkdtemp(prefix="editepdf-giro-"))
    doc = Documento(pdf)

    # --- ângulo ------------------------------------------------------- #
    checar(doc.rotacao(0) == 0, "página começa em 0°", str(doc.rotacao(0)))
    checar(doc.girar(0, 90, relativo=True) == 90, "giro relativo soma ao atual")
    checar(doc.girar(0, 90, relativo=True) == 180,
           "cinco botões dariam 450°, não 90°", str(doc.rotacao(0)))
    checar(doc.girar(0, 90) == 90, "giro absoluto define a orientação final",
           str(doc.rotacao(0)))
    checar(doc.girar(0, -90, relativo=True) == 0, "giro relativo para trás",
           str(doc.rotacao(0)))
    checar(doc.girar(0, 100) == 90, "ângulo fora de esquadro arredonda",
           str(doc.rotacao(0)))
    checar(doc.girar(0, -90) == 270, "negativo vira o equivalente positivo",
           str(doc.rotacao(0)))
    doc.girar(0, 0)

    # --- geometria coerente ------------------------------------------- #
    retrato = doc.tamanho(0, 1.0)
    doc.girar(0, 90, relativo=True)
    paisagem = doc.tamanho(0, 1.0)
    checar(paisagem == (retrato[1], retrato[0]),
           "girar 90° troca largura por altura", f"{retrato} -> {paisagem}")

    imagem = doc.render(0, 1.0)
    checar(imagem.size == paisagem,
           "render sai na proporção nova, sem esticar",
           f"{imagem.size} vs {paisagem}")

    # Conferir render() contra tamanho() não pega o defeito: os dois leem a
    # mesma medida errada e concordam. Aqui a referência é o próprio PDFium,
    # então o render é julgado por fora da nossa camada.
    pdfium_diz = tuple(round(v) for v in doc._page(0).get_size())
    checar(imagem.size == pdfium_diz,
           "render concorda com o tamanho que o PDFium informa",
           f"{imagem.size} vs {pdfium_diz}")

    # O realce é a prova de que a matemática de coordenadas continua valendo
    # para um ângulo que o usuário escolheu, e não só para o /Rotate que veio
    # no arquivo.
    palavras = doc.palavras(0)[:30]
    com_tinta = sum(1 for p in palavras if testar_realce(doc, 0, p))
    checar(com_tinta >= len(palavras) - 3,
           "realce acerta o texto depois do giro do usuário",
           f"{com_tinta}/{len(palavras)}")

    # As páginas seguintes não podem se deslocar: só a girada muda de forma.
    intacta = doc.tamanho(1, 1.0)
    checar(intacta == retrato, "página vizinha continua igual", str(intacta))

    doc.girar(0, 0)
    checar(doc.tamanho(0, 1.0) == retrato, "voltar a 0° devolve a medida",
           str(doc.tamanho(0, 1.0)))

    # --- girar não perde texto ----------------------------------------- #
    # O PDFium devolve o texto na ordem da página COMO EXIBIDA, então o /Rotate
    # muda a ordem das linhas (defeito pré-existente, visível na página 13 do
    # fixture, que já vem girada no arquivo). O conjunto de palavras não muda —
    # é isso que está protegido aqui: girar nunca pode fazer o leitor perder
    # texto, nem quebrar a busca.
    antes_texto = Documento(pdf).texto_da_pagina(2)
    doc.girar(1, 90, relativo=True)
    doc.girar(2, 180, relativo=False)
    depois_texto = doc.texto_da_pagina(2)
    checar(sorted(antes_texto.split()) == sorted(depois_texto.split()),
           "girar não perde nem troca nenhuma palavra",
           f"{len(antes_texto)} vs {len(depois_texto)} chars")
    achados = [o for o in doc.buscar("contratos") if o.pagina == 2]
    checar(len(achados) > 0, "a busca continua achando na página girada",
           str(len(achados)))
    doc.girar(1, 0)
    doc.girar(2, 0)

    # --- o disco só muda com salvar ------------------------------------ #
    original = pdf.read_bytes()
    doc.girar(3, 90, relativo=True)
    checar(pdf.read_bytes() == original,
           "girar não toca o arquivo do usuário (só na memória)")

    destino = pasta / "girado.pdf"
    palavras_1 = len(doc.palavras(1))
    doc.salvar(destino)
    doc.fechar()

    reaberto = Documento(destino)
    checar(reaberto.rotacao(3) == 90, "o giro sobrevive à gravação",
           str(reaberto.rotacao(3)))
    checar(reaberto.n_paginas == 13, "a gravação preserva as páginas",
           str(reaberto.n_paginas))
    checar(reaberto.titulo == "Documento de exemplo", "preserva o título",
           reaberto.titulo)
    checar(len(reaberto.palavras(1)) == palavras_1,
           "preserva o texto de ponta a ponta",
           f"{len(reaberto.palavras(1))} vs {palavras_1}")
    checar(reaberto.tamanho(3, 1.0) == (842, 595),
           "a página gravada já abre no tamanho novo", str(reaberto.tamanho(3, 1.0)))
    reaberto.fechar()

    # --- destino impossível -------------------------------------------- #
    doc = Documento(pdf)
    try:
        doc.salvar(pasta / "sem-pasta" / "x.pdf")
        falhou = False
    except ErroGravacao:
        falhou = True
    checar(falhou, "destino impossível vira ErroGravacao, não traceback")
    doc.fechar()

    # --- senha preservada ---------------------------------------------- #
    protegido = Path(__file__).with_name("protegido.pdf")
    if not protegido.exists():
        print("[pula] protegido.pdf não encontrado: teste de senha na gravação pulado")
        return

    copia = pasta / "protegido-girado.pdf"
    doc = Documento(protegido, senha="segredo")
    doc.girar(0, 90, relativo=True)
    doc.salvar(copia)
    doc.fechar()
    try:
        Documento(copia).fechar()
        preservou = False
    except ErroSenha:
        preservou = True
    checar(preservou, "a gravação mantém a senha do documento")
    checar(Documento(copia, senha="segredo").rotacao(0) == 90,
           "o giro foi gravado no PDF protegido")


def testar_senha() -> None:
    """PDF protegido: recusa abrir sem senha / com senha errada.

    O arquivo é criado por ``criar_pdf_teste.py``; se não existir, o teste
    avisa em vez de estourar.
    """
    caminho = Path(__file__).with_name("protegido.pdf")
    if not caminho.exists():
        print("[FALHA] protegido.pdf não encontrado: rode criar_pdf_teste.py")
        FALHAS.append("protegido.pdf ausente")
        return

    for rotulo, senha, deve_funcionar in (
        ("sem senha", None, False),
        ("senha errada", "errada", False),
        ("senha correta", "segredo", True),
    ):
        try:
            documento = Documento(caminho, senha=senha)
            documento.fechar()
            abriu = True
        except ErroSenha:
            abriu = False
        checar(abriu == deve_funcionar, f"PDF protegido: {rotulo}", "abriu" if abriu else "recusou")


if __name__ == "__main__":
    raise SystemExit(main())