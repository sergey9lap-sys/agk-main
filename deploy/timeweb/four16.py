"""Remove the cancelled speaker and recording, keeping the rest of the RU release intact."""
from pathlib import Path
import os, shutil, time

CARD = '<article class="speaker"><img loading="lazy" decoding="async" width="277" height="277" src="assets/david-mr-covey.webp" alt="Дэвид М. Р. Кови"><div><h3>Дэвид М. Р. Кови</h3><div class="speaker-marks" aria-hidden="true"><img alt="" src="assets/franklincovey-light.svg"></div><p>FranklinCovey Group · лекция в записи</p><p>Тема на согласовании.</p></div></article>'
RECORDING = '<li>Лекция FranklinCovey Group в записи. Предварительно — Дэвид М. Р. Кови</li>'
GRID = '<style>@media(min-width:901px){#speakers .grid.four{grid-template-columns:repeat(4,minmax(0,1fr))}}</style>'


def patch(data):
    text = data.decode('utf-8')
    if GRID not in text:
        if any(text.count(x) != 1 for x in (CARD, RECORDING, '<link rel="stylesheet" href="partners16.css?v=5sens">')):
            raise ValueError('Unexpected headliner or recording markup')
        text = text.replace(CARD, '').replace(RECORDING, '').replace('<link rel="stylesheet" href="partners16.css?v=5sens">', GRID + '<link rel="stylesheet" href="partners16.css?v=5sens">')
    speakers = text.split('id="speakers"', 1)[1].split('</section>', 1)[0]
    if (speakers.count('<article class="speaker">') != 4 or
            any(speakers.count(name) != 1 for name in ('<h3>Александра', '<h3>Анастасия', '<h3>Наталья', '<h3>Евгения')) or
            any(x in text for x in ('Дэвид', 'david-mr', 'Лекция FranklinCovey'))):
        raise ValueError('Unexpected speaker list')
    return text.encode('utf-8')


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
    files = {'index.html': html}
    if all((folder / f).is_file() and (folder / f).read_bytes() == data for f,data in files.items()):
        print('Headliners already current')
        return
    new = old.parent / ('four16-' + str(time.time_ns()))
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
    print('FOUR_OK', new.name, 'previous', old.name)

if __name__ == '__main__':
    publish()
