"""Build in a disposable workspace. Only the owner tool supplies a signer."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
import tarfile

from fetch import ROOT, digest, prepare, runtime


def run(cwd, *args):
    print('Running', Path(args[0]).name, *args[1:3], flush=True)
    subprocess.run(args, cwd=cwd, check=True)


def build(cache, output, offline, *, sign_binary=None, beta=0):
    if os.name != 'nt' or sys.version_info[:2] != (3, 12):
        raise SystemExit('Use Windows x64 with Python 3.12')
    version = (ROOT/'VERSION.txt').read_text('ascii').strip()
    if type(beta) is not int or not 0 <= beta <= 999999:
        raise ValueError('Invalid beta number')
    label = version + (f'-beta.{beta}' if beta else '')
    name = f'VectorLiveSetup-{label}-x64.exe'
    if output.exists() and any(output.iterdir()):
        raise SystemExit('Choose an empty output directory')
    prepare(cache, offline)
    with tempfile.TemporaryDirectory(prefix='vl-') as tmp:
        base = Path(tmp)
        src = base/'src'
        win = src/'windows'
        wheels = base/'wheels'
        wheels.mkdir()
        for archive, _ in runtime():
            shutil.copyfile(cache/archive, wheels/archive)
        # The upstream portable NSIS compiler ships only x86 stubs. Supply
        # matching 3.11 amd64 components without changing the installer target.
        for tool in ('zig.zip','nsis.zip'):
            with zipfile.ZipFile(cache/tool) as z:
                z.extractall(base)
        run(base, 'tar.exe', '-xf', cache/'nsis-common.deb', 'data.tar.xz')
        with tarfile.open(base/'data.tar.xz') as archive:
            for item in ('Stubs/zlib-amd64-unicode','Plugins/amd64-unicode/System.dll',
                         'Plugins/amd64-unicode/nsDialogs.dll'):
                target = base/'nsis-3.11'/item
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(archive.extractfile('./usr/share/nsis/'+item).read())
        manifest = 'release-files.txt'
        for f in (ROOT/manifest).read_text().splitlines()+[manifest]:
            if not (ROOT/f).resolve().is_relative_to(ROOT) or '..' in Path(f).parts or Path(f).is_absolute():
                raise ValueError(f)
            (src/f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/f, src/f)
        (src/'BUILD_ID.txt').write_text(label,'ascii')
        run(src, sys.executable, '-B', 'app_version.py')
        run(win, base/'zig-windows-x86_64-0.13.0/zig.exe', 'cc',
            '-target','x86_64-windows-gnu','-municode','-Wl,--subsystem,windows',
            '-Os','-s','vector.c','vector.rc','-luser32','-o','../VectorLive.exe')
        if sign_binary is not None:
            sign_binary(src/'VectorLive.exe')
        run(src, sys.executable, 'windows/inventory.py')
        if (src/'DEPENDENCIES.md').read_text('utf8') != (ROOT/'DEPENDENCIES.md').read_text('utf8'):
            raise ValueError('Bundled dependency inventory differs from DEPENDENCIES.md')
        run(src, sys.executable, 'windows/stage.py')
        run(src, sys.executable, 'windows/package.py')
        stage = base/'stage'
        run(stage, stage/'runtime/python.exe', '-B', '-c',
            'import storage, bridge, updater, desktop_boot, grpc, hid, win32crypt, sounddevice, '
            'pygame, srt, vosk, piper_tts, app_version; from PySide6.QtWebEngineWidgets import QWebEngineView; '
            'import atlas_voice; from websockets.sync.client import connect; '
            'import recovery; assert app_version.BUILD_ID == '+repr(label)+'; '+
            "assert storage.INSTALLED and 'stable' in updater.trust() and (storage.ROOT/'updates.js').is_file() and app_version.VERSION == "+repr(version))
        run(stage, stage/'runtime/python.exe', '-B', src/'test_atlas_integration.py', '--staged')
        run(win, base/'nsis-3.11/makensis.exe', '/V2', 'setup.nsi')
        installer = base/name
        for binary in [installer, stage/'VectorLive.exe']:
            with binary.open('rb') as stream:
                if stream.read(2) != b'MZ':
                    raise ValueError(binary)
                stream.seek(60)
                stream.seek(int.from_bytes(stream.read(4), 'little'))
                if stream.read(6) != b'PE\0\0\x64\x86':
                    raise ValueError('Expected an AMD64 executable: '+binary.name)
            run(base, 'powershell.exe','-NoProfile','-NonInteractive','-Command',
                "$v=(Get-Item -LiteralPath '"+str(binary).replace("'","''")+"').VersionInfo.FileVersion; "
                "if ($v -ne '"+version+"') { throw $v }")
        if sign_binary is not None:
            sign_binary(installer)
        output.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(installer, output/name)
        checksum = digest(output/name)
        (output/(name+'.sha256')).write_text(checksum+'  '+name+'\n','ascii')
        print('Signed candidate' if sign_binary else 'Unsigned local preview', name, checksum)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--beta', type=int, default=0)
    args = parser.parse_args()
    build(args.cache.resolve(), args.output.resolve(), args.offline, beta=args.beta)
