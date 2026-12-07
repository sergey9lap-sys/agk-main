"""Update only festival partner artwork in the current Russian release."""
from pathlib import Path
import fcntl, os, shutil, time

assets = Path(__file__).resolve().parents[2]/'sites/fest-com-static/method-fest/assets'
def restore(html,visit):
    def insert(marker,part,after=False):
        nonlocal html
        if part in html:return
        if html.count(marker)!=1:raise ValueError(marker)
        html=html.replace(marker,marker+part if after else part+marker)
    insert('<title>','<link rel="stylesheet" href="splat.css">')
    insert('<div class="grid six logos">','<div><img src="assets/splat-logo.svg" alt="SPLAT"></div>',True)
    insert('<li>VIP-посадка в зале</li>','<li>Одна индивидуальная онлайн-консультация с Александрой Горевой-Куртышевой до 30 минут</li><li><a class="trip" href="#visits">Бизнес-экскурсия в SPLAT</a> 18 декабря для первых 30 участников тарифа «Премиум»</li>')
    insert('<section id="history"',visit)
    return html

def publish(base, wordmark=False, partner=False,splat=False,grid=False):
    current = base/'current'
    old = current.resolve(strict=True)
    if not current.is_symlink() or old.parent != base/'releases':
        raise ValueError('Unexpected release root')
    original = old/'method-fest/index.html'
    html = original.read_bytes().decode()
    if grid:
        html=html.replace('partner-cells.css?v=2','partner-cells.css?v=3')
        if html.count('partner-cells.css?v=3')!=1: raise ValueError('Check stylesheet')
        paths=['partner-cells.css']
    elif splat:
        source=(assets.parent/'index.html').read_text()
        i=source.index('<section id="visits"')
        html=restore(html,source[i:source.index('</section>',i)+10])
        paths=['splat.css','assets/splat-logo.svg','assets/accent-key.webp']
    elif partner:
        source=(assets.parent/'index.html').read_text()
        anchor='<p class="partner-invite">'
        start='<article class="fest-nb">'
        card=source[source.index(start):source.index(anchor)]
        tag='<link rel="stylesheet" href="partner-nb.css">'
        end='</head>' if '</head>' in html else '<body>'
        if html.count(anchor)!=1 or end not in html: raise ValueError('Check partners')
        if start not in html: html=html.replace(anchor,card+anchor)
        if tag not in html: html=html.replace(end,tag+end,1)
        paths=['assets/nadezhda-brusnitsyna.webp','partner-nb.css']
    elif wordmark:
        before = 'assets/mf25-horizontal-light.webp'
        after = 'assets/mf25-horizontal-clean.svg'
        if html.count(before) + html.count(after) != 9:
            raise ValueError('Review changed festival logo references')
        html = html.replace(before, after)
        marker = '</head>' if '</head>' in html else '<body>'
        if html.count(marker) != 1:
            raise ValueError('Unexpected festival page')
        import re
        html = re.sub(r'<link rel="stylesheet" href="wordmark[.]css[?]v=[0-9]+">', '', html)
        html = html.replace(marker, '<link rel="stylesheet" href="wordmark.css?v=1">'+marker, 1)
        paths = [after, 'wordmark.css']
    else:
        source = (assets.parent/'index.html').read_text()
        start = '<div class="grid six logos">'
        end = '<p class="partner-invite">'
        def grid(page):
            if page.count(start) != 1 or page.count(end) != 1:
                raise ValueError('Unexpected partner markup')
            a = page.index(start, page.index('id="partners"'))
            return page[a:page.index(end, a)]
        new = grid(source)
        old_grid = grid(html)
        extra = '<div><img src="assets/palchiki.svg" alt="РџР°Р»СЊС‡РёРєРё" loading="lazy"></div>'
        if new.count('<img ') != 8 or extra not in new or old_grid not in (new, new.replace(extra, '')):
            raise ValueError('Partner list changed, review before publishing')
        html = html.replace(old_grid, new).replace('partner-cells.css?v=1','partner-cells.css?v=2')
        style = '<link rel="stylesheet" href="partner-cells.css?v=2">'
        if style not in html:
            # The optimized RU page omits the optional closing head tag.
            marker = '</head>' if '</head>' in html else '<body>'
            if html.count(marker) != 1 or html.index(marker) > html.index('id="partners"'):
                raise ValueError('Unexpected festival page')
            html = html.replace(marker, style+'\n'+marker, 1)
        paths = ['assets/palchiki.svg', 'partner-cells.css']
    release = old.parent/('festival-logos-'+str(time.time_ns()))
    shutil.copytree(old,release,symlinks=True,copy_function=os.link)
    site = release/'method-fest'
    files = {site/name:(assets.parent/name).read_bytes() for name in paths}
    files[site/'index.html'] = html.encode()

    for dest, data in files.items():
        if dest.resolve()!=dest:
            raise ValueError('Unexpected link '+str(dest))
        temp=dest.with_name('.new-'+dest.name)
        with temp.open('xb') as f:
            f.write(data)
        temp.chmod(0o644)
        temp.replace(dest)
    if current.resolve()!=old or any(p.read_bytes()!=data for p,data in files.items()):
        raise RuntimeError('Release verification failed')
    link=base/('current-'+release.name)
    link.symlink_to(release)
    link.replace(current)
    print('Published',release,'previous',old)

if __name__=='__main__':
    with open('/run/lock/agk-main-update.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument('--wordmark', action='store_true')
        parser.add_argument('--partner',action='store_true')
        parser.add_argument("--splat",action="store_true")
        parser.add_argument('--grid',action='store_true')
        args=parser.parse_args()
        publish(Path('/var/www/agk-main'),args.wordmark,args.partner,args.splat,args.grid)
