"""Update the shared partners section only. Keep RU widgets and the previous release."""
from hashlib import sha256
from pathlib import Path
import os, shutil, time

SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['assets/tvoibestassistbot.webp', 'partners16.css']
CSS_BEFORE = '88043dea0304fecb314e4e38af3c31d56b479369db539908e4f9ee5d94c65d23'
BEFORE = '82e8db43013e5d29ed0bbfb47a569b73643064426ec98f67b4172e63a8dd1354'
STYLE = b'<link rel="stylesheet" href="partners16.css?v=bouquet17">'
EXTRA = b'<link rel="stylesheet" href="partners16.css?v=assistant18">'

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
    if updated.count(b'<div>') != 16 or updated.count(b'<aside ') != 7:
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
    if old.parent != root / 'releases' or folder.is_symlink() or (folder / 'assets').resolve() != folder / 'assets':
        raise ValueError('Unexpected release path')
    original = (folder / 'index.html').read_bytes()
    html = patch(original)
    files = {f: (SOURCE / f).read_bytes() for f in FILES}
    files['index.html'] = html
    main = Path('/var/www/agkedu-stage-2237948/method-fest')
    if (main / 'assets').resolve(strict=True) != main / 'assets':
        raise ValueError('Unexpected main site path')
    if all((p / f).is_file() and (p / f).read_bytes() == data for f,data in files.items() for p in (folder,main)):
        print('Partners already current')
        return
    for p in (folder, main):
        if (p / 'index.html').read_bytes() != original or sha256((p / 'partners16.css').read_bytes()).hexdigest() != CSS_BEFORE or (p / FILES[0]).exists():
            raise ValueError('Review changes on ' + str(p))
    new = old.parent / ('assistant18-' + str(time.time_ns()))
    backup = Path('/var/backups/agk-main') / new.name
    backup.mkdir(mode=0o700)
    for name in ('partners16.css', 'index.html'):
        shutil.copy2(main / name, backup / name)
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
    changed = []
    try:
        for name, data in files.items():
            target = main / name
            tmp = target.with_suffix('.' + new.name)
            with tmp.open('xb') as out:
                out.write(data)
            tmp.chmod(0o644)
            tmp.replace(target)
            changed.append(name)
        link.symlink_to(new)
        link.replace(current)
        for host in ('agkedu.ru','agk-edu.ru'):
            for name, data in files.items():
                path = '' if name == 'index.html' else name
                with urlopen('https://' + host + '/method-fest/' + path + '?v=' + new.name, timeout=15) as response:
                    if response.read() != data:
                        raise RuntimeError('Public file differs on ' + host + '/' + name)
    except Exception:
        if current.resolve() == new:
            link.symlink_to(old)
            link.replace(current)
        for name in reversed(changed):
            target = main / name
            if target.read_bytes() != files[name]:
                continue
            if name == FILES[0]:
                target.unlink()
            else:
                tmp = target.with_suffix('.' + new.name)
                shutil.copy2(backup / name, tmp)
                tmp.replace(target)
        raise
    print('PARTNERS_OK', new.name, 'previous', old.name)

if __name__ == '__main__':
    publish()
