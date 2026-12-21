"""Use previously installed local manufacturer assets only when recognized."""
from functools import lru_cache
from hashlib import sha256
import json
import storage
import app_version

KNOWN={
    "ARGO.svg": "795a5d6291137090a6c8da52b3b55b89161c7135893709886b3a4fda9eca61b3",
    "Aegis.svg": "fbf8cef3a654d10c7237b32aba8024f701531cb0db4dfb0911666a00a6d9e868",
    "Anvil.svg": "0b390e80b15f15557eb2e018a1cb485656cdf3d276dbd61b43853db003315d3f",
    "Aopoa.svg": "5f624c3522953b6df691e2f435ab521908e231344bbe91b9f4c505addfc40e5e",
    "Banu.svg": "a85661a490c4f5bff330e26fe8651a468f9a58b03ace3ba445bed20f46559538",
    "CNOU.svg": "7448dcaa55682567ef3f2015283c8d705d251643a8278de7218d8a21a1c1cc68",
    "Crusader.svg": "8dc20ac860c0f57ef13814ec95b5c8153c9326486a85cc42d871530583873827",
    "Drake.svg": "bded7925aa5beeaa7cdd1b4a4f3a7b80f811ba28c92e8407578e6f4aaf48cc4d",
    "Esperia.svg": "8fd665dd370ae45ec07bb823228eaf4a242434f8c18272c25942006d85958bf6",
    "Gatac.svg": "7e49c2c84d20928b86c4e0c0fb542cff7a8ea2d7f9c0d36ae63537d838eca98d",
    "Greycat.svg": "2a4862c694f094fbe74f7ff2d2d71f4066d97e24f700d681992143d5e414f72a",
    "Kruger.webp": "5848029f0aa125e7f59444e8da9f4951d2b7de229c07de26f2c8b3db1964ce1e",
    "MISC.svg": "9524e9288a0e8f598e5fa3485b2a89cab6dffcd0c4313eeee0d8a17a935ac358",
    "Mirai.svg": "126872182736d8beccaa2d1bdf10184e43c30713d1f457b47a8748bde2bfd28a",
    "Origin.svg": "2d59fb7281e1867a23512135604e53c0d5006ad285bc62a8d48d2d56660c8d60",
    "RSI.svg": "e99e7c32d8752a223b87c5815c0913c742ec63c636de2d5d85f6f2daa7ea452f",
    "Tumbril.svg": "0a0f3295eacf442f3c2ef3f59d07843d9541eba788e8a9ee184f854ff88382cf"
}

@lru_cache(maxsize=32)
def logo(name):
    if name not in KNOWN:return None
    folders=[storage.DATA,storage.ROOT]
    if storage.INSTALLED:
        folders.extend(storage.ROOT.parent/v for v in ('3.14.0','3.13.0'))
    for folder in folders:
        p=folder/'logos'/name
        try:
            if p.is_symlink() or not p.is_file() or p.stat().st_size>2000000:continue
            blob=p.read_bytes()
            if sha256(blob).hexdigest()==KNOWN[name]:return blob
        except OSError:continue
    return None

@lru_cache(maxsize=1)
def panel():
    names=[name for name in KNOWN if logo(name)]
    return app_version.render(storage.ROOT/'panel.html').decode('utf8').replace('/*LOCAL_MARKS*/[]',json.dumps(names))
