# Plano de Distribuição e Instalação — EditePDF

Plano para transformar o EditePDF (hoje um `.exe` gerado por PyInstaller) em um
programa **instalável** no Windows e no Linux, com assinatura, empacotamento e
release. Documento de planejamento: onde há estimativa, está escrito
*estimativa*.

> Base: leitura do repositório. Commit local `d48e417`. Remoto
> `origin` = `github.com/higo-ricardo/EditePDF`; `main` em sincronia com
> `origin/main`. Não há **tags** nem **releases**.

---

## Sumário executivo — caminho mínimo viável

1. **Higiene de entrega** (baixo): corrigir o entry point quebrado, unificar a
   versão, preencher os placeholders do `LICENSE`.
2. **Identidade e binário** (baixo): ícone + recurso de versão no `.spec`; zip
   portátil.
3. **Instalador Windows** (médio): Inno Setup sobre um build **onedir**.
4. **Assinatura e release** (médio): certificado + `signtool` no CI + Release
   com checksums.
5. **Linux** (médio): tarball + `.desktop`; depois AppImage.

Tudo isso **reusa** o `EditePDF.spec`, a suíte de testes e o CI existentes;
**não** troca pypdfium2/Pillow; **não** exige reescrever o app; e mantém
`python main.py` funcionando durante o desenvolvimento.

---

## Progresso

- ✅ **Fase 0 — higiene de entrega**: versão com fonte única (`pyproject.toml` →
  `editepdf.__version__`), entry point corrigido (`editepdf.core.app:main`),
  URLs reais em `project.urls` (antes quebravam o `pip install`), `CHANGELOG.md`,
  razão social e CNPJ no `LICENSE` 1.1 (**o CNPJ é placeholder**), e crédito ao
  FreeType no *Sobre* e no README.
- ✅ **Fase 1 — identidade e binário**: `assets/` com arte-mestre, `editepdf.ico`
  (16–256) e `editepdf.png`, gerados por `assets/gerar_icones.py`; ícone e
  recurso de versão embutidos no `.exe`; modo headless `--autoteste`; o CI deixou
  de procurar `pdfium.dll` em `build/` e passou a rodar o próprio binário.
- ✅ **Fase 2 — instalador Windows**: variante **onedir** (modo `EDITEPDF_MODO`
  no `EditePDF.spec`), instalador **Inno Setup** em `instalador/EditePDF.iss`
  (per-user/per-machine, atalho, associação `.pdf` opcional, `LicenseFile`,
  `licenses/` visível), zip portátil e job `pacote` que compila o instalador.
  Validado localmente com Inno Setup 6.7.3: `EditePDF-Setup-1.0.0.exe` (17,25 MB)
  gerado com versão e fabricante corretos. O CI exercerá o pipeline completo
  (Chocolatey + `ISCC`) na próxima execução.
- 🟡 **Fase 3 — assinatura e release**: workflow reutilizável
  `.github/workflows/empacotar.yml` (build + **assinatura opcional** + checksums
  SHA-256 + inventário de dependências) compartilhado por `testes.yml` e
  `release.yml`; o `release.yml` publica um Release em tag `v*` e confere se a
  tag bate com `__version__`. A assinatura fica **pronta mas inerte** até
  existirem os secrets do certificado: sem eles, o release sai sem assinatura e
  o log avisa. Falta só comprar o certificado e criar os dois secrets.
- ⬜ **Fase 4** (Linux).

---

## 1. Estado atual e lacunas

### 1.1 O que já existe

- `EditePDF.spec` (raiz): PyInstaller **onefile**, `console=False`,
  `codesign_identity=None`, `upx=False`; embute `licenses/` e coleta
  `pypdfium2_raw` (o motor vem em pacote separado). Saída `dist/EditePDF.exe`
  (~21 MB).
- `main.py`: ponto de entrada; insere `src/` no `sys.path` se o pacote não
  estiver instalado.
- `executar.bat`: atalho Windows (`python main.py`).
- `requirements.txt`: `pypdfium2>=4.30` e `Pillow>=10.0`.
- CI `.github/workflows/testes.yml`: **Windows-only** (`windows-latest`), jobs
  `pdf`, `interface` (`continue-on-error`) e `pacote` (gera o `.exe` e publica o
  artefato `EditePDF-win64`). **Sem** assinatura, **sem** release, **sem** Linux.
