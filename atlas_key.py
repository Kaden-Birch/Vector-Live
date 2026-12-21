"""Atlas credentials belong to the desktop account, outside Vector settings."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

class AtlasKey:
    def __init__(self):
        self.path=None
        self.crypto=None
        self.source='none'
        if os.name=='nt' and os.getenv('LOCALAPPDATA'):
            self.path=Path(os.environ['LOCALAPPDATA'])/'Vector Live'/'atlas.dpapi'
            try:
                import win32crypt
                self.crypto=win32crypt
            except ImportError:pass

    def load(self):
        env=os.environ.pop('OPENAI_API_KEY','').strip()
        if self.path and self.path.exists():
            try:
                value=self.crypto.CryptUnprotectData(self.path.read_bytes(),None,None,None,1)[1].decode('ascii')
                if not self.valid(value):raise ValueError()
                self.source='saved'
                return value
            except Exception:
                self.source='unreadable'
                return ''
        if self.valid(env):
            self.source='environment'
            return env
        return ''

    @staticmethod
    def valid(value):
        return isinstance(value,str) and 16<=len(value)<=1024 and value.isascii() and value.isprintable() and ' ' not in value

    def change(self,action,value):
        if action=='remove':
            if self.path:self.path.unlink(missing_ok=True)
            self.source='none'
            return ''
        if not self.valid(value):raise ValueError()
        if action=='session':
            self.source='session'
            return value
        if action!='save' or not self.path or not self.crypto:raise ValueError()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=None
        try:
            data=self.crypto.CryptProtectData(value.encode('ascii'),'Vector Live Atlas',None,None,None,1)
            with NamedTemporaryFile(dir=self.path.parent,delete=False) as f:
                tmp=Path(f.name)
                f.write(data)
            tmp.replace(self.path)
        finally:
            if tmp:tmp.unlink(missing_ok=True)
        self.source='saved'
        return value

    def status(self):
        return dict(source=self.source,canSave=bool(self.crypto),stored=bool(self.path and self.path.exists()))
