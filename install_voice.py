"""Optional local US English voice. Verify both files before updating either."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

from speech27 import HIGH

DIGESTS = {
    '.json': 'db42b97d9859f257bc1561b8ed980e7fb2398402050a74ddd6cbec931a92412f',
    '': '4cabf7c3a638017137f34a1516522032d4fe3f38228a843cc9b764ddcbcd9e09',
}

def install(target=HIGH):
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        subprocess.run([sys.executable,'-m','piper_tts.download_voices',
                        '--download-dir',d,target.stem],check=True)
        files = []
        for suffix,digest in DIGESTS.items():
            path=Path(d)/(target.name+suffix)
            with path.open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
                    raise ValueError('Voice file changed. Keeping the current voice.')
            files.append(path)
        for path in files:
            path.replace(target.parent/path.name)

if __name__=='__main__':
    install()
    print('Installed Lessac High. Restart Vector and select Neural in Atlas voice setup.')
