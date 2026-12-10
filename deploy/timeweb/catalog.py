from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
for name,digest in {'index.html': '6a0009d183158c7bc1b17c9b7dc912e5e0bd539f7cf496d3c1f2205415423c8b', 'style.css': 'bc8c4f31fcfa4da5746c47a80e4d32c94159d32bd591f98156bb65a79e437449', 'choose.js': '3d728460c1214e6b0bbc44e822377139c8c1523b2c85e35e68fd6ce4d1aef91a'}.items():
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

