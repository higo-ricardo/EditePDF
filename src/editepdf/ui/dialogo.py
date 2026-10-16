"""Diálogos do EditePDF: senha, ir para página, girar e lista de atalhos."""

from __future__ import annotations

import re

import tkinter as tk
from tkinter import ttk

from editepdf.ui.estilos import tema

# Um item de intervalo: a página "7", o fechado "1-3" ou o aberto "10-", que é
# a forma de pedir "até a última". O grupo do meio existe só para distinguir
# "não tem hífen" (página única) de "tem hífen mas nada depois" (até o fim): sem
# ele, "10-" seria lido como a página 10.
_ITEM = re.compile(r"^(\d+)(\s*-\s*(\d*))?$")

# A gramática inteira, conferida antes de ler qualquer número. Separar os itens é
# feito com um split simples, e split não distingue "vírgula a mais" de "vírgula
# seguida de espaço": as duas produzem um pedaço vazio. Por isso a forma geral é
# conferida aqui, e é ela que separa "4, 2, 3" (legítimo) de "1,,2" (dedo).
#
# O espaço NÃO separa itens, e é decisão: se separasse, "1 - 3" viraria três e o
# intervalo mais comum da gramática quebraria. Vírgula e ponto-e-vírgula separam.
_GRAMATICA = re.compile(
    r"\d+(?:\s*-\s*\d*)?(?:\s*[,;]\s*\d+(?:\s*-\s*\d*)?)*"
)

_ANGLOS = (
    (0, "0°  —  normal"),
    (90, "90°  —  deitada à direita"),
    (180, "180°  —  de cabeça para baixo"),
    (270, "270°  —  deitada à esquerda"),
)


def interpretar_intervalo(texto: str, total: int) -> list[int]:
    """Traduz ``"1-3, 7, 10-"`` em índices 0-based, na ordem digitada.

    Campo vazio significa **todas** as páginas. É o caso mais comum e não faz
    sentido obrigar alguém a digitar "1-200"; o vazio é resolvido aqui, antes
    de qualquer leitura, para que não signifique duas coisas ao mesmo tempo
    ("cancelou" e "todas").

    Levanta ``ValueError`` com uma mensagem já em português quando o texto não
    faz sentido. Traceback aqui seria inútil: quem digitou errado é o usuário,
    não o programa — o diálogo mostra a mensagem no lugar e deixa corrigir.

    Página repetida é o que a lista digitada significa, e não muda nada: girar
    duas vezes a mesma página para o mesmo ângulo dá o mesmo resultado.
    """
    bruto = texto.strip()
    if not bruto:
        return list(range(total))

    if _GRAMATICA.fullmatch(bruto) is None:
        raise ValueError(
            f"Não entendi “{bruto}”. Use 7, 1-3 ou 10-, separados por vírgula.")

    paginas: list[int] = []
    for pedaco in re.split(r"\s*[,;]\s*", bruto):
        achado = _ITEM.fullmatch(pedaco)
        if achado is None:  # inalcançável pela gramática conferida acima
            raise ValueError(f"Não entendi o trecho “{pedaco}”. Use 7, 1-3 ou 10-.")

        inicio = int(achado.group(1))
        hifen, digitos = achado.group(2), achado.group(3)

        if hifen is None:      # "7": página única
            fim = inicio
        elif not digitos:      # "10-": até a última
            fim = total
        else:                  # "1-3": intervalo fechado
            fim = int(digitos)

        if inicio > fim:
            raise ValueError(f"O intervalo {inicio}-{fim} está invertido.")
        if inicio < 1 or fim > total:
            raise ValueError(
                f"Fora do alcance: o documento tem {total} página(s), de 1 a {total}.")
        paginas.extend(range(inicio - 1, fim))

    return list(dict.fromkeys(paginas))  # mantém a ordem, tira a repetição


class _Resposta:
    """Guarda o que o usuário respondeu no diálogo."""

    def __init__(self):
        self.valor = None


