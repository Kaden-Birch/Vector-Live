from speech27 import MODEL
import subprocess,sys,hashlib,tempfile
from pathlib import Path
if __name__=='__main__':
    MODEL.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MODEL.parent) as d:
        subprocess.run([sys.executable,'-m','piper_tts.download_voices','--download-dir',d,MODEL.stem],check=True)
        for suffix,digest in [('.json','efe19c417bed055f2d69908248c6ba650fa135bc868b0e6abb3da181dab690a0'),('','5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f')]:
            p=Path(d)/(MODEL.name+suffix)
            if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise SystemExit('Voice file changed. Keeping system speech.')
            p.replace(MODEL.parent/p.name)
