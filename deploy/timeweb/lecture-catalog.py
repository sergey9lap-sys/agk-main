from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
expected={"reccurent-preview/index.html":"3569b297963784b53280a4450891ac0feef3bcb96cb07c81cd9245ba680be8e4","reccurent-preview/preview.css":"27559b7eed0b2901ae3c3a0f4aefa62a907d6e4f699b58a860c0c305e32be4dc"}

for name,digest in expected.items():
 assert hashlib.sha256((old/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]
new=old.parent/('lecture-catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
for name in [*expected,*["reccurent-preview/details.js","reccurent-preview/module1.webp","reccurent-preview/module2.webp","reccurent-preview/module3.webp","reccurent-preview/module4.webp","reccurent-preview/module5.webp","reccurent-preview/module6.webp","reccurent-preview/orbits.svg","reccurent-preview/paper.svg","reccurent-preview/role1.webp","reccurent-preview/role2.webp","reccurent-preview/role3.webp","reccurent-preview/role4.webp"]]:
 target,file=name.split('/')
 source='sites/catalog/export' if target=='catalog' else 'sites/reccurent/preview'
 tmp=(new/name).with_suffix('.incoming')
 shutil.copyfile(src/source/file,tmp)
 tmp.chmod(0o644)
 tmp.replace(new/name)
link=root/(new.name+'.next')
link.symlink_to(new)
link.replace(root/'current')
print('Published',new,'previous',old)

