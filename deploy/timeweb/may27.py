"""Publish only the May landing page, retaining all existing Timeweb routes."""
import fcntl
from hashlib import sha256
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
if old.parent != root / 'releases' or not current.is_symlink():
    raise RuntimeError('Unexpected release')
# Preserve existing assets and refuse to overwrite concurrent edits.
previous = {
    "style.css": "631f8635ff1735e41a91a7da19d81012752b509d80f8cefdee668a01c0594bc8",
    "mobile.css": "b0de01706e329e097e47cbd4912f885f299c37cdacc010d12ea3ba3c76627276",
    "index.html": "d62570cb6169b8c4212527d7d15b1e6c31ca820cc73355098f8a0bef61b06191",
    "booking.js": "4d2d43edac6c7e73e3d3ffe2af928475eb56c90d3d240c05329336f07fe8c68b"
}
target = old / slug
if target.resolve(strict=True) != target:
    raise RuntimeError('Unexpected landing location')
for name, digest in previous.items():
    path = target / name
    if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Unexpected live version: ' + name)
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
for name in previous:
    path = new / slug / name
    tmp = path.with_suffix('.next')
    with tmp.open('xb') as out:
        out.write((src / name).read_bytes())
    tmp.chmod(0o644)
    tmp.replace(path)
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
