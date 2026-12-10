from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
assert (old/'reccurent/index.html').exists() and not (old/'reccurent-preview').exists()
src=Path(__file__).resolve().parents[2]/'sites/reccurent/preview'
new=old.parent/('lecture-preview-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
shutil.copytree(src,new/'reccurent-preview')
link=root/(new.name+'.next')
link.symlink_to(new)
link.replace(root/'current')
print('Published',new,'previous',old)


