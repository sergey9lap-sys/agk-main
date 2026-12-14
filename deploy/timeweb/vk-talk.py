"""Apply just the approved speaker title to the current RU release."""
import os
import shutil
import time
from pathlib import Path
from urllib.request import urlopen

name = '<h3>Евгения Виноградова</h3>'.encode()
old_label = '<p>Тема на согласовании.</p>'.encode()
new_label = '<p>Тема: «Академия VK Рекламы: обучение как часть продукта»</p>'.encode()


def patch(data):
    if data.count(name) != 1:
        raise ValueError('Unexpected speaker count')
    start = data.index(name)
    end = data.index(b'</article>', start)
    card = data[start:end]
    if card.count(new_label) == 1 and old_label not in card:
        return data
    if card.count(old_label) != 1 or new_label in card:
        raise ValueError('Unexpected talk title')
    return data[:start] + card.replace(old_label, new_label) + data[end:]


def publish():
    import fcntl
    lock = open('/run/lock/agk-main-update.lock', 'a')
    fcntl.flock(lock, fcntl.LOCK_EX)
    root = Path('/var/www/agk-main')
    old = (root / 'current').resolve(strict=True)
    page = Path('method-fest/index.html')
    if old.parent != root / 'releases' or (old / page).resolve() != old / page:
        raise ValueError('Unexpected release path')
    data = (old / page).read_bytes()
    updated = patch(data)
    if updated == data:
        print('VK already current')
        return
    new = old.parent / ('vk-talk-' + str(time.time_ns()))
    shutil.copytree(old, new, symlinks=True, copy_function=os.link)
    tmp = (new / page).with_suffix('.next')
    with tmp.open('xb') as out:
        out.write(updated)
    tmp.chmod(0o644)
    tmp.replace(new / page)
    link = root / (new.name + '.next')
    if (root / 'current').resolve() != old:
        raise RuntimeError('Release changed')
    link.symlink_to(new)
    link.replace(root / 'current')
    try:
        with urlopen('https://agk-edu.ru/method-fest/?v=' + new.name, timeout=20) as response:
            if response.read() != updated:
                raise RuntimeError('Public page differs')
    except Exception:
        if (root / 'current').resolve() == new:
            link.symlink_to(old)
            link.replace(root / 'current')
        raise
    print('VK OK', new.name, 'previous', old.name)


if __name__ == '__main__':
    publish()
