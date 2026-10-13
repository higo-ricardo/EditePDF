# Licenças dos componentes de terceiros

Esta pasta acompanha a distribuição do **EditePDF** e contém os textos
integrais das licenças de todos os componentes de terceiros utilizados pelo
programa, conforme exigido pelas próprias licenças e pela Cláusula 8 do
[`LICENSE`](../LICENSE).

Estes textos **não podem ser modificados**. Se você distribuir o programa,
distribua esta pasta inteira, sem alterações.

---

## Compontees e arquivos correspondentes

| Componente | Versão | Licença | Arquivo |
|---|---|---|---|
| pypdfium2 | 5.13.0 | BSD-3-Clause **ou** Apache-2.0 | `pypdfium2-BSD-3-Clause.txt`, `pypdfium2-Apache-2.0.txt` |
| pypdfium2 (arquivos de dados) | 5.13.0 | CC-BY-4.0 | `pypdfium2-CC-BY-4.0.txt` |
| PDFium (motor de PDF) | embarcado no pypdfium2 | BSD-3-Clause **e** Apache-2.0 | `pdfium-LICENSE.txt` |
| Pillow | 12.3.0 | MIT-CMU | `Pillow-LICENSE.txt` |
| FreeType | embarcado no Pillow | FreeType License (FTL) | `FreeType-FTL.txt` |
| Python (interpretador e `tkinter`) | 3.14 | PSF License v2 | `Python-PSF-LICENSE.txt` |
| Tcl/Tk (invocado por `tkinter`) | 9.0 | Tcl/Tk License (estilo BSD) | `Tcl-Tk-license.terms.txt` |

### Nenhuma biblioteca copyleft

O EditePDF **não** utiliza PyMuPDF, MuPDF nem qualquer biblioteca sob
licença copyleft (GPL, AGPL, LGPL, MPL). Toda a código distribuído com o
programa vem das licenças permissivas listadas acima.

---

## Por que estes componentes são compatíveis com software proprietário

Todas as licenças acima são **permissivas**. Elas permitem usar o componente
em um produto comercial fechado **sem**:

- pagar royalties ao titular;
- publicar o código-fonte do produto que o utiliza;
- licenciar o produto sob copyleft.

Em troca, exigem apenas que os avisos de copyright e os textos de licença
sejam preservados e accompany a distribuição — que é exatamente o que esta
pasta faz.

---

## Créditos e reconhecimentos

O EditePDF reconhece publicamente os seguintes projetos:

- **PDFium** — motor de renderização de PDF, desenvolvido no projeto
  Chromium. Copyright (c) 2014 The PDFium Authors e Contribuidores.
- **FreeType** — motor de renderização de fontes. Copyright (c) 2001–2025
  David Turner e Contribuidores.
- **Python** — linguagem e biblioteca padrão. Copyright (c) 2001 Python
  Software Foundation.
- **Tkinter / Tcl-Tk** — conjunto de widgets. Copyrighted by the Regents of
  the University of California, Sun Microsystems, Inc., Scriptics Corporation,
  ActiveState Corporation and other parties.
- **Pillow** — biblioteca de manipulação de imagens. Copyright (c) 2010
  Jeffrey 'Alex' Clark e Contribuidores.
- **pypdfium2** — interface Python para o PDFium. Copyright (c) 2026
  geisserml; pypdfium2-team.

---

## Nota sobre a cláusula de publicidade do FreeType

O FreeType 2 é distribuído sob a **FreeType License (FTL)**, semelhante à BSD
**porém com uma cláusula de publicidade**: ela exige que o projeto FreeType
seja citado explicitamente na documentação do produto.

Este produto satisfaz essa exigência:

1. O reconhecimento consta da seção **Créditos e reconhecimentos** acima, que
   deve ser reproduzido na documentação e na tela **Ajuda → Sobre** do
   programa.
2. O texto integral da FTL está em `FreeType-FTL.txt`.

---

## Origem dos textos

| Arquivo | Origem |
|---|---|
| `pypdfium2-BSD-3-Clause.txt` | `github.com/pypdfium2-team/pypdfium2` — `LICENSES/` |
| `pypdfium2-Apache-2.0.txt` | `github.com/pypdfium2-team/pypdfium2` — `LICENSES/` |
| `pypdfium2-CC-BY-4.0.txt` | `github.com/pypdfium2-team/pypdfium2` — `LICENSES/` |
| `pdfium-LICENSE.txt` | `github.com/chromium/pdfium` — `LICENSE` |
| `FreeType-FTL.txt` | `github.com/freetype/freetype` — `docs/FTL.TXT` |
| `Tcl-Tk-license.terms.txt` | `github.com/tcltk/tcl` — `license.terms` |
| `Pillow-LICENSE.txt` | distribuição oficial do Pillow (`pillow-*.dist-info/licenses/`) |
| `Python-PSF-LICENSE.txt` | distribuição oficial do Python (`LICENSE.txt`) |

Os textos locais (`Pillow`, `Python`) foram copiados das instalações usadas
para compilar, garantindo que correspondam exatamente às versões embarcadas.
Os demais foram obtidos dos repositórios oficiais dos projetos, nas versões
correntes no momento da emissão.

---

## Atualização

Ao trocar a versão de qualquer dependência, revise esta pasta:

- copie o novo `LICENSE` do Pillow;
- confira se a nova versão do pypdfium2 trouxe componentes adicionais e,
  em caso afirmativo, inclua os textos em `BUILD_LICENSES/` que a
  distribuição de origem (`sdist`) traz;
- atualize a tabela de versões acima e o **Anexo I** do `LICENSE`.

---

*Esta pasta é complementar ao contrato de licença do programa e não altera,
limita ou substitui os termos de nenhuma das licenças acima.*
