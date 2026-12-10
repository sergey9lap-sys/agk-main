from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
expected={"reccurent-preview/index.html":"f76759795315f383b207efabc278ff1cd672db5b75db774bac9126079a74eb44","reccurent-preview/preview.css":"eadac3664dd052fe299459760ed7a758413bf413f9465695c2f4863b790e9def","reccurent-preview/autoweb-clock.js":"34de6ee632082c6429a010f1ee87e529a86fbbbef2369825206a10a9e6e0fc59"}

for name,digest in expected.items():
 assert hashlib.sha256((old/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]
new=old.parent/('lecture-catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
for name in [*expected,'reccurent-preview/portrait.webp']:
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

