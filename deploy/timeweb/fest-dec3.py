"""Overlay the approved changes on the running RU release, preserving unrelated sites."""
from pathlib import Path
import os, re, shutil, time

ROOT = Path(__file__).resolve().parents[2]
COM = ROOT / 'sites/fest-com-static/method-fest'
FEST = Path('method-fest')
WEB = Path('web121126')

def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Unexpected markup: '+old[:60])
    return s.replace(old, new)

def changes(old):
    com = (COM/'index.html').read_text(encoding='utf8')
    files = {}
    def read(p):
        return (old/p).read_bytes().decode()
    def tag(path, cookie, wrapper=''):
        return f'<script src="/{path}/metric-client.js" data-counter="110484880" data-consent="{cookie}"{wrapper}></script>'
    def add(s, script):
        return s if script in s else once(s, '</title>', '</title>'+script)
    def guests(s):
        start = s.index('<ul>',s.index('id="honored-guests"'))
        return s[start:s.index('</ul>',start)]
    s = read(FEST/'index.html')
    forms = re.findall(r'widget/script[?]id=(\d+)',s)
    if forms != ['1686400','1686407','1689731','1690241','1690243']:
        raise ValueError('Unexpected RU widgets')
    for slug in ['salnikova','kuznetsova']:
        card = next(c for c in re.findall(r'<li class="guest-profile">.*?</li>',guests(com),re.S) if 'assets/'+slug+'.webp' in c)
        if 'assets/'+slug+'.webp' not in guests(s):
            s = once(s,guests(s),guests(s)+card)
    if 'class="ticket-book"' not in s:
        item = re.search(r'<li style="list-style:none;[^>]*><span class="ticket-book".*?</li>',com)[0]
        s = once(s,'<li>Книга Александры Горевой‑Куртышевой «Монетка провалилась»</li>',item)
        s = once(s,'<p>Всё из тарифа «Бизнес»</p>','<p>Всё из тарифа «Бизнес», включая книгу «Монетка провалилась»</p>')
    files[FEST/'index.html'] = add(s,tag(FEST,'agk_cookie_consent')).encode()
    for name in ['salnikova','kuznetsova','monetka-cover']:
        asset = Path('assets')/(name+'.webp')
        files[FEST/asset] = (COM/asset).read_bytes()
    for route in [FEST,WEB]:
        files[route/'metric-client.js'] = (COM/'metric-client.js').read_bytes()
    for path,wrapper in [('index.html',''),('registration/index.html',' data-wrapper="1"')]:
        page = WEB/path
        files[page] = add(read(page),tag(WEB,'agk_cookie_consent_web121126',wrapper)).encode()
    return files

def publish(base):
    current = base/'current'
    old = current.resolve(strict=True)
    if not current.is_symlink() or old.parent != base/'releases':
        raise ValueError('Unexpected current release')
    files = changes(old)
    release = old.parent/('festival-dec3-'+str(time.time_ns()))
    shutil.copytree(old,release,symlinks=True,copy_function=os.link)
    for path,data in files.items():
        target = release/path
        if target.resolve() != target:
            raise ValueError('Unexpected symlink '+str(path))
        temp = target.with_name('.new-'+target.name)
        with temp.open('xb') as f:
            f.write(data)
        temp.chmod(0o644)
        temp.replace(target)
    if current.resolve()!=old or any((release/p).read_bytes()!=v for p,v in files.items()):
        raise RuntimeError('Release changed')
    link = base/('current-'+release.name)
    link.symlink_to(release)
    link.replace(current)
    print('Published',release,'previous',old)

if __name__ == '__main__':
    import fcntl
    with open('/run/lock/agk-main-update.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        publish(Path('/var/www/agk-main'))
