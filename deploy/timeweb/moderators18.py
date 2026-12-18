"""Add the moderator list only, preserving the live RU checkout and other pages."""
from pathlib import Path
import os, shutil, time
SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['moderators18.css', 'assets/mod-belanova.webp', 'assets/mod-timchenko.webp', 'assets/mod-filippov.webp', 'assets/mod-segen.webp', 'assets/mod-chemeneva.webp', 'assets/mod-severina.webp', 'assets/mod-slobodyanyuk.webp', 'assets/mod-baklanova.webp']
ANCHOR = b'<section id="honored-guests"'
START = b'<section id="moderators"'
FILES.append('assets/mod-gilmanova.webp')
PREVIOUS_CSS = b'<link rel="stylesheet" href="moderators18.css?v=18b">'
CSS = b'<link rel="stylesheet" href="moderators18.css?v=18c">'
STYLE = b'<link rel="stylesheet" href="schedule.css?v=dec19">'

def patch(data):
    source = (SOURCE / 'index.html').read_bytes()
    block = source[source.index(START):source.index(ANCHOR)]
    if block.count(b'<li ') != 12 or block.count(b'<img ') != 12:
        raise ValueError('Invalid moderator list')
    if data.count(block) == 1 and data.count(CSS) == 1:
        return data
    if data.count(START) == 1 and data.count(ANCHOR) == 1 and data.count(PREVIOUS_CSS) == 1:
        from hashlib import sha256
        previous = data[data.index(START):data.index(ANCHOR)]
        if sha256(previous).hexdigest() != "29a360203d585e4c2d7f92a8c594cfcf08a344f3d0867cc7879b6e28fda45259":
            raise ValueError("Moderator content changed since previous release")
        return data.replace(previous, block).replace(PREVIOUS_CSS, CSS)
    if START in data or CSS in data or data.count(ANCHOR) != 1 or data.count(STYLE) != 1:
        raise ValueError('Check existing sections before publishing')
    return data.replace(ANCHOR, block+ANCHOR).replace(STYLE, STYLE+CSS)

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
