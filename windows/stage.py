"""Assemble offline runtime from the embedded Python ZIP and pinned Windows wheels."""
from pathlib import Path
import shutil,zipfile,sys,hashlib,tarfile
root=Path(__file__).resolve().parents[1]
out=root.parent/'stage'
rt=out/'runtime'
lib=rt/'Lib/site-packages'
if out.exists() and any(out.iterdir()):raise RuntimeError('Use an empty staging folder')
lib.mkdir(parents=True,exist_ok=True)
for line in (root/'windows/runtime.lock').read_text().splitlines():
    digest,name=line.split()
    p=root.parent/'wheels'/name
    if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError(name)
    if name == 'srt-3.5.3.tar.gz':
        # Vosk uses only the pure Python module. Never execute the source build.
        meta = lib/'srt-3.5.3.dist-info'
        meta.mkdir()
        with tarfile.open(p) as archive:
            for src,dst in [('srt.py',lib/'srt.py'),('LICENSE',meta/'LICENSE'),('PKG-INFO',meta/'METADATA')]:
                dst.write_bytes(archive.extractfile('srt-3.5.3/'+src).read())
        continue
    with zipfile.ZipFile(p) as z:
        for item in z.infolist():
            n=item.filename
            if item.is_dir():continue
            if n.startswith('PySide6/resources/') and '.debug.' in n:continue
            target=lib/n
            if name.endswith('.zip'):target=rt/n
            elif '.data/data/' in n:target=rt/n.split('.data/data/',1)[1]
            elif '.data/purelib/' in n:target=lib/n.split('.data/purelib/',1)[1]
            elif '.data/platlib/' in n:target=lib/n.split('.data/platlib/',1)[1]
            if n.startswith('PySide6/') and (n.split('/')[1] in ('qml','examples','include','typesystems','glue','scripts','doc') or (n.endswith('.exe') and not n.endswith('QtWebEngineProcess.exe'))):continue
            if n.startswith('PySide6/translations/qtwebengine_locales/') and not n.endswith('en-US.pak'):continue
            if n.startswith(('pygame/tests/','pygame/examples/','win32/test/','win32com/test/')):continue
            if not target.resolve().is_relative_to(rt.resolve()):raise ValueError(n)
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(item) as src,target.open('wb') as f:shutil.copyfileobj(src,f)
(rt/'python312._pth').write_text('python312.zip\n.\n..\nLib/site-packages\nLib/site-packages/win32\nLib/site-packages/win32/lib\nLib/site-packages/pythonwin\nLib/site-packages/pywin32_system32\nimport site\n')
for dll in (lib/'pywin32_system32').glob('*.dll'):shutil.copy2(dll,rt)
for dll in rt.glob('*140*.dll'):shutil.copy2(dll,lib/'PySide6')
print('Runtime ready')
