#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

static const wchar_t *title=L"Vector Live";
int WINAPI wWinMain(HINSTANCE h,HINSTANCE old,PWSTR args,int show) {
    HANDLE mutex=CreateMutexW(NULL,FALSE,L"Local\\VectorLiveDesktop313");
    if(!mutex) return 1;
    if(GetLastError()==ERROR_ALREADY_EXISTS){
        HANDLE event=OpenEventW(EVENT_MODIFY_STATE,FALSE,L"Local\\VectorLiveShow313");
        if(event) { SetEvent(event); CloseHandle(event); }
        else MessageBoxW(NULL,L"Vector is starting. Use its tray icon to open Control Center.",title,MB_OK);
        return 0;
    }
    HANDLE event=CreateEventW(NULL,FALSE,FALSE,L"Local\\VectorLiveShow313");
    wchar_t root[1024],exe[1200],cmd[2400];
    DWORD len=GetModuleFileNameW(NULL,root,1024);
    if(!len||len>=1024||!wcsrchr(root,L'\\'))return 1;
    *wcsrchr(root,L'\\')=0;
    swprintf(exe,1200,L"%ls\\runtime\\pythonw.exe",root);
    const wchar_t *startup=!wcscmp(args,L"--recover") ? L" --recover" : !wcscmp(args,L"--game") ? L" --game" : !wcscmp(args,L"--tray") ? L" --tray" : L"";
    BOOL replay=FALSE;
    DWORD code=1;
    do {
        STARTUPINFOW si={0};si.cb=sizeof(si);
        PROCESS_INFORMATION pi={0};
        swprintf(cmd,2400,L"\"%ls\" -B \"%ls\\desktop_boot.py\"%ls",exe,root,replay?L" --replay":startup);
        startup=L"";
        if(!CreateProcessW(exe,cmd,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,root,&si,&pi)){
            MessageBoxW(NULL,L"Could not start the bundled runtime. Reinstall Vector Live.",title,MB_ICONERROR);return 1;
        }
        CloseHandle(pi.hThread);
        WaitForSingleObject(pi.hProcess,INFINITE);
        GetExitCodeProcess(pi.hProcess,&code);CloseHandle(pi.hProcess);
        replay=!replay;
    }while(code==33);
    if(code!=0 && code!=42) MessageBoxW(NULL,L"Vector Live stopped unexpectedly. Check your installation and the Logs folder in %LOCALAPPDATA%\\Vector Live\\Data.",title,MB_ICONERROR);
    CloseHandle(event);CloseHandle(mutex);
    return code;
}
