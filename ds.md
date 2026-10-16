# DS — Nova estética do EditePDF (tokens → tema → widgets)

Fonte: `design_system.md` (template NutriScan) + wireframes `docs/wireframe-nova-estetica.html`, `docs/wireframe-busca-v2.html`, `docs/wireframe-tipografia-v2.html`.
Regra de ouro: `tokens.py` (matéria-prima, sem Tk/lógica/I-O) → `tema.py` (único tradutor) → `widgets/` + `ui/` (só consomem tema). Violações quebram teste AST.

## 1. Tokens (APROVADO: paleta sombria + tipografia v2)
- Cromia clara (legado, mantida p/ tema claro): cromo `#f6f4ef` / papel `#ffffff` / hover `#ece9e1` / borda `#d8d3c8` / desab `#a8a49b` / sec `#4a4a4a` / prim `#1c1c1c`; acento `#1f3a5f` / suave `#e6ebf2` / foco `#2b5288`; palco `#37373b` / sombra `#2a2a2e`.
- Conteúdo (sobre papel branco, igual nos dois temas): realce `#ffd94d`+`#c99a00`, ativo `#ff8c42`+`#b35c00`, pulso `#ffb27a`, seleção `#2f6fd0`+`#1b4a94`, faixa `#e0a400`, aguardando `#eceae4`, dica `#ffffe1`, erro `#a00000`.
- Escuro legado realocado em `ESCURO` (sem hex fora daqui).
- Ação (botão v2): preto-hover `#332F26`, export `#E2EFEC/#0A5A55`, import `#E8EDFB/#1B3E99`, novo `#EDEBE5/#4A4438`, desab `#EAE7E0`.
- **BUSCA sombria (APROVADA, 4 hues)** — `BUSCA = {fundo:#161A20, barra:#222936, texto:#E8EDF3, acento:#6EA8FE}` + derivados `linha #2E3644` (texto ~15% sobre barra) e `secundario #9AA3B2` (texto ~65%). Contraste medido (execução, não estimativa):
  texto/barra 12.40 · texto/fundo 14.83 · acento/barra 6.04 · acento/fundo 7.23 · pílula fundo-sobre-acento 7.23 — todos ≥ AAA/foco.
- **Tipo (APROVADO)**: sans `Segoe UI` corpo 9→**10**, tooltip 8→**9**; manchete `Georgia`→**`Sitka Heading` 13** (ascent 18 vs 15, −6% largura, teste Tk real); instrumento/número `Bahnschrift SemiBold Condensed 11` (richo −21% vs Segoe em caixa-alta); entrada editável segue `Consolas` tabular; ícones `Segoe UI Symbol` 11. `CANDIDATAS_NUMERO = (Bahnschrift SemiBold Condensed, Bahnschrift Condensed, Arial Narrow, Segoe UI)` + `resolver_familias()` pura. Caixa-alta condensada só em rótulo-instrumento. `−` U+2212, `²` U+00B2, `·` U+00B7.
- Espaço base-4 `{4,8,12,16,24,32,40}`, `ALVO_MINIMO 26` barra busca 30–32 (padding vertical; width Tk é em chars), `RAIO 0` (web mostra 6–8px, Tk retângulo — não fingir), `DURACAO hover120/popover150/revelacao55`.
- Contraste declarado em `PARES_TEXTO` (+ 5 pares BUSCA). Desabilitado isento §1.4.3.

## 2. Tema (único com aparência) — APLICAR paleta sombria no app todo
- `TEMA_CLARO` mantido; **`TEMA_ESCURO` remapeado p/ BUSCA**: `superficie/superficie_elevada=#222936`, `palco/sombra=#161A20`, `texto_primario=#E8EDF3`, `texto_secundario=#9AA3B2`, `borda=#2E3644`, `acento=#6EA8FE`, `acento_suave=#6EA8FE`-mistura, dica/aguardando/erro escuros correspondentes.
- Papéis novos: `busca_fundo/barra/texto/acento/linha`, `fonte_manchete (Sitka 13)`, `fonte_instrumento (Bahnschrift 11)`, botão v2 (`botao_primario_*`, `acao_export/import/novo_*`, `desabilitado_*`).
- `construir_estilo()`: `resolver_familias()` antes de `configure`; base via `configure()`, variantes `<contexto>.<papel>.T<Widget>`. Superfície é par (`TLabel` vs `Cartao.TLabel`).

