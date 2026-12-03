"""Publish just the book on the standalone RU festival route. Keep the old release."""
import fcntl, hashlib, os, shutil, time, urllib.request
from pathlib import Path

def update(html):
    changes = [
        ('<li>Книга Александры Горевой‑Куртышевой «Монетка провалилась»</li>', ITEM),
        ('<p>Всё из тарифа «Бизнес»</p>', '<p>Всё из тарифа «Бизнес», включая книгу «Монетка провалилась»</p>'),
    ]
    for old, new in changes:
        if html.count(old) != 1 or new in html:
            raise ValueError('Check current ticket markup before publishing')
        html = html.replace(old, new)
    return html

ITEM = '<li style="list-style:none;margin-inline-start:-1em"><span class="ticket-book" style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:12px 0"><a href="assets/monetka-cover.webp" target="_blank" rel="noopener" aria-label="Открыть обложку книги «Монетка провалилась» крупнее"><img src="assets/monetka-cover.webp" width="964" height="1280" loading="lazy" alt="" style="display:block;width:94px;height:auto;border-radius:5px;box-shadow:0 5px 14px #11040a66"></a><span style="flex:1 1 138px;min-width:0;overflow-wrap:anywhere">Книга Александры Горевой‑Куртышевой «Монетка провалилась»</span></span></li>'

def publish(base):
    current = base / 'current'
    old = current.resolve(strict=True)
    if not current.is_symlink() or old.parent != base / 'releases':
        raise ValueError('Unexpected current release')
    route = old / 'method-fest'
    index = route / 'index.html'
    cover = Path('assets/monetka-cover.webp')
    if any(p.is_symlink() for p in (route, index, route/'assets')) or (route/cover).exists():
        raise ValueError('Check festival paths')
    original = index.read_bytes()
    html = update(original.decode()).encode()
    with urllib.request.urlopen('https://www.agkedu.com/method-fest/'+str(cover),timeout=30) as r:
        image = r.read()
    if hashlib.sha256(image).hexdigest() != 'ea9f1565c2971559b57254d78ae117cc81a8a9712fedd6342151ed51ecf8ec03':
        raise ValueError('Unexpected cover')
    release = old.parent / ('fest-book-'+str(time.time_ns()))
    shutil.copytree(old,release,symlinks=True,copy_function=os.link)
    target = release / 'method-fest'
    (target/cover).write_bytes(image)
    (target/cover).chmod(0o644)
    temp = target / '.book-index.tmp'
    with temp.open('xb') as f:
        f.write(html)
    temp.chmod(0o644)
    temp.replace(target/'index.html')
    if current.resolve() != old or index.read_bytes() != original:
        raise RuntimeError('Live site changed')
    link = base / ('current-'+release.name)
    link.symlink_to(release)
    link.replace(current)
    print('Published',release,'previous',old)

if __name__ == '__main__':
    with open('/run/lock/agk-main-update.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        publish(Path('/var/www/agk-main'))
