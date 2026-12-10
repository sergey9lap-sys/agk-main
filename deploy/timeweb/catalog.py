from pathlib import Path
import fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases' and (old/'catalog/index.html').read_text().find('src="0.webp"') >= 0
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

