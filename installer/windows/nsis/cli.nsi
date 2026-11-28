; NSIS installer for the command line (equicast-cli). Windows; see common.nsh for the options.
;
;   makensis /DAPP_NAME="Example CLI" /DAPP_VERSION=0.1.0 /DSOURCE_DIR=..\..\build\installer\equicast-cli \
;            /DOUT_FILE=..\..\dist\equicast-cli-0.1.0.setup.exe installer\nsis\cli.nsi
; scripts/build_installer.py does this from the project's own metadata.

; Stable id of this product: keep it for the life of the project, so a newer setup replaces an
; older install. Generate a new one for your project (python -c "import uuid; print(uuid.uuid4())").
!define GUID "{A17676E8-28CC-43CD-A73D-711380AD08C2}"
!define MAIN_EXE "equicast-cli.exe"
!define INSTALL_SUBDIR "CLI"
!define HAS_PATH

!include "common.nsh"
