"""Write an inventory from the exact input archives used to build the runtime."""
from pathlib import Path
from email.parser import BytesParser
import zipfile,hashlib,json,tarfile

root=Path(__file__).resolve().parents[1]
rows=[]
for line in (root/'windows/runtime.lock').read_text().splitlines():
    digest,name=line.split()
    path=root.parent/'wheels'/name
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError(name)
    if name.endswith('.zip'):
        rows.append(('CPython','3.12.10','PSF and included third-party notices'))
        continue
    if name == 'srt-3.5.3.tar.gz':
        with tarfile.open(path) as archive:
            info=BytesParser().parsebytes(archive.extractfile('srt-3.5.3/PKG-INFO').read())
            rows.append((info['Name'],info['Version'],info['License']))
        continue
    with zipfile.ZipFile(path) as archive:
        info=BytesParser().parsebytes(archive.read(next(x for x in archive.namelist() if x.endswith('.dist-info/METADATA'))))
        lic=info.get('License-Expression') or info.get('License') or ', '.join(x.split(' :: ')[-1] for x in info.get_all('Classifier',[]) if x.startswith('License ::'))
        if not lic or len(lic)>130 or '\n' in lic or lic=='UNKNOWN':lic='Review package notices'
        rows.append((info['Name'],info['Version'],lic))
js=json.loads((root/'renderer/package-lock.json').read_text())['packages']
rows.extend([('Three.js',js['node_modules/three']['version'],'MIT'),('Vosk English model','0.15 small US','See VOSK-MODEL-LICENSE.txt')])
with (root/'DEPENDENCIES.md').open('w',encoding='utf8') as f:
    print('# Bundled component inventory\n\nArchive metadata is informational. It does not resolve redistribution rights. See RELEASE-REVIEW.md and the individual notices. The source build uses Zig 0.13, NSIS 3.11 and esbuild '+js['node_modules/esbuild']['version']+'. Optional voice models are downloaded separately.\n\n| Component | Version | Declared license or review reference |\n|---|---|---|',file=f)
    for row in sorted(rows,key=lambda r:r[0].lower()):print('| '+' | '.join(row)+' |',file=f)
