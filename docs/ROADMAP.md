# Roadmap — EditePDF

Isto é um **retrato do que existe e do que vem depois**, não uma promessa de
prazo. O que está marcado como feito está no programa hoje e coberto pela suíte
de testes; o que está planejado ainda **não** existe no código.

Legenda: ✅ feito · 🟡 planejado · ⬜ ideia / backlog

---

## ✅ Feito

### Leitura e navegação
- ✅ Rolagem contínua, com todas as páginas emendadas
- ✅ Página anterior / próxima, primeira / última, ir para a página, rolar uma tela
- ✅ Abre PDFs protegidos por senha
- ✅ Retoma a leitura de onde parou e lista de arquivos recentes
- ✅ Barra de status com página atual e progresso de carregamento
- ✅ Tela inicial (estado vazio) quando nenhum documento está aberto

### Zoom
- ✅ Aumentar / reduzir, ajustar à largura, à página inteira, mostrar todas
- ✅ `Ctrl` + roda do mouse, mantendo o ponto sob o cursor parado
- ✅ Popover de zoom no indicador da barra de ferramentas

### Texto
- ✅ Busca em todas as páginas, com realce amarelo e ocorrência atual em laranja
- ✅ `F3` / `Shift+F3` entre ocorrências, ignorar maiúsculas, palavra inteira
- ✅ Seleção por arraste, duplo clique e `Ctrl+A`; cópia automática
- ✅ Busca, realce e seleção alinhados em páginas giradas

### Rotação
- ✅ Girar a página atual (relativo), como em qualquer leitor
- ✅ Girar um intervalo de páginas para um ângulo absoluto, com confirmação
- ✅ *Salvar como…* grava os giros em uma cópia (avisa sobre assinatura digital)

### Aparência e janela
- ✅ Tema claro e escuro, preferência lembrada entre sessões
- ✅ Tela cheia, lista de atalhos (`F1`) e "Sobre o EditePDF"

### Base do projeto
- ✅ Empacotamento em `.exe` único (`EditePDF.spec`, ~21 MB)
- ✅ Regras de arquitetura verificadas por AST e suíte de testes automatizados
- ✅ Sem dependência de motor AGPL (só pypdfium2/PDFium + Pillow)

---

## 🟡 Planejado

Estas três funcionalidades foram pedidas e estão na fila. A ordem abaixo é a
sugerida (da menor para a maior intervenção).

### 1. Exibição de página única — modo única / dupla

**Objetivo.** Separar **layout** (como as páginas se dispõem na tela) de
**zoom** (quanto estão ampliadas). Hoje só existe o layout contínuo, em que
todas as páginas ficam emendadas verticalmente.

**Método com única / dupla.** Um eixo próprio do visualizador, ortogonal ao
zoom, com três valores:

- `contínuo` — comportamento atual (padrão)
- `única` — uma página por vez, centralizada, sem emenda
- `dupla` — duas páginas lado a lado (frente a frente), pares à esquerda e
  ímpares à direita, com a opção de **capa sozinha** (página 1 isolada,
  para documentos com capa)

**Layout de página.** O layout decide a posição de cada página; o zoom decide a
escala. Os dois se multiplicam sem interferência. `Ctrl+0/1/2` continuam sendo
zoom, nunca layout.

**Abordagem.** O visualizador já monta cada página sob demanda e já sabe
remedir a geometria (`remedir_geometria`). A mudança é concentrada em
`pdf/visualizador.py`: trocar o cálculo de posição das páginas de "empilha
vertical" para "grade conforme o layout", e reciclar a medição já existente
para reposicionar. Não requer dependência nova nem toca a camada de PDF.

**Tarefas**
- [ ] Representar o layout como valor de estado do visualizador (sem Tk global)
- [ ] `contínuo` como caso particular da nova grade (regressão zero)
- [ ] `única`: centralizar a página atual e trocar de página ao rolar/navegar
- [ ] `dupla`: pares lado a lado, com deslocamento de paridade
- [ ] Opção "capa sozinha" (página 1 isolada) — lembrada na config
- [ ] Ações no menu *Exibir* + atalhos, com marca de opção ativa
- [ ] Realce, seleção, giro e retomada de leitura coerentes em cada layout

**Critérios de aceite**
- Trocar de layout preserva a página atual e o ponto de leitura
- Busca, realce e seleção caem no lugar certo nos três layouts
- Nenhuma regressão no layout contínuo (suíte de interface verde)
- Documento de 5.000 páginas continua abrindo na hora (montagem sob demanda)

**Riscos.** A navegação por setas e o `Page Down` mudam de granularidade
(página a página no `única`/`dupla`). É mudança de comportamento esperada, mas
precisa de teste explícito.

