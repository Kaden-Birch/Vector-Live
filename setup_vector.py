"""Per-user installation and local configuration backups. Python standard library only."""
from pathlib import Path
import datetime,json,os,shutil,sys,subprocess,tempfile
from storage import DATA as ROOT
import app_version
from storage import BACKUP_FILES as FILES, load
def data(root):
    return {s:load(root/s) for s in FILES if (root/s).is_file() and not (root/s).is_symlink()}
def backup(root):
    values=data(root)
    directory=root/'Backups'
    directory.mkdir(exist_ok=True)
    stamp=datetime.datetime.now().strftime('Vector-%Y%m%d-%H%M%S-%f')
    file=directory/(stamp+'.json')
    # Exclusive creation protects existing backups even across concurrent processes.
    sequence=0
    while True:
        try:
            stream=file.open('x',encoding='utf8')
            break
        except FileExistsError:
            sequence+=1
            file=directory/f'{stamp}_{sequence:06d}.json'
    with stream:
        json.dump(dict(version=1,settings=values),stream,allow_nan=False,indent=1)
    return file
def restore(root,path):
    if path.stat().st_size>20_000_000:raise ValueError('Backup too large')
    d=json.loads(path.read_text('utf8'))
    values=d['settings']
    if isinstance(values,dict):
        for legacy in ('axis-profile.json','cruise.json'):values.pop(legacy,None)
    if d['version']!=1 or type(values)!=dict or not values or set(values)-set(FILES):raise ValueError('Invalid or empty backup')
    for k,v in values.items():
        if type(v)!=(list if k=='layouts.json' else dict):raise ValueError('Invalid entry '+k)
    if 'profiles.json' in values:
        from flight import valid_profile,BASE,layout
        for row in values['profiles.json'].values():
            if not isinstance(row,dict):raise ValueError('Bad profile')
            if 'prefs' in row:
                prefs={**BASE,**row['prefs']}
                cfg=prefs['cfg']
                prefs['cfg']={**BASE['cfg'],**cfg,'fx':{**BASE['cfg']['fx'],**cfg['fx']}}
                if not valid_profile(prefs):raise ValueError('Invalid profile')
                row['prefs']=prefs
    if 'options.json' in values:
        from combat import BAR
        fields=values['options.json'].get('bar',BAR[:4])
        if len(fields)!=4 or any(n not in BAR for n in fields):raise ValueError('Invalid status bar')
        values['options.json'].setdefault('wallet',True)
    values['grips.json']={k:values.get('grips.json',{}).get(k) is True for k in ('stick','throttle')}
    values['grips.json']['auto']=False
    before=backup(root)
    with tempfile.TemporaryDirectory(dir=root) as td:
        tmp=Path(td)
        for name,d in values.items():(tmp/name).write_text(json.dumps(d,allow_nan=False),'utf8')
        for name in values:(tmp/name).replace(root/name)
    return before

def install(src,dest):
    if src.resolve()==dest.resolve():raise ValueError('Already installed here. Run Start.cmd.')
    if dest.exists() and any(dest.iterdir()):raise ValueError('An installation already exists here. Apply the matching patch or choose a clean installation.')
    names=(src/'release-files.txt').read_text('utf8').splitlines()+['release-files.txt']
    for name in names:
        f=(src/name)
        if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(src.resolve()) or Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Extract the full release before installing.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work=Path(tmp)/'Vector'
        for name in names:
            f=work/name;f.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src/name,f)
        if dest.exists():dest.rmdir()
        work.replace(dest)

def main():
    if sys.argv[-1]=='install':
        target=Path(os.environ['LOCALAPPDATA'])/'Programs'/f'Vector Live {app_version.LABEL} Portable'
        print(f'Install Vector Live {app_version.LABEL} Portable in',target,'and create a Start Menu shortcut?')
        if input('[y/N] ').lower()!='y':return
        install(ROOT,target)
        subprocess.run(['powershell.exe','-NoProfile','-Command',f"""
$ErrorActionPreference='Stop'
$path=Join-Path ([Environment]::GetFolderPath('Programs')) 'Vector Live {app_version.LABEL} Portable.lnk'
$shell=New-Object -ComObject WScript.Shell
$link=$shell.CreateShortcut($path)
$link.TargetPath=Join-Path $env:VECTOR_ROOT 'Start.cmd'
$link.WorkingDirectory=$env:VECTOR_ROOT
$link.Save()
"""],env={**os.environ,'VECTOR_ROOT':str(target)},check=True)
        print(f'Installed. Use Vector Live {app_version.LABEL} Portable in Start. First run installs dependencies.')
    else:
        print('Close Vector Live first. B = backup, R = restore, Enter = exit.')
        choice=input('Choice: ').lower()
        if choice=='b':print('Saved',backup(ROOT))
        elif choice=='r':
            files=sorted((ROOT/'Backups').glob('Vector-*.json'),reverse=True)
            if not files:raise ValueError('No backups in the Backups folder.')
            for i,path in enumerate(files):print(i+1,path.name)
            i=int(input('Number: '))-1
            if not 0<=i<len(files):raise ValueError('Invalid selection')
            print('Restore',files[i].name,'over matching settings? Use only your own trusted backups.')
            if input('[y/N] ').lower()=='y':
                print('Restored. Previous configuration saved to',restore(ROOT,files[i]))
if __name__=='__main__':
    try:main()
    except Exception as e:raise SystemExit('Setup failed. '+str(e))