- `.gitignore` já ignora `build/`, `dist/`, `*.egg-info/` e antecipa
  `*.msi/*.msix/*.appx/*.msixbundle`; o `.spec` é versionado de propósito.
- `licenses/`: 9 arquivos (pdfium, Pillow, Python PSF, Tcl/Tk, FreeType,
  pypdfium2 BSD/Apache/CC-BY).

### 1.2 Lacunas de instalabilidade

**Comuns**

1. **Entry point quebrado.** `pyproject.toml` declara
   `editepdf = "editepdf.app:main"`, mas o módulo real é
   `editepdf.core.app` — não existe `src/editepdf/app.py`. Um `pip install .`
   produziria um script que quebra.
2. **Versão em dois lugares.** `pyproject.toml` diz `0.1.0`;
   `src/editepdf/__init__.py` diz `__version__ = "1.0.0"`.
3. **Sem ícone de aplicação.** O `.exe` usa o ícone padrão do PyInstaller. Não
   há `.ico` nem `.png`/`.desktop`.
4. **Sem recurso de versão no binário (Windows).** Sem `version=` no `EXE(...)`,
   não há "Propriedades → Detalhes" (fabricante, versão, descrição) — piora a
   percepção no SmartScreen.
5. **Sem instalador / desinstalador / associação.** Nada de atalho no Menu
   Iniciar, desinstalador ou registro de `.pdf`.
6. **Sem assinatura de código.** Todo download dispara "Editor desconhecido".
7. **Sem canal de release.** O CI só guarda artefato por execução; não há
   Release, checksums nem changelog.
8. **`LICENSE` incompleto.** 19 placeholders `[...]` (razão social, CNPJ,
   endereço, preço, período de avaliação, foro, idioma…). Sem eles o contrato
   não é operável.
9. **Dependências sem pinagem.** `>=` impede builds reprodutíveis.

**Windows**

- Onefile extrai para `%TEMP%` a cada execução: cold start maior e mais atrito
  com antivírus/SmartScreen do que onedir.
