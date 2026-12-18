"""Refresh both Derkonos profiles from the media kit, preserving the live RU checkout and other pages."""
from pathlib import Path
from hashlib import sha256
import os, re, shutil, time

SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['moderators18.css']
ANCHOR = b'<section id="honored-guests"'
START = b'<section id="moderators"'
CSS = b'<link rel="stylesheet" href="moderators18.css?v=18g">'


def profile_blocks(data):
    # Take just the two profiles, preserving the RU forms and the rest of the page.
    tags = [(b'<li class="mod-derkonos">', b'</li>'),
            ('<span class="guest-name">Антон Дерконос</span>'.encode(), b'</p>')]
    for tag, end in tags:
        if data.count(tag) != 1:
            raise ValueError("Expected exactly one matching profile")
        start = data.index(tag)
        yield data[start:data.index(end, start) + len(end)]


def patch(data):
    source = (SOURCE / 'index.html').read_bytes()
    pairs = list(zip(profile_blocks(data), profile_blocks(source)))
    if all(old == new for old, new in pairs):
        return data
    if sha256(data).hexdigest() not in {'b720246a71ce21b30fc8803bd977697690a1b29c42acd8cf0a542dba91f2a81d', '85fa46bf279b06b8ad92430aa7b9f2b01d2d884bca7658a20be26574bd906f16'}:
        raise ValueError("Landing changed since 18g, review before publishing")
    for old, new in pairs:
        data = data.replace(old, new, 1)
    return data


def publish():
    import fcntl
    from urllib.request import urlopen
    lock = open('/run/lock/agk-main-update.lock', 'a')
    fcntl.flock(lock, fcntl.LOCK_EX)
    root = Path('/var/www/agk-main')
    current = root / 'current'
    old = current.resolve(strict=True)
    folder = old / 'method-fest'
    if old.parent != root / 'releases' or (folder / 'assets').resolve() != folder / 'assets':
        raise ValueError('Unexpected release path')
    original = (folder / 'index.html').read_bytes()
    html = patch(original)
    files = {f: (SOURCE / f).read_bytes() for f in FILES}
    files['index.html'] = html
    if all((folder / f).is_file() and (folder / f).read_bytes() == data for f,data in files.items()):
        print('Moderators already current')
        return
    new = old.parent / ('moderators18-' + str(time.time_ns()))
    shutil.copytree(old, new, symlinks=True, copy_function=os.link)
    for name, data in files.items():
        target = new / 'method-fest' / name
        tmp = target.with_suffix('.next')
        with tmp.open('xb') as out:
            out.write(data)
        tmp.chmod(0o644)
        tmp.replace(target)
    link = root / (new.name + '.next')
    if current.resolve() != old:
        raise RuntimeError('Release changed')
    link.symlink_to(new)
    link.replace(current)
    try:
        with urlopen('https://agk-edu.ru/method-fest/?v=' + new.name, timeout=25) as response:
            if response.read() != html:
                raise RuntimeError('Public page differs')
    except Exception:
        if current.resolve() == new:
            link.symlink_to(old)
            link.replace(current)
        raise
    print('MODERATORS_OK', new.name, 'previous', old.name)

if __name__ == '__main__':
    publish()
