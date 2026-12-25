Unicode true
!include "LogicLib.nsh"
!include "x64.nsh"
!include "MUI2.nsh"
Name "Collage Office Records Standalone"
OutFile "Collage_Office_Records_Standalone_Windows_Setup.exe"
InstallDir "$LOCALAPPDATA\CollageOfficeStandalone\App"
RequestExecutionLevel user
SetCompressor zlib
VIProductVersion "6.2.4.1"
VIAddVersionKey "ProductName" "Collage Office Records Standalone Preview"
VIAddVersionKey "FileDescription" "Windows x64 offline installer"
VIAddVersionKey "FileVersion" "RC6.2.4 Standalone Preview"
VIAddVersionKey "LegalCopyright" "Collage Office Records"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  SetShellVarContext current
  System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\CollageOfficeStandaloneRunning") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_ICONEXCLAMATION "Close Collage Office from its notification-area icon before installing."
    Abort
  ${EndIf}
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "This installer requires 64-bit Windows."
    Abort
  ${EndIf}
FunctionEnd

Section "Standalone"
  SetOutPath "$INSTDIR"
  File /r "payload\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\Collage Office Standalone"
  CreateShortCut "$DESKTOP\Collage Office Records (Standalone).lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\web\launcher.py"' "$INSTDIR\office.ico"
  CreateShortCut "$SMPROGRAMS\Collage Office Standalone\Collage Office Records.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\web\launcher.py"' "$INSTDIR\office.ico"
  CreateShortCut "$SMPROGRAMS\Collage Office Standalone\Collage Office Recovery.lnk" "$INSTDIR\Recovery.cmd"
  CreateShortCut "$SMPROGRAMS\Collage Office Standalone\Installation and recovery guide.lnk" "$WINDIR\notepad.exe" '"$INSTDIR\STANDALONE.md"'
  CreateShortCut "$SMPROGRAMS\Collage Office Standalone\Samples.lnk" "$INSTDIR\Samples"
  CreateShortCut "$SMPROGRAMS\Collage Office Standalone\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CollageOfficeStandalone" "DisplayName" "Collage Office Records Standalone"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CollageOfficeStandalone" "DisplayVersion" "RC6.2.4 Standalone Preview"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CollageOfficeStandalone" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CollageOfficeStandalone" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CollageOfficeStandalone" "NoRepair" 1
SectionEnd

Function un.onInit
  SetShellVarContext current
  System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\CollageOfficeStandaloneRunning") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_ICONEXCLAMATION "Exit Collage Office before uninstalling."
    Abort
  ${EndIf}
FunctionEnd
Section "Uninstall"
  Delete "$DESKTOP\Collage Office Records (Standalone).lnk"
  RMDir /r "$SMPROGRAMS\Collage Office Standalone"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\CollageOfficeStandalone"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\web"
  RMDir /r "$INSTDIR\Samples"
  Delete "$INSTDIR\Recovery.cmd"
  Delete "$INSTDIR\STANDALONE.md"
  Delete "$INSTDIR\office.ico"
  Delete "$INSTDIR\requirements-standalone.txt"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
