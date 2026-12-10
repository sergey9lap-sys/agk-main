from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
expected={"reccurent-preview/index.html":"393c9a0668b9309529f570cedd8801e101df4a9c9653509b1d7a12bd9a3637c4","reccurent-preview/preview.css":"12cc12b56eabc1df597df1c3b9b73a52956b8a584ce286d207a938397c241633","reccurent-preview/details.js":"498da1c7f2e5e13dd5de3fb308b3e8754e75626ae6ac0eb88d1ac53910ba4201"}

for name,digest in expected.items():
 assert hashlib.sha256((old/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]
new=old.parent/('lecture-catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
for name in [*expected,*(f"reccurent-preview/drawing{i}.svg" for i in range(1,5))]:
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