---

### 2. Leitura em Voz Alta

**Objetivo.** Ler o documento em voz alta, destacando na tela o trecho que
está sendo falado e acompanhando a rolagem.

**Abordagem.** O texto e as posições já são extraídos por página (o mesmo
índice que alimenta a busca). A fala usa a voz do próprio Windows (SAPI 5),
sem enviar nada para a internet. A decisão em aberto é **como** chamar o
SAPI, já que hoje o projeto não tem dependência além de pypdfium2 + Pillow:

- `pyttsx3` — biblioteca pequena, backend SAPI 5 no Windows (nova dependência)
- `System.Speech.Synthesis` via um processo PowerShell — **zero** dependência
  nova, mas exige ir e voltar pelo subprocesso
- `pywin32` (`win32com`) — acesso direto ao `SAPI.SPVoice` (dependência maior)

Recomendação: avaliar `pyttsx3` primeiro (menor atrito); manter a fala isolada
atrás de uma interface fina, para poder trocar o backend sem mexer na interface.

**Tarefas**
- [ ] Escolher e isolar o backend de fala (uma função: falar / parar)
- [ ] Falar da página atual, avançando página a página
- [ ] Destacar a frase/fragmento em execução (reusar os realces da busca)
- [ ] Controles: iniciar / pausar / parar, seleção de voz e velocidade
- [ ] Acompanhar a rolagem até o trecho falado
- [ ] Não roubar o foco dos atalhos existentes (Esc, F3, navegação)

**Critérios de aceite**
- Falar, pausar e parar respondem sem travar a janela (fala fora da thread do Tk)
- O destaque acompanha a fala e a tela rola até ele
- Fechar o documento ou o programa encerra a fala em curso

**Riscos.** Não há uma voz pt-BR instalada em todo Windows; a lista de vozes
precisa ser lida do sistema e a ausência tratada com aviso, não com erro.

---

### 3. Impressão

**Objetivo.** Imprimir o documento (ou um intervalo de páginas) sem sair do
EditePDF, respeitando os giros que estão na tela.

**Abordagem.** O Tkinter não desenha em impressora. A rota de **mínima
intervenção** reaproveita o que já existe:

1. O documento é gravado num PDF temporário por `Documento.salvar` — que já
   preserva texto, imagens e senha, e já aplica os giros do visualizador.
2. Esse arquivo é entregue ao Windows pelo verbo de impressão (`os.startfile`
   com `"print"`, ou `ShellExecute`), deixando a escolha de impressora,
   intervalo e cópias para o diálogo do próprio sistema.

O "método de impressão" (janela de opções dentro do EditePDF) fica para uma
fase seguinte; a primeira entrega é imprimir o que está na tela, com aviso de
que o diálogo é o do sistema.

**Tarefas**
- [ ] *Arquivo → Imprimir…* + atalho (`Ctrl+P`)
- [ ] Selecionar intervalo de páginas (reusar `interpretar_intervalo`)
- [ ] Gerar o PDF temporário via `salvar`, com os giros atuais
- [ ] Entregar ao Windows (verbo de impressão) e limpar o temporário
- [ ] Avisar sobre assinatura digital e sobre PDF digitalizado (sem texto)
- [ ] Tratar ausência de impressora / cancelamento sem estourar

**Critérios de aceite**
- Imprime o documento inteiro e um intervalo escolhido
- Os giros feitos na tela aparecem no papel
- Nenhum arquivo temporário sobra depois de imprimir
- Falha de impressão vira aviso, nunca exceção não tratada

**Riscos.** A impressão depende do aplicativo padrão do Windows para PDF;
onde ele não existir, cai para um aviso claro.

---

## ⬜ Backlog

Ideias reconhecidas, sem compromisso de ordem:

- Anotações e marca-texto gravados no PDF
- Favoritos / marcadores de página
- Painel de miniaturas e índice (sumário do PDF)
- Exportar o texto selecionado ou a página como imagem
- Histórico de leitura (voltar à posição anterior, como "voltar" do navegador)
- Impressão com opções dentro do EditePDF (intervalo, escala, frente e verso)
- Instalador com associação de arquivos `.pdf` e ícone do `.exe`

---

## Notas

- A suíte de testes é a rede de segurança: toda mudança planejada acima deve
  entrar com o seu próprio teste, e nenhuma regressão na suíte atual é aceitável.
- O projeto evita novas dependências: toda funcionalidade planejada aqui foi
  pensada para reusar o que já existe (extração de texto, medição de geometria,
  gravação de PDF) antes de cogitar uma biblioteca nova.
