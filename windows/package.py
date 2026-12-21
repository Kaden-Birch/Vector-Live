from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[1]
dest=root.parent/'stage'
if not (dest/'runtime/pythonw.exe').is_file():raise RuntimeError('Stage the Windows runtime first')
if any(f.name!='runtime' for f in dest.iterdir()):raise RuntimeError('Use a clean runtime stage')
for item in ('QtWebEngineProcess.exe','Qt6WebEngineCore.dll','plugins/platforms/qwindows.dll','resources/icudtl.dat','resources/qtwebengine_resources.pak'):
    if not (dest/'runtime/Lib/site-packages/PySide6'/item).is_file():raise FileNotFoundError(item)
for f in (root/'release-files.txt').read_text().splitlines()+['VectorLive.exe','BUILD_ID.txt']:
    if f.startswith(('test','windows/','renderer/')) or f in ('Start.cmd','Install.cmd','run_checks.py','upgrade3112.py'):continue
    path=dest/f
    path.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(root/f,path)
with (root/'windows/remove.nsh').open('w',encoding='utf8') as stream:
    for path in sorted(dest.rglob('*'),reverse=True):
        name=str(path.relative_to(dest)).replace('/','\\').replace('$','$$')
        op='RMDir' if path.is_dir() else 'Delete'
        print(f'{op} "$INSTDIR\\{name}"',file=stream)
