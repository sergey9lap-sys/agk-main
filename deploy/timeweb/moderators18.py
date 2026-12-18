"""Update moderator profiles and their guest and partner entries, preserving the live RU checkout and other pages."""
from pathlib import Path
import os, shutil, time
SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['moderators18.css', 'assets/mod-belanova.webp', 'assets/mod-timchenko.webp', 'assets/mod-filippov.webp', 'assets/mod-segen.webp', 'assets/mod-chemeneva.webp', 'assets/mod-severina.webp', 'assets/mod-slobodyanyuk.webp', 'assets/mod-baklanova.webp']
ANCHOR = b'<section id="honored-guests"'
START = b'<section id="moderators"'
FILES.extend(['assets/mod-gilmanova.webp', 'assets/mod-brusnitsyna.webp'])
PREVIOUS_CSS = b'<link rel="stylesheet" href="moderators18.css?v=18e">'
CSS = b'<link rel="stylesheet" href="moderators18.css?v=18f">'
STYLE = b'<link rel="stylesheet" href="schedule.css?v=dec19">'


def update_other_profiles(data, block):
    # Keep the partner popover and guest list consistent with moderator cards.
    for slug, previous in [('derkonos', 'Экс CEO федеральной сети салонов Пальчики, операционный директор сети ВайТай, эксперт бьюти-рынка, в том числе по созданию и развитию франчайзинга.'), ('brusnitsyna', 'Эксперт по систематизации малого бизнеса, разработке систем делегирования и выходу собственника из операционки.')]:
        bio = block.split(('class="mod-' + slug + '"').encode(), 1)[1].split(b'</h3><p>', 1)[1].split(b'</p>', 1)[0]
        old = previous.encode()
        if data.count(old) != 1:
            raise ValueError('Check existing guest and partner bios before publishing')
        data = data.replace(old, bio)
    if data.count(b'assets/nadezhda-brusnitsyna.webp') != 1:
        raise ValueError('Check existing partner image before publishing')
    return data.replace(b'assets/nadezhda-brusnitsyna.webp', b'assets/mod-brusnitsyna.webp')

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
        if sha256(previous).hexdigest() != "3a21a56643111f39463e4b22e79b25d531ac6f489d36366201601d57e81ade9c":
            raise ValueError("Moderator content changed since previous release")
        return update_other_profiles(data.replace(previous, block).replace(PREVIOUS_CSS, CSS), block)
    if START in data or CSS in data or data.count(ANCHOR) != 1 or data.count(STYLE) != 1:
        raise ValueError('Check existing sections before publishing')
    return update_other_profiles(data.replace(ANCHOR, block+ANCHOR).replace(STYLE, STYLE+CSS), block)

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
