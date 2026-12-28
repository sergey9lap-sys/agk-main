from pathlib import Path as P
import hashlib,os,shutil,tempfile,urllib.request as web

def check(ok,msg):
 if not ok: raise SystemExit("STOP: "+msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def read(n):return P(n).read_bytes().replace(b"\r\n",b"\n")
def get(n):
 with web.urlopen("https://www.agkedu.com/expedition/"+n,timeout=25) as r:
  data=r.read(500000)
 return data if n.endswith(".webp") else data.replace(b"\r\n",b"\n")
names=["light/atlas28.webp","light/guide28.webp","style.css","index.html"]
target=["fdfce4e5b9fb52d5b3b7ddb426ee7e2a57df29743d32c42d5aad0aa2621f3173","acc4f40257c053ba752a0e853652dad7a36094d73dfe59b2186c34272356198d","6f34ed6437f03b75b1f4480fdfecb53541761fef8114a1409534c9b2925e6d6d","0e2d14a81a067937a19e1cc925c4d9e30abed0de9022e2ab91dcb6e0b9e5a0c1"]
base=P("/var/www")
matches=[p for p in base.glob("agkedu*/expedition") if p.is_dir() and not p.is_symlink() and (p/"index.html").is_file() and digest(read(p/"index.html"))=="6297b253c044d93e8ee1f576ccc038b0716416f8d3c33df27020f331f1e5c057"]
check(len(matches)==1,"expected one RU v26 site, found "+str(len(matches)))
os.chdir(matches[0])
check(not P("light").is_symlink() and all(not P(n).is_symlink() for n in names),"symlink")
h=read("index.html")
check(digest(h)=="6297b253c044d93e8ee1f576ccc038b0716416f8d3c33df27020f331f1e5c057" and digest(read("style.css"))=="0b0686ce897dab3ffeb29fa641def92234dbb1d1fb1fd498f3134cf369128367","RU version differs")
print("Checking files...",flush=True)
com=get("")
footer=com[com.index(b"<footer class=\"exp-footer\">"):com.index(b"</footer>")+9]
h=h.replace(b"style.css?v=26",b"style.css?v=29").replace(b"light/guide.webp",b"light/guide28.webp").replace(b"light/original5.webp",b"light/atlas28.webp").replace(b"</main>",b"</main>\n"+footer)
data=[get(n) for n in names[:3]]+[h]
for n,b,t in zip(names,data,target):check(digest(b)==t,n+" mismatch")
back=P(tempfile.mkdtemp(prefix="agk-expedition-",dir="/var/backups"))
print("Backup:",back,flush=True)
for n in names:
 if P(n).exists():shutil.copy2(n,back/P(n).name)
def put(n,b):
 with tempfile.NamedTemporaryFile(dir=P(n).parent,delete=False) as f:f.write(b)
 os.chmod(f.name,0o644)
 os.replace(f.name,n)
done=[]
try:
 for n,b in zip(names,data):
  put(n,b)
  done.append(n)
  check(P(n).read_bytes()==b,n)
except BaseException:
 for n in reversed(done):
  old=back/P(n).name
  if old.exists():put(n,old.read_bytes())
  else:P(n).unlink()
 raise
print("AGK RU v29 OK")
