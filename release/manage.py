"""Local candidate preparation. No GitHub credentials, tags or uploads."""
import argparse
import getpass
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from metadata import digest, identity, key_id, require, sign, timestamp, verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def external(path):
    path = path.resolve()
    require(not path.is_relative_to(ROOT), 'Keep keys and artifacts outside the checkout')
    return path


def trust():
    return json.loads((HERE/'trust.json').read_text('utf8'))


def pin(key):
    public = key.public_key()
    return {key_id(public):public.public_bytes_raw().hex()}


def create_key(path):
    path = external(path)
    require(sys.stdin.isatty(), 'Use an interactive owner terminal')
    password = getpass.getpass('New offline key passphrase: ')
    require(len(password) >= 16 and password == getpass.getpass('Repeat passphrase: '),
            'Use matching passphrases of at least 16 characters')
    key = Ed25519PrivateKey.generate()
    with path.open('xb') as out:
        out.write(key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,
                                   ser.BestAvailableEncryption(password.encode())))
    print('Public pin for independent review:',json.dumps(pin(key)))


def check_binary(path, version):
    with path.open('rb') as stream:
        require(stream.read(2)==b'MZ','Not an executable')
        stream.seek(60)
        stream.seek(int.from_bytes(stream.read(4),'little'))
        require(stream.read(6)==b'PE\0\0\x64\x86','Expected Windows x64')
    command = "param($p) (Get-Item -LiteralPath $p).VersionInfo.FileVersion"
    result = subprocess.check_output(['pwsh','-NoProfile','-NonInteractive','-Command',
        "& {"+command+"} '"+str(path).replace("'","''")+"'"],text=True)
    require(result.strip()==version,'File version mismatch')


def windows(args,path,signing=False):
    require(args.publisher.lower() in trust()['publisher_sha256'],'Unapproved publisher')
    command = ['pwsh','-NoProfile','-NonInteractive','-File',HERE/'authenticode.ps1',
               '-File',path,'-SignTool',args.signtool.resolve(),'-Fingerprint',args.publisher]
    if signing:
        command += ['-TimestampUrl',args.timestamp_url]
    subprocess.run(command,check=True)


def prepare(args, rehearsal):
    version = (ROOT/'VERSION.txt').read_text('ascii').strip()
    tag,name = identity(version,args.channel,args.beta)
    require(0 < args.sequence < 2**53, 'Invalid sequence')
    notes = args.notes.read_text('utf8').strip()
    require(notes and len(notes.encode())<=16384,'Missing or oversized notes')
    dest = external(args.output)
    require(not dest.exists(), 'Choose a new candidate folder')
    if rehearsal:
        key = Ed25519PrivateKey.generate()
        trusted = {args.channel:pin(key)}
        source = args.installer.resolve()
        require(source.name == identity(version,'stable',0)[1], 'Unexpected input name')
        require(digest(source)==Path(str(source)+'.sha256').read_text('ascii').split()[0],
                'Input checksum mismatch')
    else:
        trusted = trust()
        require(args.publisher.lower() in trusted['publisher_sha256'] and trusted[args.channel],
                'Production signing disabled until owner pins keys')
        require(sys.stdin.isatty(),'Use an interactive owner terminal')
        private = external(args.key).read_bytes()
        require(private.startswith(b'-----BEGIN ENCRYPTED PRIVATE KEY-----'),'Encrypted key required')
        key = ser.load_pem_private_key(private,getpass.getpass('Metadata passphrase: ').encode())
        require(isinstance(key,Ed25519PrivateKey) and pin(key).items() <= trusted[args.channel].items(),
                'Wrong channel signing key')
        require(input(f'Type {tag} to authorize local signing: ')==tag,'Cancelled')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'candidate'
        stage.mkdir()
        if not rehearsal:
            sys.path.insert(0,str(ROOT/'windows'))
            from build import build
            output = Path(tmp)/'build'
            build(args.cache.resolve(),output,True,beta=args.beta,sign_binary=lambda p: windows(args,p,True))
            source = output/name
        shutil.copyfile(source,stage/name)
        check_binary(stage/name,version)
        if rehearsal:
            (stage/'TEST-ONLY.json').write_text(json.dumps(trusted),'utf8')
        else:
            windows(args,stage/name)
        sign(stage,key,version=version,channel=args.channel,beta=args.beta,
             sequence=args.sequence,issued=timestamp(),notes=notes,rehearsal=rehearsal)
        verify(stage,trusted,args.channel,rehearsal=rehearsal)
        stage.rename(dest)
    print('Verified local rehearsal' if rehearsal else 'Verified signed candidate',tag,dest)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='op',required=True)
    sub.add_parser('keygen').add_argument('path',type=Path)
    for op in ('rehearse','sign','verify','check-test'):
        p = sub.add_parser(op)
        p.add_argument('--channel',choices=['stable','beta'],required=True)
        if op in ('sign','verify'):
            p.add_argument('--publisher',required=True)
            p.add_argument('--signtool',type=Path,required=True)
        if op in ('rehearse','sign'):
            p.add_argument('--beta',type=int,default=0)
            p.add_argument('--sequence',type=int,required=True)
            p.add_argument('--notes',type=Path,required=True)
            p.add_argument('--output',type=Path,required=True)
            if op=='sign':
                p.add_argument('--key',type=Path,required=True)
                p.add_argument('--timestamp-url',required=True)
                p.add_argument('--cache',type=Path,required=True)
            else:
                p.add_argument('--installer',type=Path,required=True)
        else:
            p.add_argument('folder',type=Path)
            p.add_argument('--floor',type=int,default=0)
    args = cli.parse_args()
    if args.op=='keygen':
        create_key(args.path)
    elif args.op in ('rehearse','sign'):
        prepare(args,args.op=='rehearse')
    else:
        test = args.op=='check-test'
        pins = json.loads((args.folder/'TEST-ONLY.json').read_text()) if test else trust()
        data = verify(args.folder,pins,args.channel,rehearsal=test,floor=args.floor)
        exe = args.folder/data['artifact']
        check_binary(exe,data['version'])
        if not test:
            windows(args,exe)
        print('TEST ONLY' if test else 'Verified release',data['tag'],data['sha256'])


if __name__=='__main__':
    main()
