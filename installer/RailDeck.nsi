; RailDeck · build with installer/build.py
; /TEST installs into an explicit alternate /D=... without shortcuts or registry entries.
Unicode true
RequestExecutionLevel user
ManifestSupportedOS all
ManifestDPIAware true
AllowSkipFiles off
SetCompressor /SOLID lzma
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "WinVer.nsh"
!include "x64.nsh"

!define APPDIR "$LOCALAPPDATA\Programs\RailDeck"
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\RailDeck"
!define MARKER "RailDeck.install.ini"
Name "RailDeck"
OutFile "${OUTPUT}"
InstallDir "${APPDIR}"
BrandingText "RailDeck  ${VERSION}"
VIProductVersion "${WIN_VERSION}"
VIAddVersionKey "ProductName" "RailDeck"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "RailDeck Setup"
VIAddVersionKey "FileVersion" "${WIN_VERSION}"
VIAddVersionKey "LegalCopyright" "RailDeck"

!define MUI_ICON "${SOURCE}\RailDeck.ico"
!define MUI_UNICON "${SOURCE}\RailDeck.ico"
!ifdef SIGN_UNINSTALLER
    ; Run after NSIS generates Uninstall.exe and before it embeds the image.
    ; Fail the compilation on any signing or verification error.
    !uninstfinalize '"%RAILDECK_BUILD_PYTHON%" -I -B "%RAILDECK_SIGN_HELPER%" --uninstaller "%1"' = 0
!endif
!define MUI_ABORTWARNING
!define MUI_LANGDLL_ALLLANGUAGES
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${PAYLOAD}\_internal\LICENSE"
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TEXT "$(Ready)"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Dutch"
!insertmacro MUI_LANGUAGE "German"
!insertmacro MUI_LANGUAGE "French"
!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "Japanese"
!insertmacro MUI_RESERVEFILE_LANGDLL

!macro Text lang ready failure
    LangString Ready ${lang} "${ready}"
    LangString Failure ${lang} "${failure}"
!macroend
!insertmacro Text ${LANG_ENGLISH} "Open RailDeck Demo or RailDeck Auto from the Start menu.$\r$\n$\r$\nUninstalling RailDeck will keep your settings." "Could not finish. Close RailDeck and check the installation folder. RailDeck requires Windows 10 or 11 (x64)."
!insertmacro Text ${LANG_DUTCH} "Open RailDeck Demo of RailDeck Auto via het startmenu.$\r$\n$\r$\nJe instellingen blijven bewaard als je RailDeck verwijdert." "Voltooien is mislukt. Sluit RailDeck en controleer de installatiemap. RailDeck vereist Windows 10 of 11 (x64)."
!insertmacro Text ${LANG_GERMAN} "Öffnen Sie RailDeck Demo oder RailDeck Auto im Startmenü.$\r$\n$\r$\nIhre Einstellungen bleiben bei der Deinstallation erhalten." "Vorgang fehlgeschlagen. Schließen Sie RailDeck und prüfen Sie den Installationsordner. RailDeck benötigt Windows 10 oder 11 (x64)."
!insertmacro Text ${LANG_FRENCH} "Ouvrez RailDeck Demo ou RailDeck Auto dans le menu Démarrer.$\r$\n$\r$\nVos paramètres seront conservés en cas de désinstallation." "Échec de l’opération. Fermez RailDeck et vérifiez le dossier d’installation. RailDeck nécessite Windows 10 ou 11 (x64)."
!insertmacro Text ${LANG_SPANISH} "Abre RailDeck Demo o RailDeck Auto desde el menú Inicio.$\r$\n$\r$\nTus ajustes se conservarán al desinstalar RailDeck." "No se pudo completar la operación. Cierra RailDeck y comprueba la carpeta de instalación. RailDeck requiere Windows 10 u 11 (x64)."
!insertmacro Text ${LANG_SIMPCHINESE} "从开始菜单打开 RailDeck Demo 或 RailDeck Auto。$\r$\n$\r$\n卸载 RailDeck 时会保留你的设置。" "操作失败。请关闭 RailDeck 并检查安装目录。RailDeck 需要 Windows 10 或 11（x64）。"
!insertmacro Text ${LANG_JAPANESE} "スタートメニューから RailDeck Demo または RailDeck Auto を開いてください。$\r$\n$\r$\nRailDeck をアンインストールしても設定は保持されます。" "処理を完了できませんでした。RailDeck を閉じ、インストール先を確認してください。Windows 10 または 11 (x64) が必要です。"

Var Scope
Var Stage
Var CleanRoot

!macro Fail
    MessageBox MB_ICONSTOP|MB_OK "$(Failure)" /SD IDOK
    SetErrorLevel 1
    Abort
!macroend

