from pathlib import Path
import os,re,time,shutil
root=Path(__file__).resolve().parents[2]
a=root/'sites/fest-com-static/method-fest'
def patch(folder):
 p=folder/'index.html';s=p.read_text(encoding='utf8')
 j=s.index('</ul>',s.index('id="honored-guests"'))
 bio=re.search(r'<h3>Татьяна Маричева</h3><p>(.*?)</p>',s)[1]
 guests=[('Мария Азаренок','azarenok-guest.webp','Стратег по личному бренду для первых лиц бизнеса. Серийный предприниматель. Автор книг-бестселлеров.'),('Татьяна Маричева','archive-4.webp',bio.rstrip('.')+'.')]
 cards=''.join(f'<li class="guest-profile"><img class="guest-photo" src="assets/{img}" alt="{name}" loading="lazy" decoding="async"><span class="guest-name">{name}</span><p class="guest-bio">{desc}</p></li>' for name,img,desc in guests)
 assert s.count('class="guest-profile"')==6 and 'assets/hall10.jpg' in s
 s=(s[:j]+cards+s[j:]).replace('assets/hall10.jpg','assets/ballroom-purple.jpg').replace('Один из залов Sheraton Skypoint Luxe','Большой бальный зал Sheraton Skypoint Luxe').replace('alt="Конференц-зал отеля"','alt="Большой бальный зал с фиолетовой подсветкой"')
 tmp=p.with_suffix('.next');tmp.write_text(s,encoding='utf8');tmp.replace(p)
if __name__=='__main__':
 if os.name=='nt':patch(a)
 else:
  import fcntl
  lock=open('/run/lock/agk-main-update.lock','a');fcntl.flock(lock,fcntl.LOCK_EX)
  b=Path('/var/www/agk-main');old=(b/'current').resolve(strict=True);assert old.parent==b/'releases'
  new=old.parent/('guests10-'+str(time.time_ns()));shutil.copytree(old,new,symlinks=True,copy_function=os.link)
  f=new/'method-fest'
  for n in ['assets/ballroom-purple.jpg','assets/azarenok-guest.webp']:
   assert not (f/n).exists()
   shutil.copyfile(a/n,f/n)
  patch(f);link=b/(new.name+'.next');link.symlink_to(new);link.replace(b/'current');print('Published',new)
