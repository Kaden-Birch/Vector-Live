"""Run the shipped regression scripts on an isolated copy of the program."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

def main():
    root = Path(__file__).resolve().parent
    node = shutil.which('node')
    if not node:
        raise SystemExit('Install Node.js to run the UI checks.')
    env = os.environ.copy()
    for key in ('OPENAI_API_KEY','PYTHONPATH','PYTHONOPTIMIZE'):
        env.pop(key,None)
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        manifest = 'release-files.txt'
        names = (root/manifest).read_text(encoding='utf8').splitlines()
        missing = {p.name for ext in ('py','js') for p in root.glob('test*.'+ext)} - set(names)
        if missing:
            raise SystemExit('Tests missing from release-files.txt: '+', '.join(sorted(missing)))
        for name in names+[manifest]:
            src = (root/name).resolve()
            dst = tmp/src.relative_to(root)
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst)
        count = 0
        for exe, pattern in ((sys.executable,'test*.py'),(node,'test*.js')):
            for script in sorted(tmp.glob(pattern)):
                print(script.name,flush=True)
                subprocess.run([exe,script.name],check=True,cwd=tmp,env=env,timeout=120)
                count += 1
        print(count,'checks passed')

if __name__=='__main__':
    main()
