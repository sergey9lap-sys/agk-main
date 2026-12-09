from pathlib import Path
import fcntl,os,shutil,hashlib,time
p=Path(__file__).resolve().parent
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases' and not (old/'reccurent').exists()
for n in ['moderator','mf_invite']:
 assert hashlib.sha256((old/n/'index.html').read_text().encode()).hexdigest()==(p/n/'previous.sha').read_text().strip(),n
new=old.parent/('dec09-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
shutil.copytree(p.parents[2]/'sites/reccurent/export',new/'reccurent')
for n in ['moderator','mf_invite']:
 for src in (p/n).iterdir():
  if src.suffix=='.sha':continue
  dest=new/n/src.name
  tmp=dest.with_suffix('.dec09')
  data=src.read_bytes()
  if src.suffix=='.ics':data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
  with tmp.open('xb') as f:f.write(data)
  tmp.chmod(0o644)
  tmp.replace(dest)
link=root/(new.name+'.next')
link.symlink_to(new)
link.replace(root/'current')
print('Published',new,'previous',old)
