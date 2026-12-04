"""Update only festival partner artwork in the current Russian release."""
from pathlib import Path
import fcntl, os, shutil, time

assets = Path(__file__).resolve().parents[2]/'sites/fest-com-static/method-fest/assets'
logos = {
    'sasha-partner-logo-0.png': 'shock-milk.svg',
    'sasha-partner-logo-4.png': 'sber-brand.png',
    'sasha-partner-logo-5.png': 'franklincovey-light.svg',
    'vk-color.svg': 'vk-brand.svg',
    'sasha-partner-logo-3.png': 'wai-thai-official.svg',
}

def publish(base):
    current = base/'current'
    old = current.resolve(strict=True)
    if not current.is_symlink() or old.parent != base/'releases':
        raise ValueError('Unexpected release root')
    original = old/'method-fest/index.html'
    html = original.read_bytes().decode()
    for before, after in logos.items():
        if 'assets/'+before not in html and 'assets/'+after not in html:
            raise ValueError('Missing logo '+before)
        html = html.replace('assets/'+before,'assets/'+after)
    style = '<link rel="stylesheet" href="partner-cells.css?v=1">'
    if style not in html:
        if html.count('</head>') != 1 or 'id="partners"' not in html:
            raise ValueError('Unexpected festival page')
        html = html.replace('</head>',style+'\n</head>')
    release = old.parent/('festival-logos-'+str(time.time_ns()))
    shutil.copytree(old,release,symlinks=True,copy_function=os.link)
    site = release/'method-fest'
    files = {site/'assets'/name:(assets/name).read_bytes() for name in logos.values()}
    files[site/'index.html'] = html.encode()
    files[site/'partner-cells.css'] = (assets.parent/'partner-cells.css').read_bytes()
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
        publish(Path('/var/www/agk-main'))
