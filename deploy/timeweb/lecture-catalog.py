from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
expected={"catalog/index.html":"bd30c3d6f093b591b0dbe2bad91a942cc6ddc6a4fee5e4721a2c86deb94b2c06","catalog/style.css":"9e753159784b71d58049fa6e32a65379be277f0111ab849d903e61e1c33c1e87","reccurent-preview/index.html":"a99b0f031c9c685b9da8f9215bad572eba2374e17dbded7fb6547513dd9397be","reccurent-preview/preview.css":"d2b56edaa6b598abe1c9e1efcdca67af16350857cf342194bd5f8b3e8dffa36e"}

for name,digest in expected.items():
 assert hashlib.sha256((old/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]
new=old.parent/('lecture-catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
for name in expected:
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

