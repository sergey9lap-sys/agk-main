"""Update the shared partners section only. Keep RU widgets and the previous release."""
from hashlib import sha256
from pathlib import Path
import os, shutil, time

SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['partners16.css', 'assets/5sens-milk.png', 'assets/hotz_black.svg', 'assets/partner-simonova.webp',
         'assets/partner-kuznetsova.webp']
BEFORE = '7d348c143773f57ed179d806424a1e366b2d2070f3f93cf6a3d18313b65b68c9'
STYLE = b'<link rel="stylesheet" href="partners16.css">'
EXTRA = b'<link rel="stylesheet" href="partners16.css?v=5sens">'

def block(data):
    start = data.index(b'<div class="grid six logos')
    return data[start:data.index(b'<p class="partner-invite"', start)]

def patch(data):
    old = block(data)
    updated = block((SOURCE / 'index.html').read_bytes())
    if old == updated and data.count(EXTRA) == 1:
        return data
    if sha256(old).hexdigest() != BEFORE or data.count(STYLE) != 1 or EXTRA in data:
        raise ValueError('Check RU partners before updating')
    if updated.count(b'<div>') != 14 or updated.count(b'<aside ') != 5:
        raise ValueError('Unexpected number of partner cells')
    return data.replace(old, updated, 1).replace(STYLE, EXTRA)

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
        print('Partners already current')
        return
    new = old.parent / ('partners16-' + str(time.time_ns()))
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
    print('PARTNERS_OK', new.name, 'previous', old.name)

if __name__ == '__main__':
    publish()
