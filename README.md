# EditePDF

Um leitor e editor de PDF para Windows, feito em **Python + Tkinter**, com navegação,
busca de texto e seleção/cópia. Abre qualquer arquivo `.pdf`, inclusive os
protegidos por senha, e retoma de onde você parou na última sessão.

![Janela principal](tests/captura_inicial.png)

## O que ele faz

Registro completo do que já está implementado. O que ainda não existe — exibição
de página única/dupla, leitura em voz alta e impressão — está em
[`ROADMAP.md`](docs/ROADMAP.md).

**Leitura e navegação**
- Rolagem contínua, com todas as páginas emendadas
- Página anterior / próxima, primeira / última, e um campo para ir direto à página
- Rolagem de uma tela com `Page Up` / `Page Down`
- Retoma a leitura de onde parou ao reabrir o arquivo
- Lista dos últimos arquivos abertos, com a opção de limpar a lista
- Abre PDFs protegidos por senha, pelo diálogo de senha
- Barra de status com a página atual e o progresso de carregamento
- Tela inicial (estado vazio) quando nenhum documento está aberto

**Busca de texto**
- Busca em todas as páginas: as ocorrências ficam em **amarelo** e a ocorrência
  atual em **laranja**
- `F3` / `Shift+F3` percorrem as ocorrências, e a tela acompanha
- Opções de ignorar maiúsculas e de casar palavra inteira
- Funciona inclusive em páginas giradas

![Busca](tests/captura_busca.png)

**Seleção e cópia**
- Arraste com o mouse para selecionar um trecho: a cópia é automática
- Duplo clique seleciona a linha inteira
- `Ctrl+A` seleciona a página, `Ctrl+C` copia, `Ctrl+V` mostra o texto no lugar
- Quebras de linha e hifenização de fim de linha são respeitadas na cópia
- A seleção aparece em **azul**, por cima do realce da busca

![Seleção](tests/captura_selecao.png)

**Zoom**
- `Ctrl+` / `Ctrl+-`, `Ctrl+0` (ajustar à largura), `Ctrl+1` (página inteira),
  `Ctrl+2` (mostrar todas)
- `Ctrl` + roda do mouse dá zoom rápido, mantendo o ponto sob o cursor parado
- Popover de zoom ao clicar no indicador da barra de ferramentas
- No modo "ajustar à largura", o documento acompanha o redimensionamento da janela

**Rotação**
- `Alt+Shift+←` / `Alt+Shift+→` giram a página atual — relativo, como em qualquer leitor
- `Ctrl+Shift+R` gira um conjunto de páginas para uma orientação escolhida
  (`1-3, 7, 10-`; campo vazio = todas), com ângulo absoluto
- Girar é instantâneo e reversível: nada é gravado sem *Salvar como…*
- Busca, realce e seleção continuam alinhados na página girada

**Aparência e janela**
- Tema claro e tema escuro, com a preferência lembrada entre sessões
- Tela cheia (`F11`)
- *Ajuda → Atalhos de teclado* (`F1`) e *Sobre o EditePDF*
- Janela, zoom e preferências salvas entre sessões
- Dicas (tooltips) nos botões

## Instalação

Precisa do Python 3.10 ou mais novo.

```bash
python -m pip install -r requirements.txt
```

## Como usar

```bash
python main.py                  # reabre o último arquivo lido
python main.py contrato.pdf     # abre um arquivo específico
```

Ou dê duplo clique em `executar.bat`. Para associar arquivos `.pdf` ao programa,
crie um atalho para `executar.bat` e marque "usar como destino para arquivos .pdf".

## Gerar o .exe

O programa também roda direto, mas um `.exe` dispensa o Python na máquina de
quem usa. A receita de build é `EditePDF.spec`, que fica versionado no
repositório — é a única documentação de como o executável é montado.

```bash
python -m pip install -r requirements.txt
python -m pip install pyinstaller

python -m PyInstaller EditePDF.spec --noconfirm --clean
```

O resultado é `dist/EditePDF.exe`, um arquivo único de **21 MB** que não precisa
de nada instalado. A janela abre em cerca de 0,25 s.

