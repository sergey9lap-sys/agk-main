from pathlib import Path
import re,os,shutil,time
if os.name!='nt':import fcntl
root=Path(__file__).resolve().parents[2]
a=root/'sites/fest-com-static/method-fest'
def edit(s):
 def sub(pattern,value):
  nonlocal s
  s,n=re.subn(pattern,lambda m:value,s,count=1)
  assert n,pattern
 sub('(?=</head>|<body)','<link rel="stylesheet" href="venue10.css">')
 sub('19 декабря</a></div></header>','19 декабря<span class="hours">10:00–18:00 МСК</span></a></div></header>')
 sub('19 декабря(?=</small>|</span>)','19 декабря <span class="when">10:00–18:00 МСК</span>')
 sub('</div><article class="fest-nb">.*?</article>','''<div><button class="nb-mini" type="button" popovertarget="nb-info" aria-label="О Надежде Брусницыной"><img src="assets/nadezhda-brusnitsyna.webp" alt="" loading="lazy"><span>Надежда<br>Брусницына</span></button></div></div><aside popover id="nb-info"><b>Надежда Брусницына</b><p>Эксперт по систематизации малого бизнеса, разработке систем делегирования и выходу собственника из операционки.</p><button type="button" popovertarget="nb-info" popovertargetaction="hide">Закрыть</button></aside>''')
 addr='Москва, Международное шоссе, 28Б, стр. 5'
 sub('<section id="tickets"',f'''<section id="venue" class="section"><div class="wrap"><div><h2>Место проведения</h2><p>19 декабря 2026 года · 10:00–18:00 МСК</p><p><strong>Sheraton Skypoint Luxe</strong><br>{addr}</p><a class="btn" href="https://yandex.ru/maps/?ll=37.416511%2C55.948822&amp;z=17&amp;pt=37.416511%2C55.948822%2Cpm2rdm" target="_blank" rel="noopener">Открыть на карте</a></div><figure><img src="assets/hall10.jpg" width="815" height="615" loading="lazy" alt="Конференц-зал отеля"><figcaption>Один из залов Sheraton Skypoint Luxe</figcaption></figure></div></section><section id="tickets"''')
 sub('В Москве. Адрес площадки сообщим[^<]+',addr+'. <a href="#venue">Посмотреть площадку на карте</a>')
 return s.replace('19 декабря · Москва<br>','19 декабря · 10:00–18:00 МСК · Москва<br>')
def patch(folder):
 p=folder/'index.html';s=edit(p.read_text(encoding='utf8'));tmp=p.with_suffix('.new');tmp.write_text(s,encoding='utf8');tmp.replace(p)
if __name__=='__main__':
 if os.name=='nt':patch(a)
 else:
  lock=open('/run/lock/agk-main-update.lock','a');fcntl.flock(lock,fcntl.LOCK_EX)
  b=Path('/var/www/agk-main');old=(b/'current').resolve(strict=True);assert old.parent==b/'releases'
  new=old.parent/('fest10-'+str(time.time_ns()));shutil.copytree(old,new,symlinks=True,copy_function=os.link)
  f=new/'method-fest'
  for n in ['venue10.css','assets/hall10.jpg']:
   assert not (f/n).exists()
   shutil.copyfile(a/n,f/n)
  patch(f);link=b/(new.name+'.next');link.symlink_to(new);link.replace(b/'current');print('Published',new)


