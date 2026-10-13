# EditePDF

Um leitor e editor de PDF para Windows, feito em **Python + Tkinter**, com navegação,
busca de texto e seleção/cópia. Abre qualquer arquivo `.pdf`, inclusive os
protegidos por senha, e retoma de onde você parou na última sessão.

![Janela principal](testes/captura_inicial.png)

## O que ele faz

**Navegação**
- Rolagem contínua, com todas as páginas emendadas
- Página anterior / próxima, primeira / última, e um campo para ir direto à página
- Retoma a leitura de onde parou ao reabrir o arquivo
- Lista dos últimos arquivos abertos

**Busca de texto**
- Busca em todas as páginas, com o resultado destacado na cor laranja
- `F3` / `Shift+F3` percorrem as ocorrências, e a tela acompanha
- Opções de ignorar maiúsculas e de casar palavra inteira
- Funciona inclusive em páginas giradas

![Busca](testes/captura_busca.png)

**Seleção e cópia**
- Arraste com o mouse para selecionar um trecho: a cópia é automática
- Duplo clique seleciona a linha inteira
- `Ctrl+A` seleciona a página, `Ctrl+C` copia, `Ctrl+V` mostra o texto no lugar
- Quebras de linha e hifenização de fim de linha são respeitadas na cópia

![Seleção](testes/captura_selecao.png)

**Zoom**
- `Ctrl+` / `Ctrl+-`, `Ctrl+0` (ajustar à largura), `Ctrl+1` (página inteira),
  `Ctrl+2` (mostrar todas)
- `Ctrl` + roda do mouse dá zoom rápido, mantendo o ponto sob o cursor parado
- No modo "ajustar à largura", o documento acompanha o redimensionamento da janela

**Outros**
- Tela cheia (`F11`), lista de atalhos (`F1`)
- PDFs com senha abrem normalmente, com o diálogo de senha
- Janela e preferências salvas entre sessões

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

`build/` e `dist/` são artefatos: o `.gitignore` os exclui, mas o `.spec` não.

Duas observações que só aparecem na hora de empacotar:

- **O motor do PDFium vem num pacote à parte**, o `pypdfium2_raw`, com o
  `pdfium.dll` ao lado do módulo. O `pypdfium2` resolve o caminho da DLL em
  relação ao próprio `__file__`, então o `.spec` precisa preservar essa
  estrutura — senão o executável abre e falha na hora de carregar um PDF.
- **A pasta `licenses/` é embutida no executável.** A Cláusula 8.2 do `LICENSE`
  e as próprias licenças BSD-3, Apache-2.0 e MIT-CMU exigem que os textos
  acompanhem qualquer distribuição. Não remova essa linha do `.spec`.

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
| `F11` / `F1` | Tela cheia / atalhos |
| `Esc` | Fechar a busca / limpar a seleção |

A lista completa está no próprio programa, em **Ajuda → Atalhos de teclado**.

## Como o programa é organizado

```
main.py                     ponto de entrada
executar.bat                atalho para abrir sem digitar comandos
src/editepdf/
  app.py                    janela: menus, barras, atalhos
  visualizador.py           rolagem contínua, zoom, seleção, realces
  documento.py              leitura do PDF (pypdfium2): render, texto, busca
  selecao.py                retângulo do mouse -> texto selecionado
  busca.py                  resultados da busca e a barra de busca
  config.py                 preferências salvas em JSON
  dialogo.py                senha, ir para página, lista de atalhos
  dica.py                   dicas dos botões
  tema.py                   cores e espaçamentos
testes/
  criar_pdf_teste.py        gera o exemplo.pdf (13 páginas, uma girada)
  pdf_escrita.py            escritor de PDF em Python puro
  protegido.pdf             página com senha (versionada, não gerada)
  testar_documento.py       33 verificações da camada de PDF
  testar_interface.py       62 verificações da janela, com capturas de tela
licenses/                   textos de licença dos componentes de terceiros
```

### Decisões que valem uma explicação

**Só as páginas visíveis existem na tela.** Cada página é um `Canvas` criado
sob demanda quando entra perto do campo de visão e destruído quando sai. Por
issso um PDF de 5.000 páginas abre na hora e a memória não cresce com o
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
python testes/criar_pdf_teste.py    # gera o exemplo.pdf e confere os dois
python testes/testar_documento.py   # camada de PDF (sem interface)
python testes/testar_interface.py   # janela inteira, com capturas de tela
```

Os testes de interface abrem a janela de verdade, simulam navegação, zoom,
seleção, busca e retomada de leitura, e salvam as imagens da tela em
`testes/captura_*.png` — úteis para conferir o resultado a olho.

**Os PDFs de teste são escritos do zero**, por `testes/pdf_escrita.py`, usando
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
- **Não há anotações, favoritos nem impressão** — o foco é em ler.
- A seleção segue um retângulo: ao arrastar atravessando várias linhas, entram
  as palavras que o retângulo toca, como na maioria dos leitores simples.

## Licença

Este programa é **software proprietário** e sua distribuição é regida pelo
[`LICENSE`](LICENSE). O arquivo contém os termos de uso e o **Anexo I**, com
os avisos de copyright dos componentes de terceiros.

O EditePDF é construído sobre componentes de licenças livres — pypdfium2/PDFium
(BSD-3-Clause ou Apache-2.0), Pillow (MIT-CMU), Python (PSF v2) e Tcl/Tk
(estilo BSD) — que **permitem uso comercial proprietário sem royalties e sem
obrigação de abrir o código deste programa**. As cópias das respectivas
licenças acompanham a instalação na pasta `licenses/`.