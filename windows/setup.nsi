Unicode true
Target amd64-unicode
RequestExecutionLevel user
!include "MUI2.nsh"
!include "LogicLib.nsh"
Name "Vector Live 3.15.0"
OutFile "../../VectorLiveSetup-3.15.0-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\Vector Live\3.15.0"
SetCompressor zlib
SetDatablockOptimize off
VIProductVersion "3.15.0.0"
VIAddVersionKey "ProductName" "Vector Live"
VIAddVersionKey "FileDescription" "Vector Live desktop installer"
VIAddVersionKey "FileVersion" "3.15.0"
VIAddVersionKey "LegalCopyright" "Unofficial companion. See included third-party notices."
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\VectorLive3150"
!define MUI_ICON "vector.ico"
!define MUI_UNICON "vector.ico"
!define MUI_WELCOMEPAGE_TITLE "Install Vector Live 3.15.0"
!define MUI_WELCOMEPAGE_TEXT "Close any previous copy of Vector Live. This installs the 64-bit desktop app for your Windows account.$\r$\n$\r$\nAn installed 3.13 or 3.14 profile is reused. Without an installed profile, you can import your portable folder on first launch.$\r$\n$\r$\nVector Live is an unofficial Star Citizen companion."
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
 SetOutPath "$INSTDIR"
 File /r "../../stage/*"
 ; Move only an exact previous Vector sign-in command. Leave other entries alone.
 ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "VectorLive314"
 ${If} $0 == '$\"$LOCALAPPDATA\Programs\Vector Live\3.14.0\VectorLive.exe$\" --game'
   ClearErrors
   WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "VectorLive315" '$\"$INSTDIR\VectorLive.exe$\" --game'
   IfErrors +2 0
   DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "VectorLive314"
 ${ElseIf} $0 == '$\"$LOCALAPPDATA\Programs\Vector Live\3.14.0\VectorLive.exe$\" --tray'
   ClearErrors
   WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "VectorLive315" '$\"$INSTDIR\VectorLive.exe$\" --tray'
   IfErrors +2 0
   DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "VectorLive314"
 ${EndIf}
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateDirectory "$SMPROGRAMS\Vector Live 3.15"
 CreateShortcut "$SMPROGRAMS\Vector Live 3.15\Vector Live 3.15.lnk" "$INSTDIR\VectorLive.exe"
 CreateShortcut "$SMPROGRAMS\Vector Live 3.15\Troubleshooting.lnk" "$INSTDIR\TROUBLESHOOTING.md"
 CreateShortcut "$SMPROGRAMS\Vector Live 3.15\Vector Live Guide.lnk" "$INSTDIR\README.txt"
 CreateShortcut "$SMPROGRAMS\Vector Live 3.15\Vector Configuration.lnk" "$INSTDIR\Configuration.cmd"
 CreateShortcut "$SMPROGRAMS\Vector Live 3.15\Install Optional Voice.lnk" "$INSTDIR\Install-Voice.cmd"
 WriteRegStr HKCU "${REGKEY}" "DisplayName" "Vector Live 3.15"
 WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "3.15.0"
 WriteRegStr HKCU "${REGKEY}" "DisplayIcon" "$INSTDIR\VectorLive.exe"
 WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
 WriteRegStr HKCU "${REGKEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
 WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
 WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
SectionEnd
Section "Uninstall"
 DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "VectorLive315"
 SetShellVarContext current
 Delete "$SMPROGRAMS\Vector Live 3.15\Vector Live 3.15.lnk"
 Delete "$SMPROGRAMS\Vector Live 3.15\Troubleshooting.lnk"
 Delete "$SMPROGRAMS\Vector Live 3.15\Vector Live Guide.lnk"
 Delete "$SMPROGRAMS\Vector Live 3.15\Vector Configuration.lnk"
 Delete "$SMPROGRAMS\Vector Live 3.15\Install Optional Voice.lnk"
 RMDir "$SMPROGRAMS\Vector Live 3.15"
 DeleteRegKey HKCU "${REGKEY}"
 !include "remove.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
SectionEnd
