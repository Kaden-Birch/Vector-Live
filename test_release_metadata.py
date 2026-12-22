"""Offline checks for release identity, dependency inventory and package ownership."""
import json
from pathlib import Path
import re
import runpy
import shutil
from tempfile import TemporaryDirectory

import app_version
import integration314
import local_art
import storage


def identity(root):
    assert integration314.ENTRY == app_version.STARTUP
    assert app_version.VERSION in local_art.panel()
    for name in ('center38.html', 'center38.js', 'panel.html'):
        body = app_version.render(Path(name))
        assert b'__VECTOR_VERSION__' not in body and app_version.VERSION.encode() in body
    for bad in ('3.16', '3.16.00', '3.16.0-beta', '65536.0.0', '3.16.0\nX'):
        try:
            app_version.validate(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    shutil.copyfile('app_version.py', root/'app_version.py')
    for version, startup, uninstall in [('3.15.0','VectorLive315','VectorLive3150'),
                                        ('3.16.1','VectorLive-3.16.1','VectorLive-3.16.1')]:
        (root/'VERSION.txt').write_text(version, 'ascii')
        module = runpy.run_path(str(root/'app_version.py'))
        module['generate'](root)
        assert module['STARTUP'] == startup and module['UNINSTALL'] == uninstall
        header = (root/'version.h').read_text()
        assert version.replace('.', ',')+',0' in header and version in header
        nsis = (root/'version.nsh').read_text()
        for name in ('VERSION','STARTUP','LABEL','UNINSTALL'):
            assert f'!define VECTOR_{name} "{module[name]}"' in nsis
        assert version.encode() in module['render'](Path('center38.js'))
    (root/'BUILD_ID.txt').write_text('3.16.1-beta.2','ascii')
    beta = runpy.run_path(str(root/'app_version.py'))
    beta['generate'](root)
    assert beta['STARTUP']=='VectorLive-3.16.1-beta.2'
    assert beta['LABEL']=='3.16.1-beta.2'
    assert 'VECTOR_BUILD "3.16.1-beta.2"' in (root/'version.nsh').read_text()
    assert '3,16,1,0' in (root/'version.h').read_text()


def inventory():
    files = Path('release-files.txt').read_text().splitlines()
    assert len(files) == len(set(f.casefold() for f in files))
    assert {'VERSION.txt','app_version.py','updater.py','update_manifest.py','updates.js','atlas317.js','release/trust.json','CIG-LICENSE.txt','ORION-LICENSE.txt',
            'THREE-LICENSE.txt','VOSK-MODEL-LICENSE.txt','telemetry.pb','holo.js'} <= set(files)
    assert not any(f.startswith('release/') and f!='release/trust.json' for f in files)
    private = set(storage.BACKUP_FILES) | {'updates.json','launch.json','replay-launch.json','atlas-notes.json','atlas-pins.json','demo-atlas-pins.json','desktop.running'}
    for f in files:
        name = f.casefold()
        assert Path(f).name.casefold() not in private, f
        assert not name.startswith(('logos/','voices/','logs/','backups/','.venv/')), f
        assert not name.endswith(('.dpapi','.glb','.sqlite','.sqlite-wal','.sqlite-shm','.exe','.log','.onnx','.pem','.pfx')), f
    def key(name):
        return re.sub('[-_.]+','-',name.lower())
    expected = {}
    locked = set()
    for line in Path('windows/runtime.lock').read_text().splitlines():
        digest, archive = line.split()
        assert re.fullmatch('[0-9a-f]{64}', digest) and Path(archive).name == archive
        package, version, _ = (archive.removesuffix('.tar.gz')+'-').split('-',2)
        package = 'cpython' if package=='python' else key(package)
        assert package not in expected
        expected[package] = version
        locked.add((package,version,digest))
    for line in Path('windows/checks.lock').read_text().splitlines():
        requirement,sha = line.split(' --hash=sha256:')
        name,version = requirement.split('==')
        assert (key(name),version,sha) in locked, requirement
    packages = json.loads(Path('renderer/package-lock.json').read_text())['packages']
    expected['three-js'] = packages['node_modules/three']['version']
    expected['vosk english model'] = '0.15 small US'
    assert 'vosk-model-small-en-us-0.15/am/final.mdl' in files
    rows = Path('DEPENDENCIES.md').read_text('utf8').splitlines()
    actual = {}
    for row in rows:
        if row.startswith('| ') and not row.startswith('| Component '):
            _,name,version,*_ = row.split('|')
            actual[key(name.strip())] = version.strip()
    assert actual == expected, actual.items() ^ expected.items()
    print(len(files),'manifest entries,',len(expected),'inventory entries checked')


def cache_checks(root):
    fetch = runpy.run_path('windows/fetch.py')['fetch']
    path = root/'cache.zip'
    for content, error in [(None, FileNotFoundError), (b'corrupt', ValueError)]:
        if content is not None:
            path.write_bytes(content)
        try:
            fetch(root, path.name, '0'*64, offline=True)
        except error:
            continue
        raise AssertionError('Missing or corrupt cache input accepted')
    import hashlib
    fetch(root, path.name, hashlib.sha256(b'corrupt').hexdigest(), offline=True)


if __name__ == '__main__':
    with TemporaryDirectory() as d:
        identity(Path(d))
        cache_checks(Path(d))
    inventory()
