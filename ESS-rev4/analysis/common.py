"""Shared input resolution for revision 4 (kit layout and deposit layout).

Logical inputs are named by their path inside the deposit candidate (v1 and v2 use the same names).
- Deposit layout: set ESS_INPUTS to the extracted deposit root; names resolve directly.
- Kit layout (default): names resolve under /Users/leo/Aurora_Prepublication via KIT_MAP.
Every input is SHA-256 pinned; a mismatch stops the run.
Outputs go under ESS_OUT (default: the revision-4 root that contains this analysis/ folder).
"""
import hashlib, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('ESS_OUT', ROOT)).resolve()
PINS = {
    'runs/AUR-028-review-package.zip': '1f9378699dd34d0036001e80b7ee2ec0fa2b5e9641d1547b006d7299445a2178',
    'AUR-042b/manifest.jsonl': 'fe9f62338fbf2212e6f4af51975eb571b143583541eefe40c420a70dd8791dca',
    'AUR-042b/full_panel.csv': '5256f1b73d0288ce0aea8adb3566a9b54c6ae4193dafb591af48e55aefc23eba',
    'AUR-042b/aur042b-weather-ranges.tar': 'e44d00058d407af45fe9d40af30e256e48f2dac07103b3450827592c3d467f81',
}
KIT_MAP = {'runs/AUR-028-review-package.zip': 'AUR-045/deposit/runs/AUR-028-review-package.zip'}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def inp(name):
    base = os.environ.get('ESS_INPUTS')
    p = Path(base) / name if base else ROOT.parent / KIT_MAP.get(name, name)
    got = sha256(p)
    if got != PINS[name]:
        raise SystemExit(f'input hash mismatch: {name} {got}')
    return p


def out(rel):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
