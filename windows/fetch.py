"""Fetch pinned build inputs into a local cache. Never install tools globally."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
TOOLS = {
    'zig.zip': ('d859994725ef9402381e557c60bb57497215682e355204d754ee3df75ee3c158',
                'https://ziglang.org/download/0.13.0/zig-windows-x86_64-0.13.0.zip'),
    'nsis-common.deb': ('103a3284c1a5356efa0aba90fdfc391c3cde8e7df8726377cef0f98471584047',
                        'https://deb.debian.org/debian/pool/main/n/nsis/nsis-common_3.11-1_all.deb'),
    'nsis.zip': ('c7d27f780ddb6cffb4730138cd1591e841f4b7edb155856901cdf5f214394fa1',
                 'https://downloads.sourceforge.net/project/nsis/NSIS%203/3.11/nsis-3.11.zip'),
}

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def runtime():
    for line in (ROOT/'windows/runtime.lock').read_text().splitlines():
        sha, name = line.split()
        if Path(name).name != name:
            raise ValueError(name)
        yield name, sha

def url(name, sha):
    if name in TOOLS:
        return TOOLS[name][1]
    if name.startswith('python-'):
        return 'https://www.python.org/ftp/python/'+name.split('-')[1]+'/'+name
    package, version = name.removesuffix('.tar.gz').split('-')[:2]
    with urlopen(f'https://pypi.org/pypi/{package}/{version}/json', timeout=45) as r:
        for file in json.load(r)['urls']:
            if (file['filename'] == name and file['digests']['sha256'] == sha
                    and urlsplit(file['url']).hostname == 'files.pythonhosted.org'):
                return file['url']
    raise ValueError('No matching upstream file: '+name)

def fetch(cache, name, sha, offline):
    target = cache/name
    if target.exists():
        if digest(target) != sha:
            raise ValueError('Invalid cached file: '+name)
        return
    if offline:
        raise FileNotFoundError(target)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        path = Path(tmp)/name
        with urlopen(url(name, sha),timeout=120) as response, path.open('wb') as out:
            shutil.copyfileobj(response,out)
        if digest(path) != sha:
            raise ValueError('Digest mismatch: '+name)
        path.replace(target)
    print('Verified',name,flush=True)

def prepare(cache, offline=False):
    cache.mkdir(parents=True, exist_ok=True)
    tasks = list(runtime()) + [(name, spec[0]) for name,spec in TOOLS.items()]
    with ThreadPoolExecutor(5) as pool:
        jobs = [pool.submit(fetch,cache,name,sha,offline) for name,sha in tasks]
        for job in jobs:
            job.result()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    prepare(parser.parse_args().cache)
