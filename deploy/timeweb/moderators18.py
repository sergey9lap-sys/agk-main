"""Update moderator profiles and terminal punctuation, preserving the live RU checkout and other pages."""
from pathlib import Path
from hashlib import sha256
import os, re, shutil, time

SOURCE = Path(__file__).resolve().parents[2] / 'sites/fest-com-static/method-fest'
FILES = ['moderators18.css']
ANCHOR = b'<section id="honored-guests"'
START = b'<section id="moderators"'
PREVIOUS_CSS = b'<link rel="stylesheet" href="moderators18.css?v=18f">'
CSS = b'<link rel="stylesheet" href="moderators18.css?v=18g">'


def trim_copy(html):
    # Only remove the final period of audited text nodes. Leave links,
    # embedded data, internal punctuation and abbreviations in prose alone.
    parts = re.split(r'(<(?:style|script)\b[^>]*>.*?</(?:style|script)>)', html, flags=re.S)
    for i in range(0, len(parts), 2):
        html_part = re.sub(r'(?<=\d )руб\.(?=</(?:del|strong)>| <span class="fest-fx">)', '₽', parts[i])
        html_part = re.sub(r'(?<=[^>])\.(?=\s*(?:</(?:p|b|li)>|<a href="#venue">))', '', html_part)
        parts[i] = html_part
    return ''.join(parts).replace("напишите в службу заботы.'", "напишите в службу заботы'")


def patch(data):
    source = (SOURCE / 'index.html').read_bytes()
    block = source[source.index(START):source.index(ANCHOR)]
    if block.count(b'<li ') != 12 or block.count(b'<img ') != 12 or block.count(b'class="mod-facts"') != 12:
        raise ValueError('Invalid moderator list')
    if data.count(block) == 1 and data.count(CSS) == 1:
        return data
    if sha256(data).hexdigest() not in {'81ea010f13eeaa6dca211a9828536641eb04937b8eb13140b118e9d62e803b4d', '7830fcf26296abaa840c9e9cea565b092d03881f42bc8b549009c3eca0a484a4'}:
        raise ValueError("Page has changed since 18f, review the live copy before publishing")
    previous = data[data.index(START):data.index(ANCHOR)]
    return trim_copy(data.replace(previous, block).replace(PREVIOUS_CSS, CSS).decode()).encode()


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
