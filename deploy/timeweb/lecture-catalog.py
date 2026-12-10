from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
expected={"reccurent-preview/index.html":"e2cc24a0cdcf56e889a8b84fc2c76a9f667eedf83a681c9f90035c946c4dd141","reccurent-preview/preview.css":"0043e27986ce9aaab7646e506bfc822b48613e8caa9d6b97b7339dbc339db507"}

for name,digest in expected.items():
 assert hashlib.sha256((old/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]
new=old.parent/('lecture-catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
for name in [*expected,*(f"reccurent-preview/life{i}.webp" for i in range(1,5))]:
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

