Unicode true
Target amd64-unicode
RequestExecutionLevel user
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "version.nsh"
Name "Vector Live ${VECTOR_BUILD}"
OutFile "..\..\VectorLiveSetup-${VECTOR_BUILD}-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\Vector Live\${VECTOR_BUILD}"
SetCompressor zlib
SetDatablockOptimize off
VIProductVersion "${VECTOR_VERSION}.0"
VIAddVersionKey "ProductName" "Vector Live"
VIAddVersionKey "FileDescription" "Vector Live desktop installer"
VIAddVersionKey "FileVersion" "${VECTOR_VERSION}"
VIAddVersionKey "LegalCopyright" "Unofficial companion. See included third-party notices."
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${VECTOR_UNINSTALL}"
!define MUI_ICON "vector.ico"
!define MUI_UNICON "vector.ico"
!define MUI_WELCOMEPAGE_TITLE "Install Vector Live ${VECTOR_BUILD}"
!define MUI_WELCOMEPAGE_TEXT "Close any previous copy of Vector Live. This installs the 64-bit desktop app for your Windows account.$\r$\n$\r$\nThe previous installation stays available. The first upgrade launch backs up the shared profile. Without an installed profile, you can import your portable folder on first launch.$\r$\n$\r$\nVector Live is an unofficial Star Citizen companion."
!define MUI_FINISHPAGE_RUN "$INSTDIR\VectorLive.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open Vector Live"
!insertmacro MUI_PAGE_WELCOME
!define MUI_LICENSEPAGE_TEXT_TOP "Review local data, optional network sharing and hardware permissions before installing."
!define MUI_LICENSEPAGE_BUTTON "Continue"
!insertmacro MUI_PAGE_LICENSE "../BEFORE-INSTALL.txt"
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro checkRunning
 System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\VectorLiveDesktop313") p.r0'
 ${If} $0 != 0
   System::Call 'kernel32::CloseHandle(p r0)'
   MessageBox MB_OK|MB_ICONEXCLAMATION "Exit Vector Live from the tray first." /SD IDOK
   Abort
 ${EndIf}
!macroend
Function .onInit
 !insertmacro checkRunning
FunctionEnd
Function un.onInit
 !insertmacro checkRunning
FunctionEnd
Section
 SetShellVarContext current
 !insertmacro checkRunning
 IfFileExists "$INSTDIR\*.*" 0 +3
 MessageBox MB_OK|MB_ICONEXCLAMATION "This version folder already exists. Do not overwrite it. Use the existing installation or uninstall that version first." /SD IDOK
 Abort
 SetOutPath "$INSTDIR"
 FileOpen $0 "$INSTDIR\install.pending" w
 IfErrors 0 +2
 Abort
 FileClose $0
 ClearErrors
 File /r "..\..\stage\*"
 IfErrors 0 +2
 Abort
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateDirectory "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}"
 CreateShortcut "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Vector Live ${VECTOR_LABEL}.lnk" "$INSTDIR\VectorLive.exe"
 CreateShortcut "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Troubleshooting.lnk" "$INSTDIR\TROUBLESHOOTING.md"
 CreateShortcut "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Vector Live Guide.lnk" "$INSTDIR\README.txt"
 CreateShortcut "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Vector Configuration.lnk" "$INSTDIR\Configuration.cmd"
 CreateShortcut "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Install Optional Voice.lnk" "$INSTDIR\Install-Voice.cmd"
 CreateShortcut "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Recover profile.lnk" "$INSTDIR\VectorLive.exe" "--recover"
 WriteRegStr HKCU "${REGKEY}" "DisplayName" "Vector Live ${VECTOR_LABEL}"
 WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "${VECTOR_BUILD}"
 WriteRegStr HKCU "${REGKEY}" "DisplayIcon" "$INSTDIR\VectorLive.exe"
 WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
 WriteRegStr HKCU "${REGKEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
 WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
 WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
 IfErrors 0 +2
 Abort
 Delete "$INSTDIR\install.pending"
SectionEnd
Section "Uninstall"
 ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${VECTOR_STARTUP}"
 ${If} $0 == '$\"$INSTDIR\VectorLive.exe$\" --game'
 ${OrIf} $0 == '$\"$INSTDIR\VectorLive.exe$\" --tray'
   DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${VECTOR_STARTUP}"
 ${EndIf}
 Delete "$INSTDIR\install.pending"
 Delete "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Recover profile.lnk"
 SetShellVarContext current
 Delete "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Vector Live ${VECTOR_LABEL}.lnk"
 Delete "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Troubleshooting.lnk"
 Delete "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Vector Live Guide.lnk"
 Delete "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Vector Configuration.lnk"
 Delete "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}\Install Optional Voice.lnk"
 RMDir "$SMPROGRAMS\Vector Live ${VECTOR_LABEL}"
 DeleteRegKey HKCU "${REGKEY}"
 !include "remove.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
SectionEnd
