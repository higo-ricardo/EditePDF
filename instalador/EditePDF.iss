; --------------------------------------------------------------------------- ;
; EditePDF.iss — instalador Windows (Inno Setup).
;
; Este arquivo e FONTE, nao artefato: e a receita do instalador, como o
; EditePDF.spec e a do executavel. Por isso fica versionado; a saida
; (instalador\Output\) e ignorada.
;
; PRE-REQUISITOS
;   1. Ter o build onedir pronto:
;        $env:EDITEPDF_MODO="onedir"; python -m PyInstaller EditePDF.spec --noconfirm
;      (gera dist\EditePDF\EditePDF.exe)
;   2. Inno Setup 6.3 ou mais novo (para os identificadores de arquitetura
;      "x64compatible"). No CI ele e instalado via Chocolatey.
;
; COMPILAR
;   iscc /DVERSAO=1.0.0 instalador\EditePDF.iss
;   (sem /DVERSAO, ele le a versao do proprio dist\EditePDF\EditePDF.exe)
;
; SAIDA
;   instalador\Output\EditePDF-Setup-1.0.0.exe
; --------------------------------------------------------------------------- ;

; A versao tem UMA fonte: ela viaja no recurso de versao do EditePDF.exe,
; gravado pelo EditePDF.spec a partir de src/editepdf/__init__.py. O CI passa
; /DVERSAO; sem isso, lemos a FileVersion textual do proprio executavel (ex.:
; "1.0.0"). O caminho do .exe e montado a partir de SourcePath (variavel do
; preprocessor) para nao depender do diretorio de trabalho de quem chama o
; compilador.
#define DIR_SCRIPT AddBackslash(SourcePath)
#ifndef VERSAO
  #define VERSAO GetFileVersionString(DIR_SCRIPT + "..\dist\EditePDF\EditePDF.exe")
#endif

#define NOME "EditePDF"
#define EMPRESA "AltCode Soluções Digitais LTDA"
#define REPO "https://github.com/higo-ricardo/EditePDF"

[Setup]
; AppId identifica o produto entre versoes (upgrade x instalacao paralela) e e
; o que o desinstalador usa. Nao mude sem motivo: mudar faz o Windows tratar a
; nova versao como outro programa.
AppId={{E7A1C9D2-4B3F-4C8A-9E51-2D6B7A0F3C48}
AppName={#NOME}
AppVersion={#VERSAO}
AppVerName={#NOME} {#VERSAO}
AppPublisher={#EMPRESA}
AppPublisherURL={#REPO}
AppSupportURL={#REPO}
AppUpdatesURL={#REPO}
VersionInfoCompany={#EMPRESA}
VersionInfoDescription={#NOME} - leitor e editor de PDF
VersionInfoProductName={#NOME}
VersionInfoVersion={#VERSAO}

; Por-maquina por padrao (C:\Program Files\EditePDF), com a opcao "so para mim"
; (sem UAC) que o proprio Inno oferece na tela de escolha.
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\{#NOME}
DefaultGroupName={#NOME}
DisableProgramGroupPage=yes

; App de 64 bits: sem isto o {autopf} cairia em "Program Files (x86)".
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

; O EULA e o proprio LICENSE do repositorio: exibido e exigido antes de instalar.
LicenseFile=LICENSE
SetupIconFile=assets\editepdf.ico
UninstallDisplayIcon={app}\{#NOME}.exe
UninstallDisplayName={#NOME} {#VERSAO}

; Avisa o Windows que a associacao mudou (SHChangeNotify).
ChangesAssociations=yes

; SourceDir e a raiz do repositorio, entao todas as Sources abaixo se leem
; como "dist\...", "licenses\..." e "LICENSE". Os caminhos sao montados a
; partir de SourcePath (absoluto) para nao dependerem do diretorio de onde o
; compilador foi chamado.
SourceDir={#DIR_SCRIPT}..
OutputDir={#DIR_SCRIPT}Output
OutputBaseFilename={#NOME}-Setup-{#VERSAO}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "associar"; Description: "Associar arquivos .pdf ao {#NOME}"; GroupDescription: "Integracao com o Windows:"; Flags: unchecked

[Files]
; O executavel e tudo que o PyInstaller onedir gera (a pasta _internal inclusa).
Source: "dist\{#NOME}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
; licenses/ VISIVEL ao lado do executavel: a Clausula 8.2 do LICENSE exige a
; pasta no diretorio de instalacao. No onedir do PyInstaller 6 ela ficaria
; escondida em _internal\; aqui ela tambem vai para {app}\licenses.
Source: "licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#NOME}"; Filename: "{app}\{#NOME}.exe"
Name: "{autodesktop}\{#NOME}"; Filename: "{app}\{#NOME}.exe"; Tasks: desktopicon

[Registry]
; "HKA" = HKLM em instalacao por maquina, HKCU em instalacao por usuario.
; A associacao e OPCIONAL (Task "associar") e usa OpenWithProgids: no Windows
; 10/11 o usuario ainda precisa confirmar o padrao em Configuracoes; nao da
; para forcar em silencio, e tentar seria ma experiencia.
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "{#NOME}.pdf"; ValueData: ""; Flags: uninsdeletevalue; Tasks: associar
Root: HKA; Subkey: "Software\Classes\{#NOME}.pdf"; ValueType: string; ValueName: ""; ValueData: "Documento PDF"; Flags: uninsdeletekey; Tasks: associar
Root: HKA; Subkey: "Software\Classes\{#NOME}.pdf\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#NOME}.exe,0"; Tasks: associar
Root: HKA; Subkey: "Software\Classes\{#NOME}.pdf\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#NOME}.exe"" ""%1"""; Tasks: associar
Root: HKA; Subkey: "Software\Classes\Applications\{#NOME}.exe\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#NOME}.exe"" ""%1"""; Tasks: associar

[Run]
Filename: "{app}\{#NOME}.exe"; Description: "Abrir o {#NOME} agora"; Flags: nowait postinstall skipifsilent

; Nada em {app} e criado pelo app em tempo de execucao: as preferencias ficam
; em %APPDATA%\EditePDF e NAO sao removidas de proposito. Por isso nao ha
; secao [UninstallDelete]: o Inno ja remove tudo o que instalou.