Para conferir que o motor foi embutido sem abrir a janela:

```bash
dist\EditePDF.exe --autoteste tests\exemplo.pdf   # sai com 0 se abrir e rasterizar
```

`build/` e `dist/` são artefatos: o `.gitignore` os exclui, mas o `.spec` não.

Três observações que só aparecem na hora de empacotar:

- **O motor do PDFium vem num pacote à parte**, o `pypdfium2_raw`, com o
  `pdfium.dll` ao lado do módulo. O `pypdfium2` resolve o caminho da DLL em
  relação ao próprio `__file__`, então o `.spec` precisa preservar essa
  estrutura — senão o executável abre e falha na hora de carregar um PDF.
- **A pasta `licenses/` é embutida no executável.** A Cláusula 8.2 do `LICENSE`
  e as próprias licenças BSD-3, Apache-2.0 e MIT-CMU exigem que os textos
  acompanhem qualquer distribuição. Não remova essa linha do `.spec`.
- **O ícone e o recurso de versão entram sozinhos.** O `.spec` lê a versão de
  `src/editepdf/__init__.py`, gera o recurso de versão do Windows (fabricante,
  versão, descrição) e usa `assets/editepdf.ico`. Para regerar o ícone a partir
  da arte-mestre: `python assets/gerar_icones.py`.

### Instalador (Windows)

Para distribuir com instalador, o mesmo `.spec` gera uma **pasta** (onedir) em
vez do arquivo único. A pasta abre mais rápido — não extrai para `%TEMP%` a cada
uso — e é o que o instalador consome:

```powershell
$env:EDITEPDF_MODO = "onedir"
python -m PyInstaller EditePDF.spec --noconfirm --clean   # -> dist\EditePDF\

iscc /DVERSAO=1.0.0 instalador\EditePDF.iss               # -> instalador\Output\
```

