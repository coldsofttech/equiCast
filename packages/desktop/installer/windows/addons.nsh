; Add-ons live in $INSTDIR\addons, put there by their own installer, which leaves its uninstaller
; beside them. Uninstalling the app asks whether to remove them too; they stay unless the user says
; yes, or passes /ADDONS when silent.

!macro Remove_addons
  ${If} ${FileExists} "$INSTDIR\addons\uninstall.exe"
    StrCpy $R2 0
    ${un.GetParameters} $R0
    ClearErrors
    ${un.GetOptions} $R0 "/ADDONS" $R1
    ${IfNot} ${Errors}
      StrCpy $R2 1
    ${ElseIfNot} ${Silent}
      MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 \
        "Also remove the installed Pro add-ons?$\r$\nChoose No to keep them for later." IDNO +2
      StrCpy $R2 1
    ${EndIf}
    ClearErrors
    ${If} $R2 == 1
      ; _?= runs their uninstaller in place, so this waits for it; it cannot then delete itself.
      ExecWait '"$INSTDIR\addons\uninstall.exe" /S _?=$INSTDIR\addons'
      Delete "$INSTDIR\addons\uninstall.exe"
      RMDir "$INSTDIR\addons"
    ${EndIf}
  ${EndIf}
!macroend
