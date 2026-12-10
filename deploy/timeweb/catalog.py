from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
for name,digest in {'index.html': '222fc393c050038a90636f8275bb0488d8b066b50f4c3a25f6580fdab77918ec', 'style.css': '19d1f69dc3f279ec62f5c8689e4618a3b640178a5837f0e6fecd29bb852227f7'}.items():
 assert hashlib.sha256((old/'catalog'/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]/'sites/catalog/export'
for n in ['moderator','metodologiya','mentoring','archetype','method-club']:
 assert (old/n/'index.html').is_file(),n
new=old.parent/('catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link,ignore=lambda path,names:['catalog'] if Path(path)==old else [])
shutil.copytree(src,new/'catalog')
link=root/(new.name+'.next')
link.symlink_to(new)
link.replace(root/'current')
print('Published',new,'previous',old)