!macro Init
    SetShellVarContext current
    SetRegView 64
    StrCpy $Scope "user"
    ${GetParameters} $0
    ClearErrors
    ${GetOptions} $0 "/TEST" $1
    ${IfNot} ${Errors}
        StrCpy $Scope "test"
    ${EndIf}
    ClearErrors
!macroend

Function .onInit
    !insertmacro Init
    !insertmacro MUI_LANGDLL_DISPLAY
    ${IfNot} ${AtLeastWin10}
    ${OrIfNot} ${IsNativeAMD64}
        !insertmacro Fail
    ${EndIf}
    ${If} $Scope == "user"
        StrCpy $INSTDIR "${APPDIR}"
    ${ElseIf} $INSTDIR == "${APPDIR}"
    ${OrIf} $INSTDIR == "$LOCALAPPDATA\RailDeck"
        !insertmacro Fail
    ${EndIf}
FunctionEnd

Function un.onInit
    !insertmacro Init
    ReadINIStr $0 "$INSTDIR\${MARKER}" "RailDeck" "Scope"
    ${If} $0 == "test"
        StrCpy $Scope "test"
    ${ElseIf} $0 != "user"
    ${OrIf} $Scope != "user"
    ${OrIf} $INSTDIR != "${APPDIR}"
        !insertmacro Fail
    ${EndIf}
    ReadINIStr $0 "$INSTDIR\${MARKER}" "RailDeck" "Language"
    StrCmp $0 "" +2
    StrCpy $LANGUAGE $0
FunctionEnd

; Generate exact cleanup instructions at build time. Never erase a directory tree.
; Python is only needed on the build machine. Keep children ahead of their parents.
!tempfile OWNED
!system `"%RAILDECK_BUILD_PYTHON%" -I -B -c "from pathlib import Path; import sys; root=Path(sys.argv[1]); files=sorted((root/'_internal').rglob('*'),key=lambda p:-len(p.parts)); q=chr(34); d=chr(36); Path(sys.argv[2]).write_text(''.join(('RMDir ' if p.is_dir() else 'Delete ')+q+d+'CleanRoot'+chr(92)+str(p.relative_to(root)).replace(d,d+d)+q+chr(10) for p in files),encoding='utf-8-sig')" "${PAYLOAD}" "${OWNED}"` = 0

!macro Cleanup prefix
Function ${prefix}CleanOwned
    !include "${OWNED}"
    RMDir "$CleanRoot\_internal"
    Delete "$CleanRoot\RailDeck.exe"
    Delete "$CleanRoot\${MARKER}"
    Delete "$CleanRoot\Uninstall.exe"
    RMDir "$CleanRoot"
FunctionEnd
!macroend
!insertmacro Cleanup ""
!insertmacro Cleanup "un."
!delfile "${OWNED}"

; Only check the launcher in the actual destination, never another running copy.
!macro CheckLauncher
    ${If} ${FileExists} "$INSTDIR\RailDeck.exe"
        System::Call 'kernel32::CreateFileW(w "$INSTDIR\RailDeck.exe",i 0x40000000,i 0,p 0,i 3,i 0,p 0)p.r0'
        ${If} $0 == -1
            !insertmacro Fail
        ${EndIf}
        System::Call 'kernel32::CloseHandle(p r0)'
    ${EndIf}
!macroend

!macro Backup entry
    ${If} ${FileExists} "$INSTDIR\${entry}"
        Rename "$INSTDIR\${entry}" "$Stage\previous\${entry}"
        IfErrors rollback
    ${EndIf}
!macroend

!macro Commit entry
    Rename "$Stage\${entry}" "$INSTDIR\${entry}"
    IfErrors undo
!macroend

!macro Undo entry
    IfFileExists "$Stage\${entry}" +2
    Rename "$INSTDIR\${entry}" "$Stage\${entry}"
!macroend

!macro Restore entry
    IfFileExists "$Stage\previous\${entry}" 0 +2
    Rename "$Stage\previous\${entry}" "$INSTDIR\${entry}"
!macroend

; Leave unrelated shortcuts intact and keep track of the ones created here.
!macro Shortcut id path args
    ReadINIStr $0 "$Stage\previous\${MARKER}" "Links" "${id}"
    ${If} $0 == "1"
    ${OrIfNot} ${FileExists} "${path}"
        ClearErrors
        CreateShortcut "${path}" "$INSTDIR\RailDeck.exe" "${args}"
        ${IfNot} ${Errors}
            WriteINIStr "$INSTDIR\${MARKER}" "Links" "${id}" "1"
        ${EndIf}
    ${EndIf}
!macroend

!macro Unlink id path
    ReadINIStr $0 "$INSTDIR\${MARKER}" "Links" "${id}"
    StrCmp $0 "1" 0 +2
    Delete "${path}"
!macroend

