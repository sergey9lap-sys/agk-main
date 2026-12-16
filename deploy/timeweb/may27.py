"""Publish only the May landing page, retaining all existing Timeweb routes."""
import fcntl
import os
import shutil
import time
from pathlib import Path
from urllib.request import urlopen

slug = 'mf_may2027'
src = Path(__file__).resolve().parents[2] / 'sites' / slug / 'export'
root = Path('/var/www/agk-main')
current = root / 'current'
locks = [open('/run/lock/' + name + '.lock', 'a') for name in ('agk-main-update', 'agk-moderator-publish')]
for lock in locks:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
old = current.resolve(strict=True)
if old.parent != root / 'releases' or not current.is_symlink() or os.path.lexists(old / slug):
    raise RuntimeError('Unexpected release or May route already exists')
files = []
for path in src.rglob('*'):
    if path.is_symlink() or not (path.is_file() or path.is_dir()):
        raise RuntimeError(path)
    if path.is_file():
        files.append(path.relative_to(src))
if len(files) != 20 or (src / 'index.html').read_bytes().count(b'data-plan=') != 3:
    raise RuntimeError('Incomplete landing page')
new = old.parent / ('may27-' + str(time.time_ns()))
shutil.copytree(old, new, symlinks=True, copy_function=os.link)
shutil.copytree(src, new / slug)
for path in [new / slug, *(new / slug).rglob('*')]:
    path.chmod(0o755 if path.is_dir() else 0o644)
link = root / (new.name + '.next')
if current.resolve() != old:
    raise RuntimeError('Release changed')
link.symlink_to(new)
link.replace(current)
try:
    for name in ('index.html', 'style.css', 'mobile.css', 'booking.js', 'assets/david.webp'):
        suffix = '' if name == 'index.html' else name
        with urlopen('https://agk-edu.ru/' + slug + '/' + suffix + '?check=' + new.name, timeout=15) as reply:
            if reply.read() != (src / name).read_bytes():
                raise RuntimeError(name)
except BaseException:
    if current.resolve() == new:
        link.symlink_to(old)
        link.replace(current)
    raise
print('MAY_OK', new.name, 'previous', old.name)
