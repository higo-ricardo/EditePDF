# Changelog — EditePDF

Todas as mudanças relevantes do projeto. O formato segue, na medida do possível,
o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/), e o versionamento
segue o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

A **versão corrente tem uma única fonte**: `__version__` em
`src/editepdf/__init__.py`. O `pyproject.toml` a lê de lá
(`[tool.setuptools.dynamic]`), então não há dois números para manter em sincronia.

## [Não lançado]

Ainda **não há tag nem release** publicada. Esta seção acumula o que existe no
programa até o primeiro lançamento. A versão de trabalho é a de
`src/editepdf/__init__.py`.

### Adicionado

- **Leitura e navegação**: rolagem contínua com todas as páginas emendadas;
  página anterior/próxima, primeira/última, ir para página e rolar uma tela;
  retomada de leitura de onde parou; lista de arquivos recentes; abertura de
  PDFs protegidos por senha; barra de status com página atual e progresso;
  tela inicial quando não há documento aberto.
- **Busca de texto**: busca em todas as páginas, com realce em amarelo
  (`#ffd94d`) e ocorrência atual em laranja (`#ff8c42`); navegação por `F3` /
  `Shift+F3`; opções de ignorar maiúsculas e casar palavra inteira; funciona em
  páginas giradas.
- **Seleção e cópia**: seleção por arraste com cópia automática; duplo clique
  seleciona a linha; `Ctrl+A` seleciona a página; `Ctrl+C` copia e `Ctrl+V`
  mostra o texto no lugar; hifenização de fim de linha respeitada na cópia.
- **Zoom**: aumentar/reduzir; ajustar à largura, à página inteira e mostrar
  todas; `Ctrl` + roda do mouse mantendo o ponto sob o cursor; popover de zoom.
- **Rotação**: girar a página atual de forma relativa (`Alt+Shift+←/→`); girar
  um intervalo de páginas para um ângulo absoluto, com confirmação
  (`Ctrl+Shift+R`); *Salvar como…* (`Ctrl+Shift+S`) grava uma cópia com os giros.
  A rotação é de visualização e só vai para o disco a pedido do usuário.
- **Aparência e janela**: temas claro e escuro, com preferência lembrada; tela
  cheia; *Ajuda → Atalhos de teclado* (`F1`) e *Sobre o EditePDF*; dicas
  (tooltips) nos botões; janela, zoom e preferências salvos entre sessões.
- **Empacotamento**: ícone do aplicativo multirresolução (`assets/editepdf.ico`,
  16–256) e imagem (`assets/editepdf.png`), gerados da arte-mestre por
  `assets/gerar_icones.py`; recurso de versão/fabricante embutido no `.exe`
  (Propriedades → Detalhes).
- **`--autoteste ARQUIVO`**: modo headless que abre o PDF e rasteriza a 1ª
  página, sem criar janela — prova, no CI, que o motor empacotado funciona.
- **Build em pasta (onedir)**: `EditePDF.spec` ganhou o modo
  `EDITEPDF_MODO=onedir` (o padrão continua onefile). É a base do instalador;
  abre mais rápido e não extrai para `%TEMP%` a cada uso.
- **Instalador Windows (Inno Setup)**: `instalador/EditePDF.iss` — instalação
  por máquina (padrão) ou por usuário, atalho no Menu Iniciar (e, opcional, na
  Área de Trabalho), associação **opcional** de `.pdf`, EULA (`LicenseFile`),
  desinstalador e `licenses/` visível ao lado do executável (Cláusula 8.2).
- **Distribuição**: o job `pacote` do CI passou a produzir também o **zip
  portátil** (com `LICENSE` e `licenses/`) e o **instalador** `EditePDF-Setup`.
- **Release automático**: `.github/workflows/release.yml` publica um Release ao
  empurrar uma tag `v*`, anexando os binários, `SHA256SUMS.txt` (formato
  `sha256sum`) e um inventário de dependências; antes de publicar, confere que a
  tag bate com `__version__`. O empacotamento virou um workflow reutilizável
  (`empacotar.yml`), compartilhado com o CI — sem passos duplicados.
- **Assinatura de código (opcional)**: o empacotamento assina o executável
  portátil, o executável interno e o instalador com `signtool` e timestamp
  RFC 3161, quando os secrets do certificado existem. Sem eles, os binários saem
  sem assinatura e o log avisa.

### Alterado

- `pyproject.toml`: a versão passou a ser dinâmica, lida de
  `editepdf.__version__` (fim da divergência entre `0.1.0` e `1.0.0`).
- `pyproject.toml`: o entry point `editepdf` corrigido para
  `editepdf.core.app:main` (antes apontava para um módulo inexistente).
- `pyproject.toml`: `authors` passou a nomear o titular — AltCode Soluções
  Digitais LTDA.
- `LICENSE`: razão social e CNPJ preenchidos na Cláusula 1.1. **O CNPJ é um
  placeholder** (`12.345.678/0001-95`) e precisa ser trocado pelo real antes de
  qualquer distribuição.
- *Ajuda → Sobre o EditePDF*: passou a creditar o **FreeType** (cláusula de
  crédito da FTL) e a identificar o titular. O crédito também consta no README
  e a licença completa em `licenses/FreeType-FTL.txt`.

### Corrigido

- **CI — verificação de empacotamento.** A checagem procurava `pdfium.dll` em
  `build/`, o que não existe no formato onefile (a DLL viaja dentro do pacote):
  falhava ou passava a vazio. Agora o CI roda o próprio binário
  (`--autoteste`) e confere o recurso de versão. `Start-Process -Wait` é
  obrigatório — um `.exe` `console=False` não é aguardado por `&`.
- **`pip install` estava quebrado**: `project.urls` tinha placeholders
  (`[URL DO SITE]`) que o setuptools recusa ("must be url"), impedindo gerar até
  o *metadata*. Corrigido para a URL real do repositório.

### Notas

- **Sem motor AGPL**: o PDF é lido com pypdfium2/PDFium; nenhuma dependência de
  PyMuPDF.
- **Software proprietário**: distribuído sob o `LICENSE` do repositório, que
  ainda tem campos a preencher antes de uma distribuição comercial.
