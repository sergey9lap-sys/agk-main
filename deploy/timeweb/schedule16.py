"""Install only the shared timetable on the existing RU festival page."""
from pathlib import Path
import os, shutil, time

SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['schedule.css']
STYLE = b'<link rel="stylesheet" href="partners16.css?v=5sens">'
EXTRA = b'<link rel="stylesheet" href="schedule.css?v=dec19">'
MARK = b'<div class="agenda">'
START = b'<div id="schedule"'

def patch(data):
    src = (SOURCE / 'index.html').read_bytes()
    if src.count(START) != 1 or src.count(MARK) != 1 or data.count(MARK) != 1 or data.count(STYLE) != 1:
        raise ValueError('Check the program section before updating')
    schedule = src[src.index(START):src.index(MARK)]
    if schedule.count(b'<li>') != 11 or schedule.count(b'<time ') != 22:
        raise ValueError('Check program length')
    if START in data or EXTRA in data:
        if data.count(schedule) == 1 and data.count(EXTRA) == 1:
            return data
        raise ValueError('An alternative schedule is already present')
    return data.replace(STYLE, STYLE + EXTRA, 1).replace(MARK, schedule + MARK, 1)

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
        print('Schedule already current')
        return
    new = old.parent / ('schedule16-' + str(time.time_ns()))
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
        with urlopen('https://agk-edu.ru/method-fest/schedule.css?v=dec19', timeout=25) as response:
            if response.read() != files['schedule.css']:
                raise RuntimeError('Published styles differ')
    except Exception:
        if current.resolve() == new:
            link.symlink_to(old)
            link.replace(current)
        raise
    print('SCHEDULE_OK', new.name, 'previous', old.name)

if __name__ == '__main__':
    publish()
