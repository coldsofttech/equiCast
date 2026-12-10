; NSIS installer for equiCast (equicast.exe), built by packages/desktop/scripts/build.py into
; equicast-desktop-<version>-windows-x64-setup.exe. Windows only.
;
; The behaviour is in common.nsh (pages, per-user or all-users install, silent use, uninstaller).
; This file holds only what is specific to this app; everything else (GUID, APP_NAME, APP_VERSION,
; STAGE_DIR, UI_EXE, INSTALL_DIR, ...) is passed with /D by build.py, see the list in common.nsh.

; The app keeps its database and logs here; the uninstaller asks before removing it.
!define USER_DATA_DIR "$LOCALAPPDATA\ColdSoft Technologies\equiCast"

!include "${__FILEDIR__}\common.nsh"