`instalador/EditePDF.iss` é a receita do [Inno Setup](https://jrsoftware.org/isinfo.php):
instalação por máquina (o padrão) ou por usuário, atalho no Menu Iniciar,
associação **opcional** de `.pdf`, EULA a partir do próprio `LICENSE`, e
desinstalador. Como o `.spec`, a receita é versionada e a saída não. O job
`pacote` do CI monta as duas coisas — o zip portátil e o instalador.

### Publicar uma versão

Ao empurrar uma tag (`v1.0.0`), o GitHub Actions publica um Release com o `.exe`
portátil, o instalador, os checksums (`SHA256SUMS.txt`) e um inventário de
dependências. Antes de publicar, ele confere que a tag bate com `__version__`.
Como ligar a assinatura de código (dois secrets) está em
`docs/DISTRIBUICAO.md`.

## Atalhos

| Atalho | Ação |
|---|---|
| `Ctrl + O` | Abrir um PDF |
| `Ctrl + W` | Fechar o documento |
| `Ctrl + F` | Buscar texto |
| `F3` / `Shift + F3` | Próximo / resultado anterior |
| `Ctrl + C` / `Ctrl + A` / `Ctrl + V` | Copiar / selecionar a página / mostrar o texto |
| `Ctrl + +` / `Ctrl + -` | Aumentar / reduzir o zoom |
| `Ctrl + 0` / `Ctrl + 1` / `Ctrl + 2` | Largura / página inteira / todas as páginas |
| `Alt + ←` / `Alt + →` | Página anterior / próxima |
| `Home` / `End` | Primeira / última página |
| `Ctrl + G` | Ir para a página |
| `Alt + Shift + ←` / `→` | Girar a página atual |
| `Ctrl + Shift + R` | Girar páginas (ângulo e intervalo) |
| `Ctrl + Shift + S` | Salvar a cópia como outro arquivo |
| `F11` / `F1` | Tela cheia / atalhos |
| `Esc` | Fechar a busca / limpar a seleção |

A lista completa está no próprio programa, em **Ajuda → Atalhos de teclado**.

## Como o programa é organizado

```
main.py                     ponto de entrada
executar.bat                atalho para abrir sem digitar comandos
EditePDF.spec               receita do PyInstaller (build do .exe)
instalador/EditePDF.iss     receita do instalador (Inno Setup)
assets/                     ícone: arte-mestre, editepdf.ico/.png, gerar_icones.py
src/editepdf/
  core/
    app.py                  janela: menus, barras, atalhos
    abertura.py             abrir arquivo, recentes, senha
    config.py               preferências salvas em JSON
  pdf/
    documento.py            leitura do PDF (pypdfium2): render, texto, busca, giro
    visualizador.py         rolagem contínua, zoom, seleção, realces
    selecao.py              retângulo do mouse -> texto selecionado
    busca.py                resultados da busca e a barra de busca
  ui/
    menus.py                faixa de menus, suspensos e atalhos
    barra_ferramentas.py    barra superior (abrir, zoom, busca)
    barra_status.py         página atual e progresso
    estado_vazio.py         tela inicial sem documento
    dialogo.py              senha, ir para página, giro, lista de atalhos
    dica.py                 dicas dos botões
    estilos/                tokens (tokens.py) e tema (tema.py)
  widgets/                  componentes reutilizáveis (base, botao, icone)
tests/
  criar_pdf_teste.py        gera o exemplo.pdf (13 páginas, uma girada)
  pdf_escrita.py            escritor de PDF em Python puro
  protegido.pdf             página com senha (versionada, não gerada)
  testar_documento.py       57 verificações da camada de PDF
  testar_interface.py       116 verificações da janela, com capturas de tela
  test_arquitetura.py       21 regras de arquitetura (AST) e do design system
licenses/                   textos de licença dos componentes de terceiros
```

### Decisões que valem uma explicação

**Só as páginas visíveis existem na tela.** Cada página é um `Canvas` criado
sob demanda quando entra perto do campo de visão e destruído quando sai. Por
isso um PDF de 5.000 páginas abre na hora e a memória não cresce com o
documento.

**O texto é renderizado acima do tamanho final.** Ao aproximar menos que 100%,
a página é desenhada maior e reduzida com LANCZOS: o texto continua nítido em
vez de ficar serrilhado.

**A busca monta um índice de texto por página.** As palavras viram um texto
corrido com um mapa de posições. Isso dá busca por frase, diferenciação de
maiúsculas e palavra inteira de forma simples, e trata a hifenização de fim de
linha ("admi-\nnistração" vira "administração").

**Coordenadas de página girada.** O PDFium devolve as caixas de caractere em
coordenadas não rotacionadas e com o eixo Y apontando para cima, mas desenha a
página já girada e com Y para baixo. A inversão do eixo Y é feita já na
extração, e a matriz que reconcilia as duas coisas é montada por página e
conferida nos testes — sem isso, os realces caíam no lugar errado.

**Só o texto que cabe na página entra na busca.** O PDFium devolve também o que
transborda da borda, que o leitor não mostra. Palavras assim são descartadas na
extração, senão a busca encontraria algo invisível e o realce cairia em cima de
papel em branco.

## Testes

```bash
python tests/criar_pdf_teste.py    # gera o exemplo.pdf e confere os dois
python tests/testar_documento.py   # camada de PDF (sem interface)
python tests/testar_interface.py   # janela inteira, com capturas de tela
python tests/test_arquitetura.py   # regras de arquitetura (AST) e do design system
```

Os testes de interface abrem a janela de verdade, simulam navegação, zoom,
seleção, busca e retomada de leitura, e salvam as imagens da tela em
`tests/captura_*.png` — úteis para conferir o resultado a olho.

**Os PDFs de teste são escritos do zero**, por `tests/pdf_escrita.py`, usando
só a biblioteca padrão: o PDFium lê PDF, mas não escreve, e assim nenhum
arquivo de teste depende de biblioteca externa. O gerador usa as larguras
oficiais AFM das fontes base-14, para a quebra de linha sair igual à de um
escritor de verdade e os testes que contam caracteres serem estáveis.

O `protegido.pdf` (página com senha) **não é gerado**: cifrar um PDF exigiria
implementar o esquema padrão de segurança da ISO 32000-1, e o arquivo é
versionado no repositório. O `criar_pdf_teste.py` apenas confere que ele
continua se comportando. Nenhum teste depende de biblioteca externa.

## Limitações conhecidas

- **PDF digitalizado não tem texto para buscar nem copiar.** É uma limitação do
  formato: sem camada de texto, não há o que realçar. O leitor avisa nessa
  situação em vez de falhar em silêncio.
- **Ainda não há anotações, favoritos, página única/dupla, leitura em voz alta
  nem impressão** — o foco, por ora, é em ler. O que está planejado para cada um
  está em [`ROADMAP.md`](docs/ROADMAP.md).
- **Girar é de visualização.** O giro muda a tela na hora e o arquivo em disco
  só muda quando o próprio usuário pede, em *Arquivo → Salvar como…*. É o que
  mantém o giro reversível e sem risco: fechar sem salvar não perde nada, porque
  nada foi gravado.
- **Salvar reescreve o PDF inteiro.** Por isso assinatura digital e carimbo de
  tempo não sobrevivem — a confirmação de *Salvar como…* avisa antes. Texto,
  imagens e a senha do documento são mantidos.
- A seleção segue um retângulo: ao arrastar atravessando várias linhas, entram
  as palavras que o retângulo toca, como na maioria dos leitores simples.

## Arquitetura de pastas (design system)

O projeto foi reorganizado por **domínios** com uma separação de responsabilidades de três camadas: núcleo do aplicativo, interface e lógica de PDF.

```
src/editepdf/                    →  NEW ROOT
├── core/                         ← domínio: núcleo do app
│   ├── __init__.py
│   ├── app.py                    ← Aplicativo (main gui loop, troca_tema, gerenciamento global)
│   ├── abertura.py               ← abrir/arquivos/recentes/senha
│   └── config.py                 ← carregar/guardar config.json
│
├── ui/                           ← domínio: interface
│   ├── __init__.py
│   ├── menus.py                  ← menus, sub-menus, atalhos
│   ├── barra_ferramentas.py      ← toolbar
│   ├── barra_status.py           ← statusbar (progresso, página)
│   ├── estado_vazio.py           ← tela inicial
│   ├── popover_zoom.py         ← zoom popover
│   ├── dialogo.py                ← diálogo genérico de entrada
│   ├── dica.py                   ← dicas de uso
│   └── estilos/                  ← subdomínio: tokens + tema
│       ├── __init__.py           ← re-exporta TODOS os tokens e Tema
│       ├── tokens.py
│       └── tema.py
│
├── pdf/                          ← domínio: logica de documento
│   ├── __init__.py
│   ├── documento.py
│   ├── busca.py
│   ├── selecao.py
│   └── visualizador.py           ← visualiza pagina (canvas)
│
├── widgets/                      ← domínio: componentes reusaveis
│   ├── __init__.py
│   ├── base.py
│   ├── botao.py
│   └── icone.py
│
└── main.py                       ← entry point (tambem mantem imports antigos via __init__.py)
```

Fluxo de imports após a mudança:
```python
from editepdf.core.app import Aplicativo
from editepdf.pdf.documento import Documento
from editepdf.ui.menus import montar_menu
from editepdf.ui.estilos import tema_ativo
```

## Licença

Este programa é **software proprietário** e sua distribuição é regida pelo
[`LICENSE`](LICENSE). O arquivo contém os termos de uso e o **Anexo I**, com
os avisos de copyright dos componentes de terceiros.

O EditePDF é construído sobre componentes de licenças livres — pypdfium2/PDFium
(BSD-3-Clause ou Apache-2.0), Pillow (MIT-CMU), Python (PSF v2), Tcl/Tk
(estilo BSD) e FreeType (FTL) — que **permitem uso comercial proprietário sem
royalties e sem obrigação de abrir o código deste programa**. As cópias das
respectivas licenças acompanham a instalação na pasta `licenses/`.

O FreeType é usado por meio do PDFium (renderização de fontes). A licença FTL
pede que a documentação declare que o programa se baseia, em parte, no trabalho
do FreeType Team — o aviso aparece em *Ajuda → Sobre o EditePDF* e a licença
completa está em `licenses/FreeType-FTL.txt`.