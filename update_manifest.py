"""Offline Vector Live release format. No network, Git or installer execution."""
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def key_id(key):
    return sha256(key.public_bytes_raw()).hexdigest()


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def identity(version, channel, beta):
    require(isinstance(version,str) and re.fullmatch(r'[0-9]{1,5}(?:\.[0-9]{1,5}){2}',version)
            and all(str(int(x)) == x and int(x) <= 65535 for x in version.split('.')),
            'Invalid Windows version')
    require(type(beta) is int and ((channel == 'stable' and beta == 0) or
            (channel == 'beta' and 1 <= beta <= 999999)), 'Invalid channel or beta number')
    label = version if not beta else f'{version}-beta.{beta}'
    return 'v'+label, f'VectorLiveSetup-{label}-x64.exe'


def timestamp():
    return int(datetime.now(timezone.utc).timestamp())


def details(size, checksum, notes, version, channel, beta, sequence, issued, key, rehearsal):
    tag, name = identity(version, channel, beta)
    require(type(sequence) is int and 0 < sequence < 2**53, 'Invalid sequence')
    require(type(issued) is int and issued > 0, 'Invalid issuance time')
    require(isinstance(notes,str) and notes.strip() and len(notes.encode()) <= 16384,
            'Release notes must contain 1 to 16384 UTF-8 bytes')
    require(type(size) is int and 0 < size <= 2**31 and isinstance(checksum,str)
            and re.fullmatch('[0-9a-f]{64}',checksum), 'Invalid installer details')
    return dict(schema=1, repository='Kaden-Birch/Vector-Live', platform='windows-x64',
                purpose='rehearsal' if rehearsal else 'release', key_id=key_id(key),
                channel=channel, version=version, beta=beta, sequence=sequence, tag=tag,
                issued=issued, expires=issued+90*86400, notes=notes,
                artifact=name, size=size, sha256=checksum)


def authenticated(raw, signature, trusted, channel, *, rehearsal=False, floor=0, now=None):
    require(channel in ('stable','beta') and len(raw)<=131072 and len(signature)==64,
            'Invalid metadata')
    data = json.loads(raw)
    require(isinstance(data,dict) and isinstance(data.get('key_id'),str),'Invalid manifest')
    public = trusted[channel].get(data['key_id'])
    require(public is not None, 'Untrusted key')
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public))
    key.verify(signature, raw)
    require(type(data.get('sequence')) is int and data['sequence'] > floor,
            'Release is not newer than the accepted sequence')
    now = timestamp() if now is None else now
    require(type(data.get('issued')) is int and data['issued'] <= now+300
            and now < data['issued']+90*86400, 'Expired or future release')
    expected = details(data['size'],data['sha256'],data['notes'],data['version'],channel,data['beta'],
                        data['sequence'],data['issued'],key,rehearsal)
    require(raw == canonical(expected), 'Manifest, channel or installer mismatch')
    return expected


def check_file(installer, data):
    require(installer.name == data['artifact'] and installer.is_file() and not installer.is_symlink()
            and installer.stat().st_size == data['size'] and digest(installer)==data['sha256'],
            'Invalid installer')
