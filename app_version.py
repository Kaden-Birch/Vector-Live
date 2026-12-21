"""Shared release identity. Run directly before compiling Windows resources."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent

def validate(value):
    if not re.fullmatch(r'(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2}', value):
        raise ValueError('Expected major.minor.patch in VERSION.txt')
    if any(int(part) > 65535 for part in value.split('.')):
        raise ValueError('Windows version components must fit in 16 bits')
    return value

VERSION = validate((ROOT/'VERSION.txt').read_text('ascii').strip())
SERIES = VERSION.rsplit('.', 1)[0]
# Keep the original registry names and shortcuts for existing preview installs.
# New installations need distinct IDs even when only the patch number changes.
def rank(label):
    number, sep, beta = label.partition('-beta.')
    validate(number)
    if sep and not re.fullmatch('[1-9][0-9]{0,5}', beta):
        raise ValueError('Invalid beta number')
    return (*map(int,number.split('.')), int(beta) if sep else 1000000)


def startup_entry(label):
    rank(label)
    return {'3.14.0':'VectorLive314','3.15.0':'VectorLive315'}.get(label,'VectorLive-'+label)


# Generated in the isolated build tree only. Public source defaults to stable.
_variant = ROOT/'BUILD_ID.txt'
BUILD_ID = _variant.read_text('ascii').strip() if _variant.exists() else VERSION
if rank(BUILD_ID)[:3] != rank(VERSION)[:3]:
    raise ValueError('Unexpected build identity')
LEGACY = BUILD_ID == '3.15.0'
STARTUP = startup_entry(BUILD_ID)
UNINSTALL = 'VectorLive3150' if LEGACY else STARTUP
LABEL = SERIES if LEGACY else BUILD_ID

def render(path):
    return path.read_bytes().replace(b'__VECTOR_VERSION__', BUILD_ID.encode('ascii'))

def generate(folder):
    numeric = VERSION.replace('.', ',') + ',0'
    (folder/'version.h').write_text(
        f'#define VECTOR_NUMERIC {numeric}\n#define VECTOR_VERSION "{VERSION}"\n', 'ascii')
    (folder/'version.nsh').write_text(
        f'!define VECTOR_BUILD "{BUILD_ID}"\n'
        f'!define VECTOR_VERSION "{VERSION}"\n!define VECTOR_LABEL "{LABEL}"\n'
        f'!define VECTOR_STARTUP "{STARTUP}"\n!define VECTOR_UNINSTALL "{UNINSTALL}"\n', 'ascii')

if __name__ == '__main__':
    generate(ROOT/'windows')
