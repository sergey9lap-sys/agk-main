from pathlib import Path
import hashlib,fcntl,os,shutil,time
root=Path('/var/www/agk-main')
locks=[open('/run/lock/'+n+'.lock','a') for n in ('agk-main-update','agk-moderator-publish')]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
old=(root/'current').resolve(strict=True)
assert old.parent==root/'releases'
expected={'catalog/index.html': '20a845aa0183ece67308144bb93217fdf6a6db3d864445939db54424f7902f6c', 'catalog/style.css': 'e1b9ceef49bddb48c7094d276289d13ba5e3facda671798a450c2a5f104f1677', 'reccurent-preview/index.html': '58edb7723da1aa6f038cff496e03bc2a2798cee2103ab391365500a4304cb86d', 'reccurent-preview/preview.css': 'f15827008a7d3bcff48428b750d98f3e55f3c3639e290c07b2df12ebf8db457a'}

for name,digest in expected.items():
 assert hashlib.sha256((old/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name
src=Path(__file__).resolve().parents[2]
new=old.parent/('lecture-catalog-'+str(time.time_ns()))
shutil.copytree(old,new,symlinks=True,copy_function=os.link)
for name in [*expected,'reccurent-preview/coral.webp']:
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

