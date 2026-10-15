# SPEC - Leitor de PDF

Especificacao do estado ATUAL do projeto, escrita para permitir a recriacao do
aplicativo em outra maquina a partir deste documento. Descreve o que existe em
08/10/2026: nao e roadmap, e retrato. Onde o texto diz "medido", a afirmacao
nasceu de uma medicao na execucao (secao 7), nao de leitura de terceiros.

Sumario: 1 identidade | 2 escopo | 3 arquitetura | 4 design de codigo |
5 requisitos funcionais | 6 requisitos nao funcionais | 7 decisoes medidas |
8 testes | 9 checklist de aceite | 10 pendencias.

## 1. Identidade do produto

- Nome: Leitor de PDF. Idioma de tudo: portugues do Brasil.
- Formato: pasta de 13 scripts Python. Sem instalador, sem empacotamento,
  sem banco, sem rede. O usuario entra na pasta e da dois cliques.
- Sete operacoes sobre PDF: extrair texto, extrair imagens, recortar paginas,
  girar, juntar, anonimizar, proteger.
- Duas portas para as mesmas sete operacoes:
  1. CONSOLE - duplo clique no script `PDF2*.py`: perguntas no terminal,
     resultado rolando no terminal. E a porta original e continua funcionando
     exatamente como sempre funcionou.
  2. JANELA - duplo clique em `INICIO.py`: um cartao por operacao, campos de
     texto e botoes, painel de previa e linha de estado. E a porta secundaria;
     ela nunca substituiu a primeira.
- As duas portas chegam nas MESMAS funcoes de trabalho: nenhuma logica de PDF
  foi reescrita para a interface. O que a interface acrescenta sao as
  perguntas que os scripts fazem no terminal e o lugar de ver o resultado
  antes de gravar.
- Toda gravacao e de arquivo NOVO. Sobrescrever a origem e recusado em codigo
  (alem do filtro do dialogo nativo).

## 2. Escopo

### 2.1 Dentro

- Leitura e escrita de PDF com `pypdf`; renderizacao/extraicao de imagens com
  `pypdfium2` (so o PDF2IMG).
- Console Windows com acentuacao (UTF-8 forcado) e janela Tkinter nativa.
- Nomenclatura derivada do arquivo de origem, gramatica unica de selecao de
  paginas, pedida de senha com confirmacao.

### 2.2 Fora (decisao, nao pendencia)

- OCR: PDF escaneado vira falha com explicacao ("precisaria de OCR"), nunca
  texto vazio gravado.
- Edicao de conteudo: texto, imagens embutidas e formularios nao sao tocados;
  as operacoes extraem, removem metadados/anotacoes, recortam, giram, juntam
  e cifram - nada mais.
- Limpeza de metadados em massa e exclusividade do PDF2META; todos os outros
  scripts AVISAM, no fim, que nao limpam.
- Dependencias novas: Pillow, reportlab e cryptography estao fora. O PNG e
  escrito a mao (zlib + struct) e a protecao usa RC4-128 justamente porque o
  AES do pypdf exige o pacote `cryptography`.
- Canvas, imagens de interface, sombras, cantos arredondados, animacoes.
- Multi-idioma, configuracoes, perfis, historico.

## 3. Arquitetura de software

### 3.1 Diagrama de dependencias

```
INICIO.py  (launcher: catalogo de cartoes)
   |
   v
operacoes.py  (as 7 telas + registro TELAS)
   |  \___ import TARDIO de PDF2*.py (dentro de cada tela)
   v
telas.py  (motor: montar_tela + MONTADORES + previa + linha de estado)
   |
   v
interface.py  (pecas com 2+ consumidores: tema, cartao, linhas, painel)
   |
   v
core.py  <---- PDF2*.py (os 7 scripts)
   ^
   +---- nomes.py  (nomenclatura; so stdlib)
```

Regras de dependencia (invariantes, verificaveis por grep):

- R1: `PDF2*.py` NUNCA importam `interface`, `telas`, `operacoes` ou `INICIO`.
  A seta e sempre de baixo para cima: quem chama conhece o chamado.
- R2: a interface importa scripts SOMENTE dentro da funcao da tela, nunca no
  topo do modulo. Motivo medido: import de topo executa o arquivo inteiro, e
  o PDF2IMG puxa o `pypdfium2` (~7 MB) - o launcher nao deveria pagar por
  isso para abrir a tela de Texto. O primeiro clique paga, os seguintes nao.
- R3: `core.py` nao importa nenhum modulo da pasta (nem `nomes`).
- R4: `interface.py` so importa `core`; `telas.py` importa `core`,
  `interface` e `nomes`; `operacoes.py` importa `core`, `interface`,
  `telas` (+ `nomes` e scripts, tardios).
- R5: nenhuma camada de janela chama `print()`. Confirmado por grep hoje:
  `operacoes.py`, `telas.py` e `interface.py` tem ZERO `print(`. O canal de
  mensagens da interface e `relatar()`, e so ele.

### 3.2 Inventario dos 13 arquivos

| arquivo | linhas | papel | consumidores |
|---|---:|---|---|
| `core.py` | 509 | base comum: console, dialogos, sessao, senha, gramatica de paginas, `Resultado` | os 7 scripts, `telas`, `interface`, `operacoes`, `INICIO` (tardio) |
| `nomes.py` | 151 | regra de nomenclatura de saida; so stdlib | META, PAGES, ROTATE, JOIN, `telas`, `operacoes` (tardio) |
| `interface.py` | 299 | tema + widgets reutilizaveis (peca com 2+ consumidores) | `telas`, `operacoes`, `INICIO` |
| `telas.py` | 476 | motor de tela: construtor declarativo, previa com cache, captura de saida | `operacoes` |
| `operacoes.py` | 875 | as 7 telas + `_ListaDeArquivos` + registro `TELAS` | `INICIO` |
| `INICIO.py` | 331 | launcher com um cartao por operacao e 2 layouts | (executavel) |
| `PDF2TXT.py` | 155 | extrair texto para `.txt` | `operacoes` (tardio) |
| `PDF2IMG.py` | 243 | extrair imagens embutidas (PNG escrito a mao) | `operacoes` (tardio) |
| `PDF2PAGES.py` | 422 | extrair/apagar/reordenar/dividir paginas | `operacoes` (tardio) |
| `PDF2ROTATE.py` | 260 | girar paginas (angulo absoluto) | `operacoes` (tardio) |
| `PDF2JOIN.py` | 275 | juntar varios PDFs em um | `operacoes` (tardio) |
| `PDF2META.py` | 278 | apagar autoria e anotacoes | `operacoes` (tardio) |
| `PDF2LOCK.py` | 170 | proteger com senha | `operacoes` (tardio) |