- A `licenses/` embutida no onefile **não fica visível** ao usuário, o que
  contraria a Cláusula 8.2 do `LICENSE` ("na pasta `licenses/` do diretório de
  instalação"). O instalador precisa colocá-la **ao lado** do executável.

**Linux**

- **Tkinter não vem via pip**: depende de `python3-tk` (ou de Tcl/Tk embutido no
  pacote).
- No Linux, `pypdfium2` traz a **`libpdfium.so`** (não `pdfium.dll`). A lógica do
  `.spec` continua válida; só muda o nome do binário.
- Sem `.desktop`, ícone nem integração de menu.
- `core/config.py` já cai em `XDG_CONFIG_HOME`/`~/.config` — bom (só o nome
  "EditePDF" está fora da convenção de minúsculas do XDG).
- Tk usa diálogos próprios (não `xdg-desktop-portal`); em Flatpak/Snap isso
  exigiria liberar acesso ao sistema de arquivos.

**Achado no CI (verificar no runner).** O job `pacote` procura `pdfium.dll` em
`build/` para confirmar o empacotamento. No formato **onefile** a DLL fica
*dentro* do pacote (extraída em `%TEMP%\_MEIxxxxx`), não em `build/` — a
verificação tende a falhar ou a passar vaziamente. Trocar por um **smoke test**
que abra um PDF com o binário gerado (vale para `pdfium.dll` e `libpdfium.so`).

---

## 2. Windows — formatos

### 2.1 Onefile vs onedir

| Critério | Onefile (atual) | Onedir (p/ instalador) |
|---|---|---|
| Artefato | 1 `EditePDF.exe` (~21 MB) | pasta `EditePDF/` com `.exe` + `_internal/` |
| Cold start | extrai p/ `%TEMP%` a cada abertura | abre rápido, sem extração |
| Antivírus/SmartScreen | mais atrito | menos atrito |
| `licenses/` visível | não | sim, ao lado do `.exe` |
| Portátil/zip | ideal | empacotável em zip |
| Instalador | menos ideal | ideal |

**Recomendação:** manter o **onefile** como artefato portátil (zip) e adicionar
uma variante **onedir** para o instalador. Não reescrever a lógica: o mesmo
`Analysis` alimenta os dois modos; muda só **onde** binários e dados entram (no
próprio `.exe`, ou numa pasta ao lado, via `COLLECT`). O modo é escolhido por
variável de ambiente, para o `.spec` continuar sendo a fonte única:

```powershell
# portátil (padrão)
python -m PyInstaller EditePDF.spec --noconfirm
#                                                       -> dist\EditePDF.exe

# onedir, base do instalador
$env:EDITEPDF_MODO = "onedir"
python -m PyInstaller EditePDF.spec --noconfirm
#                                              -> dist\EditePDF\EditePDF.exe
```

> No onedir do PyInstaller 6, tudo (inclusive `licenses/`) cai em `_internal\`.
> Por isso o instalador copia `licenses/` para `{app}\licenses`, visível ao lado
> do `.exe` (Cláusula 8.2) — veja a seção 2.2.

### 2.2 Instalador

| Opção | Prós | Contras | Esforço (est.) |
|---|---|---|---|
| **Inno Setup** | grátis; atalho, associação, desinstalador, per-user/per-machine, aceita EULA; roda no CI (`iscc`) | só Windows | **Baixo/Médio** |
| NSIS | grátis, muito flexível | scripting mais cru | Médio |
| MSI/WiX | padrão corporativo (GPO/SCCM) | complexo; associação `.pdf` via MSI é trabalhosa | Alto |
| MSIX/AppX | loja/enterprise, atualização nativa | exige assinatura confiável e sandbox (ruim p/ onefile) | Alto |
| Portátil (zip) | zero instalação | sem atalho/associação/desinstalador | **Baixo** |

**Recomendação:** **Inno Setup** + **zip portátil**. MSI/Store só com demanda.

**Requisitos:**

- **Per-user vs per-machine:** `PrivilegesRequiredOverridesAllowed=dialog` —
  padrão per-machine (`C:\Program Files\EditePDF`) com opção "só para mim"
  (`%LOCALAPPDATA%\Programs\EditePDF`) sem UAC.
- **UAC:** só na instalação; o app roda `asInvoker`.
- **Associação `.pdf`:** via `[Registry]` (`HKCU`/`HKLM`) + `ChangesAssociations`
  + `SHChangeNotify`. No Windows 10/11 o usuário precisa confirmar em
  Configurações → Aplicativos padrão — oferecer como **checkbox**, não forçar.
- **Desinstalador:** Inno gera `unins000.exe`; perguntar antes de apagar
  `%APPDATA%\EditePDF`.
- **Tcl/Tk:** não precisa do sistema — o PyInstaller embute `tcl86t.dll`,
  `tk86t.dll` e os scripts.

Implementado em `instalador/EditePDF.iss` (a receita é versionada; a saída, não).
Destaques do que foi escrito:

- **Versão com fonte única:** `#define VERSAO GetFileVersion(...)` lê o recurso
  de versão do próprio `dist\EditePDF\EditePDF.exe` (gravado pelo `.spec` a
  partir de `__init__.py`); o CI também passa `/DVERSAO`.
- **`licenses/` visível:** o Inno copia `licenses\*` para `{app}\licenses`, além
  do que já vem no `_internal\` do onedir.
- **Associação `.pdf` opcional** (Task `associar`), por `OpenWithProgids` +
  `Applications\EditePDF.exe`; `ChangesAssociations=yes` dispara a notificação.
- **64 bits:** `ArchitecturesInstallIn64BitMode=x64compatible` para o `{autopf}`
  não cair em `Program Files (x86)`.

Compilar (precisa do build onedir pronto e do Inno 6.3+):

```powershell
iscc /DVERSAO=1.0.0 instalador\EditePDF.iss
#                       -> instalador\Output\EditePDF-Setup-1.0.0.exe
```

> `.gitignore` já cobre a saída do Inno (`instalador/Output/`) e os artefatos
> Linux (`*.AppImage`, `*.deb`, `*.rpm`).

---

## 3. Linux — formatos

| Formato | Prós | Contras | Esforço (est.) |
|---|---|---|---|
| **PyInstaller onedir + tarball + `.desktop`** | reusa o build atual; embute Tcl/Tk e `libpdfium.so` | sem "instalação" gerenciada | **Baixo/Médio** |
| **AppImage** | arquivo único, qualquer distro, sem root | precisa `linuxdeploy`/`appimagetool` | Médio |
| `.deb` / `.rpm` (fpm) | instalação gerenciada, deps declaradas | ferramenta nova; duas famílias | Médio |
| Flatpak | sandbox, Flathub, atualização | Tk não vem no runtime; sandbox bloqueia abrir PDFs fora de `~/` | Alto |
| Snap | sandbox, Snap Store, auto-update | `snapcraft`, confinamento, revisão | Alto |

**Sequência recomendada:** **tarball onedir + `.desktop`** → **AppImage** (canal
portátil) → **`.deb` via fpm**. Flatpak/Snap só com plano de loja Linux.

**Dependências de runtime:**

- **Tk:** preferir **embutir** Tcl/Tk no pacote (não depender de `python3-tk`).
- **`libpdfium.so`:** vem no wheel manylinux do pypdfium2. Verificar:

  ```bash
  pip download --only-binary=:all: --platform manylinux2014_x86_64 \
      --python-version 3.12 --implementation cp --abi cp312 -d /tmp/whl 'pypdfium2>=4.30'
  unzip -l /tmp/whl/*.whl | grep -i pdfium
  ```

- **Integração:** `.desktop` em `~/.local/share/applications` (per-user) ou
  `/usr/share/applications` (pacote); ícone em
  `~/.local/share/icons/hicolor/<size>/apps/` (AppImage: `.DirIcon`).

`editepdf.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=EditePDF
Comment=Leitor e editor de PDF
Exec=EditePDF %f
Icon=editepdf
Terminal=false
Categories=Office;Viewer;
MimeType=application/pdf;
```

---

## 4. Certificado e assinatura

### 4.1 Windows

- **OV vs EV:** ambos assinam com `signtool`. Antes o EV dava reputação imediata
  no SmartScreen; a orientação atual é que a **reputação se constrói com o
  tempo**, independentemente do tipo. Confirmar a política vigente.
- **Provedores:** **Azure Trusted Signing** (assinatura gerenciada, mais barata,
  exige ~3 anos de histórico verificável — *estimativa*: faixa de US$ 10/mês),
  DigiCert, Sectigo, Certum. *Estimativa* de custo: **OV US$ 100–400/ano; EV
  US$ 300–700/ano**. Validação de identidade: dias a semanas.
- **Assinatura com timestamp RFC 3161:**

  ```powershell
  signtool sign /fd SHA256 /td SHA256 /tr http://timestamp.digicert.com `
      /f cert.pfx /p $env:PFX_PASSWORD dist\EditePDF.exe
  ```

  Azure Trusted Signing: action `azure/trusted-signing-action` com OIDC.

- **O que assinar:** onefile → **só o `EditePDF.exe`** + **o instalador**. Onedir
  → `.exe` + instalador (opcionalmente `python3xx.dll` e `pdfium.dll`).
- **Sem certificado:** self-signed gera "Editor desconhecido" e "Windows
  protegeu o computador". **Inviável para venda comercial.** Alternativas:
  Microsoft Store, ou aceitar o aviso e instruir com checksums.

**Como a assinatura já está ligada (implementado).** O `empacotar.yml` assina os
três binários — o portátil, o `EditePDF.exe` de dentro do onedir (antes de virar
instalador) e o próprio instalador — na ordem certa, para o checksum refletir o
arquivo final. Basta criar dois secrets no repositório:

| Secret | Conteúdo |
|---|---|
| `WINDOWS_CERT_PFX_BASE64` | o `.pfx`, em base64: `[Convert]::ToBase64String([IO.File]::ReadAllBytes('cert.pfx'))` |
| `WINDOWS_CERT_PASSWORD` | a senha do `.pfx` |

Enquanto eles não existirem, o `release.yml` (que chama com `assinar: true`)
apenas registra um aviso e publica **sem assinatura** — decidir assinar vira só
"criar os secrets". Se o certificado vier por nuvem (Azure Trusted Signing,
DigiCert KeyLocker), troque os passos de `signtool` pela action OIDC
correspondente; o resto do pipeline não muda.

### 4.2 Linux

- **GPG:** assinar AppImage (assinatura embutida ou `.asc`), metadados de Flatpak
  e o repositório apt (Release/InRelease).
- **Checksums obrigatórios:** `SHA256SUMS` para todos os artefatos.
- **Notarização não se aplica** (isso é macOS).

---

## 5. Versionamento e release

1. **Fonte única de versão** (intervenção mínima): manter `__version__` em
   `src/editepdf/__init__.py` como fonte, ler essa versão no `.spec` para gerar
   o `version_info` do Windows e, no `pyproject.toml`, usar
   `dynamic = ["version"]` + `[tool.setuptools.dynamic] version = {attr =
   "editepdf.__version__"}`. Corrige `0.1.0` vs `1.0.0` sem dependência nova.
2. **Corrigir o entry point** para `editepdf = "editepdf.core.app:main"` (ou
   remover, já que o `.exe` usa `main.py`).
3. **Tags semânticas:** `git tag -a v1.0.0 -m "EditePDF 1.0.0"` e
   `git push origin v1.0.0`. A tag **dispara** o `release.yml`.
4. **Changelog:** `CHANGELOG.md` (feito).
5. **Artefatos por release (Windows):** `EditePDF-<v>-win64-portatil.zip`,
   `EditePDF-Setup-<v>.exe`, `EditePDF.exe`, `SHA256SUMS.txt`,
   `SBOM-dependencias.txt` e `LICENSE`. Linux entra na Fase 4.
6. **SBOM:** inventário leve feito com a biblioteca padrão do Python
   (`importlib.metadata`), sem ferramenta extra: nome, versão e licença declarada
   das dependências de runtime. Os textos completos das licenças vão em
   `licenses/`, dentro do zip. Um SBOM CycloneDX (`cyclonedx-py`) pode
   substituí-lo depois, se algum cliente pedir.
7. **Checksums:** `SHA256SUMS.txt` no formato do `sha256sum` (minúsculo, dois
   espaços), gerado com `Get-FileHash -Algorithm SHA256` e anexado ao Release.

**Como publicar (implementado).**

```bash
# 1. versão (fonte única) e changelog
#    edite src/editepdf/__init__.py e CHANGELOG.md
# 2. tag anotada -> dispara o release.yml
git tag -a v1.0.0 -m "EditePDF 1.0.0"
git push origin v1.0.0
```

O `release.yml` empacota (via `empacotar.yml`), assina se houver certificado, gera
os checksums e o SBOM, confere que a **tag bate com `__version__`** (falha se não
bater) e chama `gh release create` com notas automáticas. Para reprocessar uma
tag, apague-a e empurre de novo.

---

## 6. CI/CD

Estado: Windows-only. `testes.yml` (jobs `pdf`, `interface`, `pacote`) valida cada
push; `pacote` e o `release.yml` compartilham o empacotamento, que mora em
`empacotar.yml`. Falta a matriz Linux (Fase 4).

1. **Matriz Windows + Linux:**

   ```yaml
   strategy:
     matrix:
       os: [windows-latest, ubuntu-latest]
   runs-on: ${{ matrix.os }}
   ```

   Linux: `sudo apt-get install -y python3-tk` **se** não embutir Tcl/Tk; rodar
   `testar_documento.py` (mais portável) + smoke test de build.

2. **Corrigir a verificação de empacotamento:** abrir um PDF com o binário
   gerado (vale para Windows e Linux), em vez de procurar `pdfium.dll` em
   `build/`.
3. **Build reprodutível:** gerar `requirements-lock.txt` (`pip freeze`) e usar no
   CI; buildar a partir da tag.
4. **Assinatura no CI:** ✅ OV via PFX em base64 nos secrets + `signtool`, já
   ligada em `empacotar.yml`. Azure via OIDC (`id-token: write`) e Linux via GPG
   ficam para quando houver certificado/chave.
5. **Release automática em tag:** ✅ `release.yml` com
   `permissions: contents: write`, usando `gh release create` (a CLI que já vem
   no runner, sem action de terceiros), subindo artefatos + `SHA256SUMS.txt` +
   SBOM e conferindo tag × versão.

> O "bloqueio de remoto" **não procede**: `origin` existe e `main` está em
> sincronia. O que falta é **tag + release + assinatura**.

---

## 7. Qualidade de distribuição

| Item | Estado | Ação |
|---|---|---|
| **Ícone** | ausente | `.ico` multi-resolução (16/32/48/256) + `.png` (256) p/ Linux; `icon=` no `EXE`; `Icon=` no `.desktop` |
| **Recurso de versão (Windows)** | ausente | gerar `version_info.txt` (VSVersionInfo) e passar `version=` ao `EXE` |
| **Associação de arquivos** | ausente | instalador (Windows) + `MimeType=application/pdf` (Linux) |
| **Desinstalador** | ausente | Inno gera; no Linux, documentar |
| **`licenses/` visível** | só embutida | instalar ao lado do `.exe` (exigência da Cláusula 8.2) |
| **Tamanho** | ~21 MB | mantém; UPX desligado (correto — UPX agrava antivírus) |
| **Tempo de abertura** | README cita ~0,25 s | confirmar em VM limpa; onefile extrai no 1º run |
| **Teste em VM limpa** | pendente | Windows 10/11 sem Python e Ubuntu LTS limpo |
| **Vazamento de build** | `build/`/`dist/` ignorados | feito: `instalador/Output/`, `*.AppImage`, `*.deb`, `*.rpm` (tarball cai em `dist/`, já ignorado) |

---

## 8. Jurídico / comercial

1. **Preencher os 19 placeholders do `LICENSE`** (razão social, CNPJ, endereço,
   versão, preço, período de avaliação, política/termos de suporte, lei/foro,
   idioma, dados de aceite).
2. **Aceite de EULA no instalador:** Inno `LicenseFile=LICENSE`; opcionalmente
   uma tela na primeira execução.
3. **Créditos de terceiros:** ✅ `licenses/` fica visível na instalação (o
   instalador copia para `{app}\licenses`) e o **FreeType** (cláusula de
   publicidade da FTL) é creditado em *Ajuda → Sobre* e no README.
4. **Marca:** definir "EditePDF" e usá-la nos metadados do `.exe`/instalador e no
   `.desktop`.
5. **Compatibilidade de licença** já está correta: nenhum componente copyleft;
   tudo permite uso comercial proprietário sem royalties.

---

## 9. Riscos e esforço

| Caminho | Esforço | Risco | Pré-requisitos |
|---|---|---|---|
| Corrigir entry point/versão | **Baixo** | Baixo | nenhum |
| Ícone + version resource | **Baixo** | Baixo | PNG mestre |
| Preencher `LICENSE` | **Baixo** (técnico) | Jurídico médio | dados societários + revisão jurídica |
| Zip portátil (onefile) | **Baixo** | Baixo | CI já gera o `.exe` |
| Instalador Inno (onedir) | **Médio** | Baixo/Médio | variante onedir; Inno no CI |
| Assinatura OV no CI | **Médio** | Médio | certificado; reputação leva tempo |
| Release com tags + checksums + SBOM | **Médio** | Baixo | assinatura (ideal) |
| Linux tarball + `.desktop` | **Médio** | Médio | verificar `libpdfium.so`/Tk |
| AppImage | **Médio** | Médio | build Linux |
| `.deb`/`.rpm` (fpm) | **Médio** | Médio | fpm |
| Flatpak / Snap | **Alto** | Alto | decisão de canal |
| Auto-update | **Alto** | Médio/Alto | decisão de produto + hosting |

---

## 10. Roadmap em fases

**Fase 0 — Higiene de entrega (baixo)**
- Corrigir o entry point (`editepdf.core.app:main`) e unificar a versão.
- Criar `CHANGELOG.md`.
- Preencher os placeholders do `LICENSE` (com revisão jurídica) e citar
  **FreeType** no *Sobre*.

**Fase 1 — Identidade e binário (baixo)**
- `assets/editepdf.ico` + `assets/editepdf.png`; `icon=` e `version=` no `EXE`.
- Adicionar o zip portátil ao job `pacote`.
- Corrigir a verificação de empacotamento (smoke test abrindo um PDF).

**Fase 2 — Instalador Windows (médio)** — *implementado*
- ✅ Variante **onedir** no `.spec` (modo `EDITEPDF_MODO`) + `COLLECT`.
- ✅ Script **Inno Setup** (`instalador/EditePDF.iss`): per-user/per-machine,
  atalho, associação `.pdf` (checkbox), `LicenseFile=LICENSE`, `licenses/`
  visível, desinstalador.
- ✅ `.gitignore`: `instalador/Output/`, `*.AppImage`, `*.deb`, `*.rpm`.
- ✅ CI (`pacote`): zip portátil + build onedir + `ISCC` →
  `EditePDF-Setup-x.y.z.exe`.
- ✅ Compilação validada localmente (Inno Setup 6.7.3) → `EditePDF-Setup-1.0.0.exe`.
- ⬜ 1ª rodada do CI e teste em VM limpa (instalar/desinstalar de verdade).

**Fase 3 — Assinatura e release (médio)** — *implementado*
- ✅ **Workflow reutilizável** `empacotar.yml`: build + assinatura opcional +
  `SHA256SUMS.txt` + SBOM; compartilhado por `testes.yml` e `release.yml`.
- ✅ **Release em tag** (`release.yml`): `gh release create`, confere tag ×
  versão, `permissions: contents: write`.
- ✅ **Assinatura** (`signtool` + timestamp RFC 3161) pronta e ligada a dois
  secrets; **inerte** até o certificado existir.
- ⬜ Comprar o certificado (**Azure Trusted Signing** se houver histórico, senão
  OV), criar os secrets e fazer a 1ª release assinada.

**Fase 4 — Linux (médio)**
- Job Linux na matriz; validar pypdfium2 manylinux (`libpdfium.so`) e Tk embutido.
- Build onedir → **tarball** + `editepdf.desktop` + ícone.
- Depois **AppImage** e **`.deb` via fpm**.

**Fora da 1ª entrega:** Flatpak, Snap, MSI/WiX, Microsoft Store, auto-update,
`.rpm`. Todos incrementais; não bloqueiam a venda direta por site no Windows.

---

## Decisões que dependem do dono

| # | Pergunta | Recomendação padrão |
|---|---|---|
| 1 | Alvo: só Windows ou também Linux? | Começar por **Windows**; Linux na Fase 4 |
| 2 | Há orçamento para certificado OV/EV? | **OV** (~US$ 100–400/ano *est.*) |
| 3 | Azure Trusted Signing ou certificado tradicional? | **Azure** se houver ~3 anos de histórico; senão OV |
| 4 | Instalação per-user ou per-machine? | **As duas** (padrão per-machine) |
| 5 | Associação de `.pdf` obrigatória? | **Opcional (checkbox)** |
| 6 | Loja ou site próprio? | **Site próprio** + checksums |
| 7 | Aceite de EULA no instalador? | **Sim** (`LicenseFile=LICENSE`) |
| 8 | Auto-update é requisito? | **Não** na 1ª entrega |
| 9 | Licença vitalícia ou assinatura? ativação? | definir antes de fechar o `LICENSE` (não há ativação no código hoje) |
| 10 | Trial de 30 dias? | manter o texto; implementar só se lançar trial |
| 11 | Marca registrada? | definir e usar nos metadados; avaliar INPI |
| 12 | Versão do Python para release? | fixar 3.12 (estável) ou a 3.14 do CI atual, e pinar no lockfile |

---

## Referências no repositório

- `EditePDF.spec`, `pyproject.toml`, `requirements.txt`, `main.py`,
  `executar.bat`
- `instalador/EditePDF.iss`
- `.github/workflows/empacotar.yml` (empacotamento compartilhado),
  `testes.yml` (CI) e `release.yml` (release em tag)
- `licenses/`, `LICENSE`, `CHANGELOG.md`
- `src/editepdf/core/config.py` (caminho de config por SO)
- `docs/ROADMAP.md` (funcionalidades)