## 3. Widgets (só tema) — APROVADOS busca v2 + botão v2 + toolbar/menu v2
- **Busca v2**: barra `tk.Frame` (`busca_barra`) + campo afundado (`busca_fundo`, ícone lupa acento, `Entry` sem borda + hint `Ctrl F`) + pílula contador (fundo acento, some quando vazio) + nav ícone 32×30 + opções inline `Aa/exata` + `✕`. API mantida (`var_termo/ignorar/inteira/status`, `entrada`, `btn_anterior/proximo`, `mostrar_resultado`, `focar`). Foco: borda+anel 2px acento.
- **Toolbar v2 (menu/ícones em branco — CORRIGIDO)**: causa medida — `U+1F4C1/1F50D/1F512` medem 15px = `.notdef` na Symbol (Tk não pinta emoji colorido). `GLIFO` remapeado: pasta→`U+1F5C0` (16px ✓), lupa→`U+2315` (11px ✓), cadeado removido (diálogo de senha vira selo textual `PDF PROTEGIDO` em instrumento). `BarraFerramentas` refeita em `tk.Button` flat com papéis de superfície (hover `borda`, foco anel acento, filete `borda`), mesma língua da busca; API mantida (`btn_anterior/proximo`, `rotulo_zoom`, `var_*`).
- **Menu escuro (faixa nativa clara + clique mudo — CORRIGIDO)**: o Windows
  desenha a menubar nativa sempre clara e ignora `bg/fg`; e janelas de menu
  do Tk (`post()`→`mapped 0`, `tk_popup()` trava — medido) não abrem aqui.
  `menus.py` agora usa faixa `Frame` row 0 com 5 `Button`s + `_Suspenso`
  (`Toplevel` comum, que mapeia): itens como linhas com hover em acento,
  atalho à direita, `●/○` no tema, recentes embutidos no Arquivo (sem
  cascata). Fecha ao escolher/Escape/FocusOut/clique fora (guarda na raiz,
  sem acumular entre reconstruções). Troca documentada: sem Alt-letra e sem
  setas; Ctrl+/F1/F11 seguem globais.
- Botão v2: peso, não cor; primária preta; espinha 3px = dado (`botao_com_espinha`, `winfo_class=="TButton"` preservado p/ testes); 5 estados; toolbar 36×30.
- Estado vazio: título em `fonte_manchete`, cartão elevado sobre palco. Zoom/status números em `fonte_instrumento`, entrada página em mono. Progresso filete 3px acento. Só revelação 55ms.

## 4. Layout
Toolbar (abrir | ◀ ▶ | − %instrumento + | 🔍 | título manchete) / busca v2 / palco `#161A20` com páginas / status (Página mono + instrumento + msg + recentes) / progresso. Popover zoom: 4 presets + 3 modos sobre elevada. Tema padrão passa a **escuro** (config `"tema": "escuro"`).

## 5. Verificação
- `tests/test_arquitetura.py` (AST): sem import tokens fora de `ui/estilos`, sem hex fora de `tokens.py` (+ trava dos 5 pares BUSCA e fallback sem Bahnschrift).
- `tests/test_arquitetura.py` `regra_glifos` (diferencial Tk, pula sem display): todo `GLIFO` mede ≠ `U+E000` na `Segoe UI Symbol` — trava pasta/lupa contra tofu.
- `tests/testar_documento.py` + `tests/testar_interface.py` (geometria/screenshot; widget válido com dimensão errada não levanta exceção).
