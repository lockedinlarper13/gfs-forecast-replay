"""Exact package membership and SHA-256 against SHA256SUMS; standard library only."""
import hashlib, re, stat, sys
from pathlib import Path, PurePosixPath


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def manifest(path):
    data = {}
    for line in path.read_text().splitlines():
        h, name = line.split('  ', 1)
        n = PurePosixPath(name)
        if not re.fullmatch('[0-9a-f]{64}', h) or n.is_absolute() or '..' in n.parts or n.as_posix() != name or name in data or name == 'SHA256SUMS':
            raise ValueError('invalid manifest row: ' + line)
        data[name] = h
    return data


def verify(root):
    pins = manifest(root / 'SHA256SUMS')
    expected = set(pins) | {'SHA256SUMS'}
    dirs = {p.as_posix() for n in expected for p in PurePosixPath(n).parents}
    seen, size, stack = set(), 0, [root]
    while stack:
        for p in stack.pop().iterdir():
            n = p.relative_to(root).as_posix(); info = p.lstat()
            if stat.S_ISDIR(info.st_mode) and n in dirs:
                stack.append(p)
            elif stat.S_ISREG(info.st_mode) and n in expected and info.st_nlink == 1:
                seen.add(n); size += info.st_size
            else:
                raise ValueError('unexpected member: ' + n)
    if expected != seen:
        raise ValueError('missing members: ' + ', '.join(sorted(expected - seen)))
    if not 0 < size < 1_000_000_000:
        raise ValueError(f'payload cap: {size}')
    for n, h in pins.items():
        if sha(root / n) != h:
            raise ValueError('SHA-256 mismatch: ' + n)
    print(f'PASS exact package membership and SHA-256: {len(seen)} files; {size} bytes', flush=True)
    return pins


if __name__ == '__main__':
    try:
        verify(Path(sys.argv[1]))
    except (ValueError, OSError) as e:
        sys.exit('Package integrity failure: ' + str(e))
