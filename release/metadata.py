from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from update_manifest import (authenticated, canonical, check_file, details, digest,
                             identity, key_id, require, timestamp)


def describe(installer, **fields):
    require(installer.is_file() and not installer.is_symlink(), 'Invalid installer')
    return details(installer.stat().st_size, digest(installer), **fields)


def sign(folder, key, **fields):
    _, name = identity(fields['version'],fields['channel'],fields['beta'])
    data = describe(folder/name, key=key.public_key(), **fields)
    raw = canonical(data)
    signature = key.sign(raw)
    for filename,content in [('manifest.json',raw),('manifest.sig',signature)]:
        with (folder/filename).open('xb') as out:
            out.write(content)
    return data


def verify(folder, trusted, channel, *, rehearsal=False, floor=0, now=None):
    # Trust comes from the caller's pinned channel keys, never from a download.
    require(channel in ('stable','beta'), 'Unknown channel')
    path = folder/'manifest.json'
    require(path.stat().st_size <= 131072 and (folder/'manifest.sig').stat().st_size == 64,
            'Invalid metadata size')
    raw = path.read_bytes()
    data = authenticated(raw, (folder/'manifest.sig').read_bytes(), trusted, channel,
                         rehearsal=rehearsal, floor=floor, now=now)
    check_file(folder/data['artifact'], data)
    return data
