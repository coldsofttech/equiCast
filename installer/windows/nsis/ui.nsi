; NSIS installer for the desktop app (equicast-ui). Windows only; see common.nsh for the options.
;
;   makensis /DAPP_NAME="equiCast" /DAPP_VERSION=0.1.0 /DSOURCE_DIR=..\..\build\installer\equicast-ui \
;            /DOUT_FILE=..\..\dist\equicast-0.1.0.setup.exe installer\nsis\ui.nsi
; scripts/build_installer.py does this from the project's own metadata.

; Stable id of this product: keep it for the life of the project, so a newer setup replaces an
; older install. Generate a new one for your project (python -c "import uuid; print(uuid.uuid4())").
!define GUID "{C125D6F3-BECB-4AB2-BBA0-AAB77D1E8EED}"
!define MAIN_EXE "equicast-ui.exe"
!define INSTALL_SUBDIR "UI"
!define HAS_DESKTOP

!include "common.nsh"