def pedir_senha(pai: tk.Misc, nome_arquivo: str) -> str | None:
    """Pede a senha de um PDF protegido.

    Devolve a senha digitada, ou ``None`` se o usuário desistiu.
    """
    resposta = _Resposta()

    janela = tk.Toplevel(pai)
    janela.title("Senha necessária")
    janela.transient(pai)
    janela.resizable(False, False)
    janela.configure(bg=tema.tema_ativo.superficie)

    marco = ttk.Frame(janela, padding=16)
    marco.pack(fill=tk.BOTH, expand=True)

    # Sem glifo de cadeado: U+1F512 não existe na Segoe UI Symbol desta
    # máquina (mede igual ao .notdef) e o Tk não pinta emoji colorido.
    # Selo textual no lugar — sóbrio e sem tofu (ds.md §3).
    ttk.Label(marco, text="PDF PROTEGIDO",
              font=(tema.tema_ativo.fonte_instrumento[0],
                    tema.tema_ativo.fonte_instrumento[1] + 4,
                    "bold"),
              foreground=tema.tema_ativo.acento).pack()
    ttk.Label(
        marco,
        text=f"“{nome_arquivo}” está protegido por senha.",
        font=tema.tema_ativo.fonte,
    ).pack(pady=(4, 12))

    var = tk.StringVar()
    entrada = ttk.Entry(marco, textvariable=var, width=34, show="●", justify=tk.CENTER)
    entrada.pack()
    entrada.focus_set()

    def confirmar(_evento=None):
        resposta.valor = var.get()
        janela.destroy()

    def cancelar(_evento=None):
        resposta.valor = None
        janela.destroy()

    botoes = ttk.Frame(marco, padding=(0, 14, 0, 0))
    botoes.pack(fill=tk.X)
    ttk.Button(botoes, text="Cancelar", command=cancelar).pack(side=tk.RIGHT)
    ttk.Button(botoes, text="Abrir", command=confirmar).pack(side=tk.RIGHT, padx=(0, 6))

    entrada.bind("<Return>", confirmar)
    entrada.bind("<Escape>", cancelar)
    janela.protocol("WM_DELETE_WINDOW", cancelar)

    pai.wait_window(janela)
    return resposta.valor


def pedir_numero(
    pai: tk.Misc,
    titulo: str,
    mensagem: str,
    valor_inicial: int,
    maximo: int,
) -> int | None:
    """Pede um número de página. Devolve ``None`` se o usuário cancelar."""
    resposta = _Resposta()

    janela = tk.Toplevel(pai)
    janela.title(titulo)
    janela.transient(pai)
    janela.resizable(False, False)

    marco = ttk.Frame(janela, padding=16)
    marco.pack(fill=tk.BOTH, expand=True)
    ttk.Label(marco, text=mensagem).pack(anchor=tk.W, pady=(0, 8))

    var = tk.StringVar(value=str(valor_inicial))
    entrada = ttk.Entry(marco, textvariable=var, width=10, justify=tk.RIGHT, font=tema.tema_ativo.fonte_grande)
    entrada.pack(anchor=tk.W)
    entrada.select_range(0, tk.END)
    entrada.focus_set()

    def confirmar(_evento=None):
        try:
            numero = int(var.get())
        except ValueError:
            return
        if 1 <= numero <= maximo:
            resposta.valor = numero
            janela.destroy()

    def cancelar(_evento=None):
        resposta.valor = None
        janela.destroy()

    botoes = ttk.Frame(marco, padding=(0, 14, 0, 0))
    botoes.pack(fill=tk.X)
    ttk.Button(botoes, text="Cancelar", command=cancelar).pack(side=tk.RIGHT)
    ttk.Button(botoes, text="Ir", command=confirmar).pack(side=tk.RIGHT, padx=(0, 6))

    entrada.bind("<Return>", confirmar)
    entrada.bind("<Escape>", cancelar)
    janela.protocol("WM_DELETE_WINDOW", cancelar)

    pai.wait_window(janela)
    return resposta.valor