Section "RailDeck"
    ; Never replace an unrelated installation or switch its scope.
    ${If} ${FileExists} "$INSTDIR\${MARKER}"
        ReadINIStr $0 "$INSTDIR\${MARKER}" "RailDeck" "Scope"
        StrCmp $0 $Scope 0 failed
    ${ElseIf} ${FileExists} "$INSTDIR\RailDeck.exe"
    ${OrIf} ${FileExists} "$INSTDIR\_internal"
    ${OrIf} ${FileExists} "$INSTDIR\Uninstall.exe"
        Goto failed
    ${EndIf}
    !insertmacro CheckLauncher
    ClearErrors
    SetOutPath "$INSTDIR"
    IfErrors failed
    GetTempFileName $Stage "$INSTDIR"
    IfErrors failed
    Delete "$Stage"
    CreateDirectory "$Stage\previous"
    IfErrors failed
    SetOutPath "$Stage"
    IfErrors cleanup
    File "${PAYLOAD}\RailDeck.exe"
    SetOutPath "$Stage\_internal"
    IfErrors cleanup
    File /r "${PAYLOAD}\_internal\*.*"
    SetOutPath "$INSTDIR"
    WriteUninstaller "$Stage\Uninstall.exe"
    WriteINIStr "$Stage\${MARKER}" "RailDeck" "Scope" "$Scope"
    WriteINIStr "$Stage\${MARKER}" "RailDeck" "Language" "$LANGUAGE"
    WriteINIStr "$Stage\${MARKER}" "RailDeck" "Version" "${VERSION}"
    IfErrors cleanup

    !insertmacro Backup "RailDeck.exe"
    !insertmacro Backup "_internal"
    !insertmacro Backup "Uninstall.exe"
    !insertmacro Backup "${MARKER}"
    !insertmacro Commit "_internal"
    !insertmacro Commit "Uninstall.exe"
    !insertmacro Commit "${MARKER}"
    !insertmacro Commit "RailDeck.exe"

    ${If} $Scope == "user"
        ClearErrors
        WriteRegStr HKCU "${ARP}" "DisplayName" "RailDeck"
        WriteRegStr HKCU "${ARP}" "DisplayVersion" "${VERSION}"
        WriteRegStr HKCU "${ARP}" "DisplayIcon" "$INSTDIR\RailDeck.exe"
        WriteRegStr HKCU "${ARP}" "InstallLocation" "$INSTDIR"
        WriteRegStr HKCU "${ARP}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
        WriteRegStr HKCU "${ARP}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
        WriteRegDWORD HKCU "${ARP}" "NoModify" 1
        WriteRegDWORD HKCU "${ARP}" "NoRepair" 1
        IfErrors undo
        CreateDirectory "$SMPROGRAMS\RailDeck"
        !insertmacro Shortcut "Demo" "$SMPROGRAMS\RailDeck\RailDeck Demo.lnk" "--demo"
        !insertmacro Shortcut "Auto" "$SMPROGRAMS\RailDeck\RailDeck Auto.lnk" "--auto"
        !insertmacro Shortcut "Desktop" "$DESKTOP\RailDeck.lnk" "--auto"
    ${EndIf}
    StrCpy $CleanRoot "$Stage\previous"
    Call CleanOwned
    RMDir "$Stage"
    ClearErrors
    Goto done

undo:
    !insertmacro Undo "RailDeck.exe"
    !insertmacro Undo "${MARKER}"
    !insertmacro Undo "Uninstall.exe"
    !insertmacro Undo "_internal"
rollback:
    !insertmacro Restore "_internal"
    !insertmacro Restore "Uninstall.exe"
    !insertmacro Restore "${MARKER}"
    !insertmacro Restore "RailDeck.exe"
cleanup:
    ; Preserve any backup that could not be restored.
    SetOutPath "$TEMP"
    RMDir "$Stage\previous"
    StrCpy $CleanRoot "$Stage"
    Call CleanOwned
    RMDir "$INSTDIR"
failed:
    !insertmacro Fail
done:
SectionEnd

Section "Uninstall"
    !insertmacro CheckLauncher
    SetOutPath "$TEMP"
    Delete "$INSTDIR\RailDeck.exe"
    ${If} ${FileExists} "$INSTDIR\RailDeck.exe"
        !insertmacro Fail
    ${EndIf}
    ${If} $Scope == "user"
        !insertmacro Unlink "Demo" "$SMPROGRAMS\RailDeck\RailDeck Demo.lnk"
        !insertmacro Unlink "Auto" "$SMPROGRAMS\RailDeck\RailDeck Auto.lnk"
        !insertmacro Unlink "Desktop" "$DESKTOP\RailDeck.lnk"
        RMDir "$SMPROGRAMS\RailDeck"
        ReadRegStr $0 HKCU "${ARP}" "InstallLocation"
        StrCmp $0 "$INSTDIR" 0 +2
        DeleteRegKey HKCU "${ARP}"
    ${EndIf}
    StrCpy $CleanRoot "$INSTDIR"
    Call un.CleanOwned
    ClearErrors
SectionEnd