Total: 4444 linhas, 13 arquivos `.py`. Dependencias de terceiros: `pypdf`
(core + 6 scripts), `pypdfium2` (PDF2IMG no topo; `core.abrir_documento`
tardio), `tkinter` (stdlib). Nenhuma outra.

### 3.3 A porta CONSOLE: o molde de todo `main()`

Todo `main() -> int` segue a mesma sequencia, nesta ordem:

1. `configurar_console()` e a PRIMEIRA instrucao (e fica dentro de `main()`,
   nunca no topo do modulo: importar o arquivo nao pode mexer no console).
2. Banner `PDF2XXX - descricao.\n`.
3. Abertura via `sessao_pdf(convite)` (ou `janela_oculta()` proprio no IMG e
   JOIN): pedir arquivo, `abrir_leitor`, `desproteger` - nessa ordem.
   `None`/cancelamento => `return 1`.
4. Perguntas interativas (modo, angulo, paginas, senha) com:
   - reprocessamento em loop para entrada nao numerica ("Isso nao e um
     numero. Tente de novo.") em vez de traceback;
   - branco = cancelamento, com a frase "Operacao cancelada."
   - recusa com a razao concreta e volta ao menu, nao saida.
5. Fachada `realizar_*(...) -> Resultado`.
6. `print(resultado.mensagem)` (+ `detalhes` antes, quando existir) e
   `return 0 if resultado.ok else 1`. O return e DENTRO do bloco `with`
   (medido: return depois do `with` pulava o aviso pos-sucesso).
7. Aviso pos-sucesso (`Observacao: ...`) em PAGES, ROTATE e JOIN, impresso
   DEPOIS do `with` e so em caso de sucesso.

`main()` so delega: nao abre arquivo, nao valida, nao escolhe destino, nao
importa interface. Dialogo (`input`/`simpledialog`/`filedialog`) e a fronteira
legitima que fica nele ou nas funcoes de pergunta.

### 3.4 A porta JANELA: o molde de toda `tela_*`

1. Cartao clicado => `operacoes.TELAS[chave](janela)`.
2. Dentro da tela: `import PDF2X` (tardio), `if realizar is None: realizar =
   PDF2X.realizar_*` (injecao por padrao: producao passa nada, teste injeta
   fake), `telas.nova_janela(...)`, declaracao das `campos` (specs),
   `telas.montar_tela(...)`, ligacao das previas com `ao_notar_mudanca`.
3. `Executar`: `telas.abrir_origem` (abrir + senha) -> validacoes de campo
   (`conferir_destino`, parse de paginas) -> fachada -> `relatar(mensagem,
   erro=not ok)`.
4. Toda excecao inesperada dentro do executar vira linha vermelha
   (`try/except` em `ao_executar`): a tela nao morre no meio do trabalho.
5. Mensagens SEMPRE na linha de estado; painel (`tk.Text` somente-leitura)
   reservado a previa/ordem/plano. Zero `print`.

### 3.5 Registros (escalabilidade por declaracao)

| registro | onde | o que faz |
|---|---|---|
| `TELAS` | `operacoes.py` | chave da operacao -> funcao da tela; o launcher so mostra o que esta aqui |
| `CATALOGO` | `INICIO.py` | (chave, familia, letra, nome, descricao, script) das 7; filtrado por `TELAS` |
| `LAYOUTS` | `INICIO.py` | "colunas"/"linhas" -> funcao de disposicao |
| `MONTADORES` | `telas.py` | tipo de campo -> funcao que monta (10 tipos) |
| `CHAVES_OBRIGATORIAS` | `telas.py` | campos minimos de cada spec, com erro claro na montagem |
| `MODOS` | `PDF2PAGES.py` | chave -> (palavra do nome, rotulo, dica) |
| `MENSAGENS` | cada script | chave -> frase da operacao (uma frase, um endereco) |

Consequencia: 8a operacao = arquivo de tela novo + 1 linha em `TELAS` + 1 em
`CATALOGO`; 11o tipo de campo = funcao `_montar_x` + 1 linha em `MONTADORES`;
3o layout = funcao + 1 linha em `LAYOUTS`. Nenhum existente precisa mudar.

## 4. Design de codigo

### 4.1 Paradigma e estilo

- Procedural com nucleo funcional ("functional core, imperative shell").
  Ordem de passos e procedural (funcoes que chamam funcoes na ordem); o nucleo
  (gramatica, planos, extracao, nomenclatura) sao funcoes puras ou quase.
- Duas classes no projeto inteiro, ambas exigidas:
  `PDF2TXT.ErroDePagina` (transporta pagina + erro para alem do gerador) e
  `operacoes._ListaDeArquivos` (widget com estado proprio). Nenhuma hierarquia,
  nenhum framework de classes.
- Estado mutavel: so o Tkinter (`StringVar`, cache de previa de 1 entrada,
  `estado` da tela Paginas). Nucleo sem estado.
- Funcoes de trabalho nao perguntam nada ao usuario (21 funcoes, 517 linhas,
  medida); toda pergunta mora em `main()`/telas/dialogos.

### 4.2 Padroes em uso

1. **Facade** - as sete `realizar_*` sao o unico ponto que conhece a ordem
   completa da gravacao e as frases de saida. `main()` e tela chamam a
   fachada em vez de repetir a ordem cada um.
   - `realizar_texto(leitor, destino)`
   - `realizar_imagens(documento, origem, pasta)` (fecha o documento)
   - `realizar_recorte(leitor, origem, grupos, total, destino="", pasta="")`
   - `realizar_giro(leitor, destino, angulo, paginas)`
   - `realizar_juncao(origens, destino)`
   - `realizar_anonimizacao(leitor, destino)`
   - `realizar_protecao(leitor, destino, senha, confirmar)`
2. **Value Object** - `core.Resultado(NamedTuple)`: `ok: bool`,
   `mensagem: str`, `detalhes: str = ""`. Imutavel de proposito: a mensagem
   atravessa fachada -> main -> tela, e mutavel aqui viraria "quem escreveu
   por ultimo".
3. **Registro/despacho por tabela** - os tres registros da secao 3.5 no lugar
   de `if/elif` encadeados.
4. **Injecao de dependencia sem container** - parametro `realizar=None` em
   toda `tela_*`, com o default resolvido DENTRO da funcao (mantem o import
   tardio). Mesmo mecanismo do `ao_clicar` do cartao: producao passa nada,
   teste passa tudo.
5. **Context manager** - `sessao_pdf` (abrir+decifrar com janela viva),
   `janela_oculta` (raiz escondida sempre destruida, mesmo com excecao),
   `telas.saida_capturada` (devolve o que o console imprimiria).
6. **Observer** - `telas.ao_notar_mudanca(variavel, funcao)` liga previas a
   qualquer mudança do campo, inclusive programatica, via `trace_add`.
7. **Declarativo/Builder** - specs de campo (`{"tipo": ..., "chave": ...}`)
   montadas pelo motor. A tela declara O QUE tem; o motor decide COMO.

### 4.3 Contratos

- **`Resultado` + regra de log**: sucesso poe o veredito em `mensagem` e o
  progresso em `detalhes`; fracasso poe os dois em `mensagem` e `detalhes`
  vazio (evita linha impressa duplicada). Quem consome: `main()` imprime
  `detalhes` antes de `mensagem`; a tela concatena `mensagem + "\n\n" +
  detalhes`.
- **`MENSAGENS`**: toda frase de saida de uma operacao mora no dict do
  script, uma chave por frase. Trocar texto e diff de dado, sem tocar fluxo.
- **Voz unificada**: sucesso comeca com "Pronto. ..." nos DOIS frontends;
  recusa usa a frase concreta do caso (nunca "Erro genérico"). Console
  imprime e tela relata a MESMA frase - mesma informacao, um endereco.
- **Spec de campo + `CHAVES_OBRIGATORIAS`**: spec incompleta levanta
  `ValueError` na montagem com o nome da tela, nao `KeyError` no clique.
- **`chaves` da tela**: `montar_tela(..., chaves=("origem", ...))` confere que
  o contrato da tela bate com os campos montados - renome de chave quebra na
  ABERTURA da tela, nao na hora de executar. `None` desliga a conferencia
  para telas fora das 7.
- **Retorno de `montar_tela`**: `dict` de widgets. Todo campo e
  `tk.StringVar`; excecoes declaradas: `painel` (e `tk.Text`) e `custom`
  (`_ListaDeArquivos`). A variavel e o contrato (o `Entry` e implementacao) -
  por isso toda previa observa `StringVar` e nao o widget.
- **`relatar(texto, erro=False)`**: unico canal de mensagens da interface.

### 4.4 Regras de escrita (como o codigo deve ser reescrito)

1. `main()` estreitado: so delega; `configurar_console()` primeira instrucao;
   `main() -> int` (0 sucesso, 1 qualquer recusa). Return DENTRO do `with`.
2. Imports de scripts dentro da funcao da tela (R2).
3. Nenhuma pecinha com um unico consumidor vira "biblioteca": o que tem um
   so consumidor mora no modulo do consumidor (regra que define a fronteira
   `interface.py` x `telas.py` x script).
4. Docstrings explicam o POR QUE e marcam "medido:" quando a afirmacao veio
   de medicao. A frase de recusa sempre diz o que fazer em seguida.
5. Toda funcao de dominio que avisa, avisa por `print` (console) - e a
   fachada a captura para a tela. Enquanto o modelo for este, a tela NAO
   reimprime nada por conta propria.
6. Encoding de arquivo: `.py` e `.md` em UTF-8 sem BOM, LF, SEM newline
   final, sem FFFD, sem caracteres CJK. Acentuacao e permitida (e usada) em
   codigo e documentos; SUITES de teste sao escritas SEM acento porque o
   console delas e cp850.
7. Escrita de arquivo no projeto: ferramenta `write`/`edit` ou Python com
   bytes. `write_text`/`Set-Content` geram CRLF e sao proibidos.
8. Depois de cada escrita: `pyflakes` + `py_compile`; `__pycache__` removido
   no fim da rodada.

## 5. Requisitos funcionais

### 5.0 Requisitos comuns as operacoes

- **RF-C1 - gramatica de paginas** (`core.interpretar_grupos`/
  `interpretar_paginas`, unica na pasta, usada por PAGES e ROTATE):
  - Itens: `7` (pagina), `1-3` (intervalo fechado), `10-` (ate o fim).
  - Separadores: virgula e ponto-e-virgula. ESPACO NAO separa (e decorativo:
    `1-3` sem espaço regra quebraria). Forma geral conferida ANTES de ler
    numeros: `1,,2` cai na mesma recusa de texto sem numero.
  - Recusas, cada uma com a propria frase: vazio ("Nenhuma pagina foi
    informada."), forma geral ("Nao entendi '...'. Use 7, 1-3 ou 10-,
    separados por virgula."), intervalo invertido, fora do alcance ("Fora do
    alcance: o PDF tem N pagina(s), de 1 a N."). `None` = recusa (que
    imprime o motivo); texto nunca e erro de programacao.
  - Repeticao entre grupos gera AVISO, nao recusa (no dividir e pedido de
    proposito; a colisao de nome resolve no `livre()`).
  - Indices 0-based por dentro, 1-based na fala com o usuario (a conversao
    do nome de arquivo e de `nomes.intervalos`; a do console e de
    `core.resumir`).
  - Duas devolutivas: `interpretar_grupos` mantem um grupo por item digitado
    (o modo dividir precisa); `interpretar_paginas` achata (girar nao
    distingue).
  - `core.resumir` comprime a lista PRESERVANDO a ordem digitada (a previa de
    reordenar mostraria mentira se ordenasse); `nomes.intervalos` ordena e
    deduplica (o nome descreve o conjunto, nao a ordem).
- **RF-C2 - nomenclatura** (`nomes.py`): `{origem}_{funcao}[_{intervalo}].pdf`
  - Uma saida so: sem intervalo (`contrato_extraido.pdf`).
  - Duas ou mais: com intervalo, zero a esquerda pela largura do total de
    paginas do documento (ordem alfabeta do Explorer = ordem do documento:
    `dividido_01-03` antes de `dividido_10`).
  - `intervalos()` converte 0-based -> 1-based, ordena, deduplica, comprime.
  - `nome_parte()` corta o NOME BASE primeiro quando estoura `LIMITE` (60);
    se nem o intervalo cabe, trunca o intervalo e amarra com o indice da
    parte (`_02`).
  - `livre()` nunca sobrescreve: `parte.pdf` ocupado vira `parte (2).pdf`
    (padrao do Windows). So e chamado no dividir, o unico caminho em que
    varios arquivos saem sem dialogo perguntar.
  - `saida(origem, funcao, extensao="pdf")` e o ponto unico de derivacao.
- **RF-C3 - senha**:
  - `core.validar_senhas(senha, confirmar)` devolve a frase do motivo ou "":
    vazia -> "A senha nao pode ficar vazia."; diferente -> "As duas senhas
    nao sao iguais. Tente novamente.". Console imprime e tela relata a mesma
    frase (existe uma vez so).
  - `core.desproteger(leitor, parent=None)`: se nao cifrado, True; tenta
    `decrypt("")`; senao `simpledialog` mascarado; `decrypt` devolve 0 para
    senha errada e 1/2 para certa (truthiness separa). Falha -> imprime
    "O PDF esta protegido por senha." e devolve False.
  - Senha e pedida UMA vez na execucao; a previa de tela NUNCA pede senha
    (ver NFR-P1).
- **RF-C4 - dialogos e cancelamento**:
  - `selecionar_pdf`, `selecionar_destino`, `selecionar_pasta`,
    `desproteger`, `pedir_paginas` aceitam `parent`; a interface passa a
    janela visivel, o console passa `None` (default que o Tk trata como raiz
    padrao).
  - Cancelamento = valor falso (`""` ou `None`) => abortar com "Operacao
    cancelada." (ou equivalente do caso). `selecionar_destino(...,
    contra_origem=origem)` recusa gravar por cima da origem DENTRO do
    dialogo e devolve `""` (mesmo valor falso do cancelamento).
  - `PDF2TXT` nao passa `contra_origem` (um .txt nao destrui o PDF);
    `PDF2LOCK` nao passa nome sugerido (decisao declarada no codigo);
    `PDF2JOIN` confere o destino contra TODAS as origens na fachada.
- **RF-C5 - janela oculta**: scripts que precisam de dialogo usam
  `core.janela_oculta()` (raiz `withdraw()` sempre destruida no `finally`).

### 5.1 RF-TXT - extrair texto (`PDF2TXT.py`)

- Entrada: 1 PDF. Saida: 1 arquivo `.txt` em UTF-8, na pasta escolhida.
- Fluxo console: `sessao_pdf` -> imprime total de paginas -> escolhe destino
  `.txt` (sem `contra_origem`) -> `realizar_texto` -> print do `Resultado`.
- Regras:
  - `extrair_texto` e GERADOR de `(numero, texto)` - memoria constante.
  - Cada pagina entra no arquivo como `\n--- Página {n} ---\n{conteudo}\n`
    (marca com acento, bytes identicos aos do console). Mesmo formato na
    previa da tela.
  - Pagina sem texto recebe o marcador `SEM_TEXTO = "[sem texto extraivel]"`.
  - Falha numa pagina (`ErroDePagina`, com numero da pagina embutido):
    interrompe, o arquivo PARCIAL permanece no disco e a mensagem diz em
    qual pagina parou (descartar o trabalho seria pior, desde que o usuario
    saiba que e parcial).
  - ZERO paginas com texto => apaga o `.txt` e recusa com a frase de
    documento escaneado/OCR (gravar so marcadores nao serve para nada).
  - Progresso pagina a pagina impresso no console; a fachada captura e
    transforma em mensagem de falha quando interrompe.
- Tela: previa no painel a cada mudanca de origem: ate 3 paginas e 6000
  caracteres, com os mesmos marcadores; se tudo mostrado era sem texto,
  avisa; se cortou, avisa que a execucao grava completo. Sem senha na
  previa (cache `abrir_para_previa`).
- `MENSAGENS`: `pronto` = "Pronto. Pagina(s) com texto gravada(s) em:\n
  {destino}"; `sem_texto` = frase longa de OCR; `falha` = "A extracao foi
  interrompida."

### 5.2 RF-IMG - extrair imagens (`PDF2IMG.py`)

- Entrada: 1 PDF. Saida: imagens em uma PASTA (criada se nao existir,
  `core.garantir_pasta`).
- Fluxo console: `janela_oculta` -> `selecionar_pdf` -> `core.abrir_documento`
  (pypdfium2, `formtype == 3` = cifrado => recusa com frase, com `close`)
  -> total de paginas -> `selecionar_pasta` -> `realizar_imagens`.
- PNG escrito a mao, sem Pillow:
  - Filtro 0 por linha; IHDR (8 bits, cor 0 = cinza / 2 = RGB); IDAT com
    `zlib.compress(..., 9)`; IEND; CRC32 por bloco.
  - `bitmap.n_channels` so aceita 1 ou 3 (senao `ValueError`); PDFium
    entrega BGR => inverter por PIXEL (`_bgr_para_rgb`), nao por linha;
    `stride` lido linha a linha (pode ser maior que `largura * canais`).
  - JPEG (`DCTDecode`) e JPEG 2000 (`JPXDecode`) saem COMO ESTAO, sem
    recompressao, com extensao `.jpg`/`.jp2`; os demais viram `.png`.
- Nome: `pagina_{i:03d}_img_{j:02d}{ext}` (i=1-based, j=1-based).
- Uma imagem corrompida nao derruba as outras da pagina (log e segue).
- Pagina sem imagens: linha `[sem imagens extraiveis]` e segue.
- `realizar_imagens` FECHA o documento em `finally` (quem abre nao fecha;
  a fachada fecha em qualquer caso). ZERO imagens => fracasso com a frase
  longa de desenhos vetoriais (log + frase juntos em `mensagem`).
- Tela: sem previa; valida origem e pasta antes de abrir.
- `MENSAGENS`: `pronto` = "Pronto. {total} imagem(ns) salva(s) em:\n{pasta}";

  `sem_imagens` = frase longa; `falha` = "A extracao foi interrompida."

### 5.3 RF-PAGES - recortar paginas (`PDF2PAGES.py`)

- Entrada: 1 PDF + modo + texto de paginas. Saida: 1 PDF ou varios.
- `MODOS` (chave -> (palavra do nome, rotulo, dica)):
  | chave | palavra | rotulo | dica |
  |---|---|---|---|
  | `extrair` | `extraido` | Extrair - so as paginas escolhidas... | paginas saem na ordem digitada |
  | `apagar` | `sem` | Apagar - todas menos as escolhidas | o que sobra mantem a ordem original |
  | `reordenar` | `reordenado` | Reordenar - todas, na ordem digitada | todas precisam aparecer |
  | `dividir` | `dividido` | Dividir - um PDF por trecho digitado | cada trecho vira um arquivo |
- `planejar(modo, digitadas, total)` devolve grupos ou `None` ja com o motivo
  impresso:
  - extrair: `[selecao]`;
  - reordenar: recusa se FALTAR pagina, listando-as (`Faltaram: ...`) e
    mandando para a opcao 1 - "reordenar" que perde pagina e engano;
  - apagar: recusa se sobraria ZERO paginas (o pypdf gravaria um PDF vazio
    com cara de sucesso); `complemento` e por CONJUNTO (repetir 3 nao apaga
    duas vezes) e na ordem do documento;
  - dividir: um grupo por item digitado.
- `mostrar_plano` usa DOIS renderizadores, de proposito: multiplas saidas =>
  `intervalos` (conteudo de cada arquivo); saida unica => `resumir` (a ORDEM,
  que `intervalos` mentiria). Se for o documento inteiro na mesma ordem,
  diz.
- Console: plano ANTES do dialogo de destino. Tela: painel continuo,
  recalculado a cada tecla (previa), com `estado={"total","digitadas"}`
  guardado para o nome sugerido e para o Executar nao recalcular.
- `nome_de_saida`: apagar leva intervalo no nome (`contrato_sem_1-5.pdf` -
  excecao propria e justificada); os outros usam `saida(origem, palavra)`.
- Gravacao: arquivo unico => dialogo com `contra_origem` + `realizar_recorte
  (destino=...)`; multiplas => `selecionar_pasta` + `realizar_recorte
  (pasta=...)`, que cria a pasta (`garantir_pasta`) e grava com `livre()`.
  Um grupo que falha NAO interrompe os outros.
- Montagem: `append(leitor, pages=(i, i+1))` UMA pagina por chamada (nunca
  intervalo em um `append`, nunca `add_page` - medido, ver secao 7).
- `MENSAGENS`: `sem_pasta`, `sem_destino` = "Escolha onde gravar.",
  `e_origem`, `pronto` = "Pronto. PDF gravado em:\n{destino}",
  `pronto_grupos` = "Pronto. {total} arquivo(s), {paginas} pagina(s) no
  total, em:\n{pasta}", `falha_gravar`, `falha_grupos` = "Nenhum arquivo foi
  gravado."
- Saida unica no sucesso: a tela acrescenta o plano a mensagem quando nao ha
  `detalhes` (mesmo conteudo do console, ordem adaptada ao frontend).

### 5.4 RF-ROTATE - girar (`PDF2ROTATE.py`)

- Angulo ABSOLUTO (orientacao final), nunca relativo: atribuicao em
  `.rotation` + `% 360`, nao `rotate()` (medido: a soma vira 450).
- `ANGLOS = (0, 90, 180, 270)`; 360 fica de fora (o pypdf normaliza para 0).
- `descrever_angulo` traduz para palavras (publica: a tela usa nos rotulos e
  na frase de sucesso): "normal, como estava", "deitada para a direita",
  "invertida (de cabeca para baixo)", "deitada para a esquerda".
- Console: `mostrar_rotacao` imprime a orientacao ATUAL agrupando paginas
  (e o que permite escolher o angulo absoluto sem fazer conta) -> pergunta o
  angulo (aceita digita digitos, normaliza `% 360`, recusa com o menu de
  novo) -> paginas (BRANCO = todas, resolvido ANTES do parser porque
  `interpretar_paginas` devolve `None` para vazio e esse `None` teria dois
  significados) -> resumo do que sera feito -> destino com `contra_origem`
  -> `realizar_giro` -> aviso de que nao limpa metadados (pos-sucesso).
- Tela: painel = orientacao atual + quantas paginas o pedido gira + descricao
  do angulo; previa recalculada nas mudancas de origem, paginas e angulo.
  Radio de 4 opcoes montado a partir de `ANGLOS` + `descrever_angulo`.
- `MENSAGENS`: `pronto` = "Pronto. {total} pagina(s) gravada(s) em {angulo}
  ({descricao}) em:\n{destino}"; `falha_gravar`.

### 5.5 RF-JOIN - juntar (`PDF2JOIN.py`)

- Entrada: 2+ PDFs. Saida: 1 PDF.
- Ordem: ALFABETICA pelo NOME do arquivo (`casefold`), nunca pelo caminho
  inteiro (subpastas dariam cap1, cap10, cap2). A ordem e IMPRESSA antes de
  gravar ("um PDF final cuja ordem de paginas e imprevisivel e impossivel de
  explicar depois").
- Duplicatas removidas por caminho normalizado (`casefold`), com aviso
  `(repetido, entra uma vez so: ...)`.
- Console: `janela_oculta` -> `selecionar_pdfs` (multipla) -> `ordenar`
  (imprime) -> destino com nome sugerido = `saida(PRIMEIRO ordenado,
  "combinado")` -> `realizar_juncao` -> pos-sucesso: aviso de que o
  combinado nasce sem titulo/autor.
- `combinar` tolera falha individual: por arquivo - nao abre / senha errada /
  sem paginas / erro no append, cada um com sua linha (`X nome - motivo`) e
  entrada na lista de falhas; nao ENTERRA os outros. Total de paginas zero =>
  nada gravado.
- `realizar_juncao` valida antes de gravar: vazio ("Adicione pelo menos dois
  PDFs."), um arquivo (frase que indica o PDF2PAGES), destino vazio, destino
  igual a QUALQUER origem (mostra qual).
- Console imprime log -> Pronto -> ATENCAO; a TELA mostra Pronto -> ATENCAO
  -> log (a linha de estado se le de cima). Mesmo conteudo, ordem adaptada.
- Tela: tipo `custom` - `_ListaDeArquivos` (Listbox + Acima/Abaixo/Remover/
  Limpar + Adicionar PDFs... + Ordenar pelo nome); painel numerado da ordem
  (e a mesma informacao que o script imprime); ordenar e BOTAO, nao passo
  obrigatorio (na tela a lista ja e a ordem visivel e mexivel). `selecionar_
  PDFs` na tela nao tem `parent` (unica pergunta sem janela dona - ver 10).
- `MENSAGENS`: `sem_origens`, `so_um` (indica PDF2PAGES), `sem_destino`,
  `e_entrada`, `juntando`, `nada` = "Nada foi gravado.", `pronto` = "Pronto.
  {partes} arquivo(s) juntados em:\n{destino}", `atencao` = "ATENCAO: {total}
  arquivo(s) NAO entraram:\n{faltando}O resultado esta sem essas partes."

### 5.6 RF-META - anonimizar (`PDF2META.py`)

- O que APAGA: dicionario de informacoes inteiro (`/Author`, `/Creator`,
  `/Producer`, `/Title`, `/Subject`, `/Keywords`, `/CreationDate`,
  `/ModDate` - na ordem do dict `CAMPOS`), pacote XMP, e anotacoes dos
  subtipos `COMENTARIOS` = `/Text`, `/Popup`, `/FreeText`, `/Highlight`,
  `/Underline`, `/Squiggly`, `/StrikeOut`, `/Caret`, mais o `/T` (nome do
  autor) de toda anotacao que NAO for `/Widget`.
- O que NAO apaga (e avisa): `/Link`, `/Widget`, `/Square`,
  `/FileAttachment` (conteudo), valores digitados em campos (`/V`) e nomes
  de campos (`/T` de `/Widget`), texto das paginas, anexos.
- Console: `sessao_pdf` -> `mostrar_metadados` (imprime o que vai embora:
  campos na ordem do `CAMPOS`, contagem de comentarios, contagem de
  assinaturas que serao removidas, presenca de XMP, ou "(nenhuma)") ->
  destino `saida(origem, "anonimo")` com `contra_origem` ->
  `realizar_anonimizacao`.
- Gravacao: `PdfWriter.append(leitor)` (NUNCA `clone_from` - medido:
  preservava Author) -> `remove_annotations(COMENTARIOS)` (NUNCA `None` -
  medido: levava Link/Popup/Square/FileAttachment junto) -> `limpar_titulos`
  (tira `/T` de nao-Widgets; em `/Widget` o `/T` e o NOME DO CAMPO - medido:
  apagar esvaziava `get_fields()`) -> `add_metadata({"/Producer": ""})`
  (sem isso o pypdf grava `pypdf` e denuncia a ferramenta).
- Tela: painel = o que `mostrar_metadados` imprime, capturado (e a razao do
  painel existir: sem ele o usuario so descobre depois que ja apagou);
  previa abre o arquivo a cada mudanca de origem (sem cache - diferencial
  em relacao as outras telas).
- `MENSAGENS`: `pronto` = "Pronto. Arquivo sem autoria gravado em:\n
  {destino}"; `falha_gravar`.

### 5.7 RF-LOCK - proteger (`PDF2LOCK.py`)

- Algoritmo `ALGORITMO = "RC4-128"`: o mais forte que o pypdf faz SEM o
  pacote `cryptography`. AES-256 = trocar a constante (com a dep nova).
- Console: `sessao_pdf` (se ja cifrado, a senha ANTIGA e conferida primeiro,
  pelo `desproteger`) -> total de paginas -> `pedir_senha` (LAÇO: digita,
  confirma, `validar_senhas`; motivo impresso e volta a perguntar; branco
  em qualquer caixa = cancela) -> destino SEM nome sugerido, com
  `contra_origem` -> `realizar_protecao(leitor, destino, senha, senha)`
  (a confirmacao ja aconteceu no laco) -> 0/1.
- Gravacao: `PdfWriter(clone_from=leitor)` + `encrypt(senha,
  algorithm=ALGORITMO)` - o leitor precisa estar DECIFRADO (recebe o leitor,
  nao o caminho, porque `decrypt` age sobre o leitor).
- Tela: DOIS campos de senha (`senha`, `confirmar`), validados na fachada
  com as MESMAS frases; sem `sugere` no destino (repete o comportamento do
  script em vez de melhorar por conta propria).
- `MENSAGENS`: `pronto` = "Pronto. PDF protegido gravado em:\n{destino}";

  `falha_gravar` = "Nao foi possivel proteger o PDF."

### 5.8 RF-LCH - launcher (`INICIO.py`)

- `CATALOGO` tem as 7 entradas (chave, familia, letra, nome, descricao,
  script) nas familias `ORDEM_FAMILIAS = ("Extrair", "Editar",
  "Privacidade")`. Mostra SO as que tem tela (`item[0] in operacoes.TELAS`);
  rodape diz "N de 7 operacoes" e que os sete scripts continuam por duplo
  clique. Cartao que nao abre nada seria pior que cartao inexistente.
- Letra em quadrado 34px (`ACENTO_FRAC`) substitui icone; o cartao INTEIRO
  e clicavel (bind em cada filho e no neto da marca, porque alvo de clique
  em Tkinter e por widget e sem Canvas nao ha retangulo-do-cartao).
- Geometria: `min(1020, largura_tela) x min(780, altura_tela - 40)`;
  `minsize(880, 660)`; 40px = `MARGEM_SISTEMA` (barra de titulo + tarefas).
- Dois layouts via `LAYOUTS`:
  - `escolher_layout(altura_tela)`: `>= 1197 + 40` => "linhas" (desenho
    aprovado: 3 fileiras); senao "colunas" (3 colunas, altura = familia mais
    cheia = 685px). O numero decide, nao preferencia.
  - "colunas" e o modo APERTADO: `PRIMEIRA_LINHA[chave]` no lugar da
    descricao inteira, sem nome de script no cartao, sem subtitulo do
    cabecalho, respiro da marca (14,8) em vez de (28,18), padding do corpo
    reduzido. Nenhuma das tres pecas remove informacao que nao esteja em
    outro lugar.
  - Colunas com `grid` + `uniform="coluna"` (pack com expand dava larguras
    diferentes - medido) e `padx=18` identico nas tres (padx sai da celula).
- Layout de tela: 700x660 (janelas de operacao); alturas 820 Girar, 860
  Juntar, 880 Paginas; `minsize(700, min(560, altura))`.
- Sem display: `TclError` vira duas linhas dizendo que os 7 scripts
  continuam funcionando, e `main()` devolve 1 - sem traceback.

## 6. Requisitos nao funcionais

- **NFR-DEP** - runtime: `pypdf`, `pypdfium2`, `tkinter` (stdlib). Nada mais.
  `pypdfium2` e importado tarde em dois pontos (topo do PDF2IMG e dentro de
  `core.abrir_documento`) para o launcher nao pagar o custo. Sem Pillow,
  reportlab, cryptography, tqdm, plugins.
- **NFR-ENC** - `.py`/`.md` do projeto: UTF-8 sem BOM, LF, SEM newline final,
  sem FFFD, sem CJK (auditavel por script). `.txt` de saida do PDF2TXT: UTF-8
  com BOM nao (encoding="utf-8" puro). Console: `reconfigure(encoding="utf-8",
  errors="replace")` tolerante a IDLE/PyInstaller.
- **NFR-P1 - desempenho de previa**: cache de UMA entrada
  (`telas._ULTIMA_ABERTURA`, chave = caminho) - digitar "1-3, 7, 10-" nao
  reabre o PDF por tecla; PDF cifrado NAO e aberto na previa (medido:
  `len(leitor.pages)` levanta `FileNotDecryptedError` e `desproteger`
  abriria um modal POR TECLA) - o painel explica e a senha e pedida uma vez,
  na execucao. Extracao de texto e gerador; previa de texto limitada a 3
  paginas/6000 chars.
- **NFR-R1 - robustez**: tela nunca morre (`try/except` em `ao_executar`);
  raiz oculta sempre destruida (`finally` do context manager); documento
  pypdfium2 sempre fechado (`finally` da fachada); falha de um arquivo no
  join/dividir nao derruba os demais; sobrescrita da origem bloqueada em
  tres lugares (filtro do dialogo, `mesmo_arquivo` no console, conferencia
  na tela/fachada); recusas de entrada viram frase, nunca traceback.
- **NFR-T1 - testabilidade**: nucleo testavel sem janela (funcoes nao
  perguntam); `realizar=` injetavel; contratos (`chaves`, `CHAVES_
  OBRIGATORIAS`) verificados na ABERTURA da tela; import de topo de script
  sem efeito colateral (testado por `testes_import_telas.py`).
- **NFR-U1 - usabilidade medida**: paleta e tipografia fixas (secao 7.1);
  recusas dizem o proximo passo; previa antes de gravar em 5 das 7 telas;
  aviso pos-sucesso onde o resultado e contraintuitivo (JOIN/PAGES/ROTATE);
  alvo de clique no cartao inteiro com cursor `hand2`.
- **NFR-PORT** - Windows com duplo clique e console cp850; a interface nao
  depende de SO alem do Tk; sem rede, sem permissoes especiais; arquivos de
  entrada podem ter espaco e acento no caminho.

## 7. Decisoes medidas (nao refazer as medicoes, nao contrariar)

### 7.1 Interface / Tkinter

1. Nenhum widget aceita raio (5 tipos medidos, 9 a 35 opcoes) => cartao com
   borda plana 1px: `bd=0` + `highlightthickness=1` + `highlightbackground`.
2. `Font.actual()` devolve 6 opcoes, nenhuma de espacamento entre letras =>
   rotulo de secao = caixa alta, corpo menor, cor fraca (`CAIXA_ALTA`).
3. `ttk.Entry` SEM `-textvariable`: `trace_add("write")` NAO dispara em
   `insert()` programatico; `<<Modified>>` nao dispara nada (sem
   `edit_modified()`), nem digitando. => todo campo e `StringVar`, e a
   variavel e o contrato.
4. `event_generate` nao chega com raiz em `withdraw()`.
5. `pack(side="left", expand=True)` nas 3 colunas => 289/285/264 px (o pack
   divide a SOBRA, e os minimos diferem). Solucao: `grid` com
   `uniform="coluna"`. `grid_columnconfigure` aceita UM indice por chamada
   (TypeError com varios de uma vez); `padx` sai DA CELULA (por isso padx
   identico nas 3 colunas).
6. Layout "linhas" pede 1197px e a tela dava 749px de area util: os 2 ultimos
   cartoes ficavam com `winfo_ismapped()==0` e altura 1 - duas das sete
   operacoes INALCANCAVEIS, sem rolagem (sem Canvas nao ha rolagem). Layout
   "colunas" pede 685px (folga de 64px, que e a que aguenta barra de
   tarefas/escala 125%/touch).
7. 768 de tela = 749 de area util (titulo + tarefas fora); 40px de margem.
8. Wraplength 232px do cartao: descricao > 32 caracteres quebra e custa
   +17px por cartao => `PRIMEIRA_LINHA` (primeira frase) no modo apertado.
9. So o tema `clam` aceita cor; `alt, classic, default, vista, winnative,
   xpnative` devolvem cinza nativo.
10. ttk nao tem heranca de estilo => dois conjuntos (`Cartao.*`).
11. Circulo sem Canvas = gerar imagem => marca quadrada de 34px.
12. `Listbox.selection_set` NAO substitui (duas marcacoes; `curselection()[0]`
    da o mais antigo); sem selecao `index("active")` devolve 0 => mover
    sem clicar moveria o PRIMEIRO arquivo. Solucao: exigir `curselection()`
    e usar `activate`.
13. Janela visivel sem `mainloop()` sai com exit 0 (testes podem criar e
    destruir sem loop).

### 7.2 pypdf / pypdfium2

14. `len(paginas)` de PDF cifrado levanta `FileNotDecryptedError`; o
    `decrypt` devolve 0 (errada) ou 1/2 (certa).
15. `PdfWriter(clone_from=...)` PRESERVA metadados (Author voltava inteiro)
    => META usa `append`.
16. `remove_annotations(None)` apaga TUDO (medido: `/FileAttachment`,
    `/Link`, `/Popup`, `/Square` perdidos junto com comentarios) => lista
    `COMENTARIOS` explicita.
17. `/Popup` e anotacao separada ligada por `/Parent`: apagar so `/Text`
    deixava o balao orfao COM o nome do autor.
18. Apagar `/T` de `/Widget` esvazia `get_fields()` (medido: `{}` depois de
    `{'NomeCompleto': ...}`) => `/Widget` fica de fora de `limpar_titulos`.
19. O pypdf escreve `'/Producer': 'pypdf'` em arquivo novo =>
    `add_metadata({"/Producer": ""})`.
20. `append` nao importa o `/Info` da origem => arquivos combinados/recortados/
    girados nascem sem titulo e sem autor (aviso em 3 scripts).
21. `append(leitor, pages=(a, b))`: fim EXCLUSIVO; `(3,3)` e `(4,2)` trazem
    zero paginas sem erro; `(0,99)` levanta `IndexError` => uma chamada por
    pagina.
22. `add_page` perde outlines (medido: 0 marcadores vs 6 do original) =>
    sempre `append`.
23. `page.rotate()` SOMA sem reduzir modulo 360 (medido: pagina 90 com
    `rotate(180)` duas vezes = 450) => atribuicao `.rotation = alvo % 360`.
24. `pypdf` normaliza 360 -> 0 => `ANGLOS` sem 360; `%360` antes tambem
    devolve 450 como 90 na fala.
25. `append` exige leitor JA decifrado e `PdfWriter` nao tem `decrypt` =>
    ordem `desproteger` -> `append` no JOIN.
26. pypdfium2: `get_formtype() == 3` e cifrado (fecha e recusa); entrega
    BGR e `stride`; JPEG/JPX vem codificado (repasse sem recompressao);
    canais so 1 ou 3 (CMYK volta como RGB); a alternativa Pillow custaria
    ~7 MB e uma dependencia.
27. `askopenfilename`/`asksaveasfilename` devolvem `""` no cancelamento;
    sem `parent` o dialogo abre solto no desktop.

### 7.3 Gramatica e nomes

28. No regex, `10-` precisa do grupo opcional "hifen sem digitos": sem ele
    "10-" e lido como a pagina 10.
29. Espaco NAO pode separar itens: "1 - 3" viraria tres itens e o intervalo
    mais comum quebraria.
30. Ordem: `nomes.intervalos` ordena/deduplica (nome = conjunto);
    `core.resumir` preserva a ordem digitada (previa de reordenar).

## 8. Estrategia de testes

- Localizacao atual: `%TEMP%\testes_*.py` (mover para a pasta do projeto -
  ver secao 10). Rodada completa = 13 suites + auditoria de encoding.
- Convencoes das suites: escritas SEM acento (console cp850); nao levantam
  `SystemExit` (devolvem 0/1); usam fixtures PDF geradas
  (`%TEMP%\pdf_fixture.py`, `gerar_fixtures.py`); rodar com `python -u` e
  `PYTHONIOENCODING=utf-8`.
- Regra: quando o contrato muda, a suite e ATUALIZADA mantendo a intencao,
  nunca enfraquecida (precedente: os 3 checks de "Sucesso!" viraram
  "Pronto." com a mesma intencao).

| suite | cobre | checks |
|---|---|---:|
| `testes_core_salvo.py` | `core.py` (dialogos, senha, gramatica, Resultado) | 109 |
| `testes_nomes.py` | `nomes.py` (intervalos, nome_parte, livre) | 212 |
| `testes_meta.py` | `PDF2META` (COMENTARIOS, limpar_titulos, fachada) | 66 |
| `testes_rotate.py` | `PDF2ROTATE` (angulo absoluto, escolhas) | 53 |
| `testes_pages.py` | `PDF2PAGES` (modos, planejar, gravacoes) | 107 |
| `testes_join.py` | `PDF2JOIN` (ordem, dedup, falhas parciais) | 49 |
| `testes_img_txt.py` | `PDF2IMG` (PNG mao, repasse JPEG) + `PDF2TXT` | 111 |
| `testes_paridade.py` | console x tela: MESMO arquivo, MESMA frase (rede de seguranca da refatoracao) | 115 |
| `testes_telas.py` | motor: abrir, preencher, EXECUTAR com fixture real | 57 |
| `testes_recortes.py` | fim a fim das 3 telas de recorte (radio, painel, custom) | 104 |
| `testes_interface.py` | `interface.py` monta janela de verdade (smoke + `.invoke()`) | 47 |
| `testes_import_telas.py` | importar scripts nao tem efeito colateral (7 janelas) | 36 |
| `testes_launcher.py` | catalogo x telas nas DUAS direcoes, clique por cartao | 85 |
| **total** | | **1151** |

- Auditorias: `%TEMP%\auditar_round.py` (encoding dos 13 arquivos: BOM, CRLF,
  FFFD, newline final, CJK - 36 checagens) e `pyflakes` limpo nos 13.
- Comando da rodada:

```
$env:PYTHONIOENCODING="utf-8"
python -u $env:TEMP\testes_core_salvo.py
python -u $env:TEMP\testes_nomes.py
python -u $env:TEMP\testes_meta.py
python -u $env:TEMP\testes_rotate.py
python -u $env:TEMP\testes_pages.py
python -u $env:TEMP\testes_join.py
python -u $env:TEMP\testes_img_txt.py
python -u $env:TEMP\testes_paridade.py
python -u $env:TEMP\testes_telas.py
python -u $env:TEMP\testes_recortes.py
python -u $env:TEMP\testes_interface.py
python -u $env:TEMP\testes_import_telas.py
python -u $env:TEMP\testes_launcher.py
python -u $env:TEMP\auditar_round.py
pyflakes core.py nomes.py interface.py telas.py operacoes.py INICIO.py PDF2*.py
```

Estado registrado: 1151 checks, 0 falhas; pyflakes limpo; auditoria 36/0.

## 9. Checklist de aceite para a recriacao

1. Estrutura: os 13 `.py` na raiz, contagens de linha proximas da secao 3.2;
   nenhum outro arquivo de codigo na raiz.
2. Encoding: auditoria 36/0 (sem BOM, sem CRLF, sem FFFD, sem newline final,
   sem CJK); `pyflakes` limpo nos 13.
3. Duplo clique nos 7 scripts abre o console com o banner e pede o arquivo;
   cancelar em qualquer dialogo saide com 1 e "Operacao cancelada.".
4. Duplo clique em `INICIO.py` abre a janela com 7 cartaos (3 familias); o
   layout escolhido pela altura da tela; clicar em cada cartao abre a tela
   certa.
5. Bateria: 13 suites com 0 falhas, inclusive `testes_paridade.py`
   (console e tela produzem o mesmo arquivo e a mesma frase).
6. Grep de invariantes:
   - `print(` = 0 em `operacoes.py`, `telas.py`, `interface.py`;
   - nenhum `import interface|telas|operacoes|INICIO` dentro de `PDF2*.py`;
   - nenhum `import PDF2` no TOPO de `operacoes.py` (so indentados).
7. Comportamento pontual por operacao (as secoes 5.1 a 5.8): gravar um PDF
   de teste com cada uma e conferir nome do arquivo, frase de sucesso e
   arquivo novo ao lado do original.
8. Sem rede, sem dependencia nova: `pip install pypdf pypdfium2` e o unico
   passo extra alem do Python 3.10+ com Tk.

## 10. Pendencias conhecidas (nao fazem parte do retrato, mas existem)

1. As 13 suites moram em `%TEMP%` e deviam ficar na pasta do projeto.
2. Acoplamento interface x aplicacao ainda nao reduzido: `operacoes.py`
   referencia ~20 simbolos `PDF2*` e usa 11 capturas de stdout
   (`telas.capturar`/`telas.saida_capturada`) como contrato. A meta planejada
   era no maximo 4 simbolos por tela e ZERO capturas (funcoes de dominio
   devolvendo `str` em vez de imprimir); nada disso foi executado.
3. Refatoracao residual: fatiar `operacoes.py` (875 linhas) e `core.py`
   (509); design tokens de espaco/tipografia/estados na interface.
4. Estrategia de nome de saida: o nome deduzido so alimenta o `initialfile`
   do dialogo; a decisao de preencher o campo visivel ao vivo segue aberta.
5. `PDF2JOIN.selecionar_pdfs` e a unica pergunta da pasta sem `parent`
   (dialogo solto no desktop) - corrigir exige mexer no script.
6. `PDF2PAGES.py` (422 linhas) e o maior arquivo, candidato a divisao.
7. Fronteira de `tkinter` em `PDF2LOCK`/`PDF2JOIN` (eles importam dialogo
   direto) difere dos demais, que so passam pelo `core`.