def pedir_giro(
    pai: tk.Misc,
    total: int,
    angulo_atual: int,
) -> tuple[int, list[int]] | None:
    """Pede a orientação final e quais páginas. ``None`` se o usuário cancelar.

    Devolve ``(angulo, indices)``, com os índices em base 0.

    Os dois dados ficam no mesmo diálogo porque são a mesma decisão: girar
    *estas* páginas para *esta* orientação. O ângulo é absoluto — o que o
    usuário vê é a orientação final da página, não um giro a somar —, que é a
    opção que sobrevive a um documento que já vem girado.
    """
    resposta = _Resposta()

    janela = tk.Toplevel(pai)
    janela.title("Girar páginas")
    janela.transient(pai)
    janela.resizable(False, False)

    marco = ttk.Frame(janela, padding=16)
    marco.pack(fill=tk.BOTH, expand=True)

    ttk.Label(marco, text="Orientação final (sentido horário):").pack(
        anchor=tk.W, pady=(0, 4))
    angulo = tk.IntVar(value=angulo_atual if angulo_atual in (0, 90, 180, 270) else 0)
    for valor, texto in _ANGLOS:
        ttk.Radiobutton(marco, text=texto, value=valor, variable=angulo).pack(anchor=tk.W)

    ttk.Label(marco, text=f"Páginas (1 a {total}; vazio = todas):").pack(
        anchor=tk.W, pady=(14, 4))
    var = tk.StringVar()
    entrada = ttk.Entry(marco, textvariable=var, width=26)
    entrada.pack(anchor=tk.W)
    entrada.focus_set()

    # A mensagem de erro mora no diálogo, não num traceback: quem digitou errado
    # é a pessoa, e o campo continua aberto para ela corrigir.
    erro = ttk.Label(marco, text="", foreground=tema.tema_ativo.erro,
                     wraplength=300, justify=tk.LEFT)
    erro.pack(anchor=tk.W, pady=(8, 0))

    def confirmar(_evento=None):
        try:
            indices = interpretar_intervalo(var.get(), total)
        except ValueError as falha:
            erro.configure(text=str(falha))
            return
        resposta.valor = (angulo.get(), indices)
        janela.destroy()

    def cancelar(_evento=None):
        resposta.valor = None
        janela.destroy()

    botoes = ttk.Frame(marco, padding=(0, 14, 0, 0))
    botoes.pack(fill=tk.X)
    ttk.Button(botoes, text="Cancelar", command=cancelar).pack(side=tk.RIGHT)
    ttk.Button(botoes, text="Girar", command=confirmar).pack(side=tk.RIGHT, padx=(0, 6))

    entrada.bind("<Return>", confirmar)
    entrada.bind("<Escape>", cancelar)
    janela.protocol("WM_DELETE_WINDOW", cancelar)

    pai.wait_window(janela)
    return resposta.valor


def mostrar_lista(pai: tk.Misc, titulo: str, itens: list[tuple[str, str]]) -> None:
    """Mostra uma janela com pares (tecla, descrição). Itens vazios são títulos."""
    janela = tk.Toplevel(pai)
    janela.title(titulo)
    janela.transient(pai)
    janela.geometry("420x520")
    janela.minsize(340, 320)

    moldura = ttk.Frame(janela, padding=10)
    moldura.pack(fill=tk.BOTH, expand=True)

    texto = tk.Text(moldura, wrap=tk.NONE, relief=tk.FLAT, background=tema.tema_ativo.papel,
                    font=tema.tema_ativo.fonte, padx=6, pady=6)
    barra = ttk.Scrollbar(moldura, orient=tk.VERTICAL, command=texto.yview)
    texto.configure(yscrollcommand=barra.set)
    barra.pack(side=tk.RIGHT, fill=tk.Y)
    texto.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    texto.tag_configure("titulo", font=tema.tema_ativo.fonte_forte,
                        foreground=tema.tema_ativo.acento, spacing1=8, spacing3=4)
    texto.tag_configure("tecla", font=tema.tema_ativo.fonte_numero)
    texto.tag_configure("descricao", foreground=tema.tema_ativo.texto_primario)

    for tecla, descricao in itens:
        if not tecla and descricao:
            texto.insert(tk.END, descricao + "\n", "titulo")
        elif not tecla:
            texto.insert(tk.END, "\n")
        else:
            texto.insert(tk.END, f"  {tecla:<28}", "tecla")
            texto.insert(tk.END, f"{descricao}\n", "descricao")

    texto.configure(state=tk.DISABLED)
    ttk.Button(janela, text="Fechar", command=janela.destroy).pack(pady=(0, 10))
    janela.protocol("WM_DELETE_WINDOW", janela.destroy)