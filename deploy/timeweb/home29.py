"""AGK RU / and /club-tariffs/. Two pages only. No nginx changes."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import hashlib, shutil, os, tempfile, urllib.request, re, time

ARCHIVE = "https://raw.githubusercontent.com/sergey9lap-sys/agk-main/14c439a8092ec1d9d4cefb36674b0d7ca9b83b97/deploy/timeweb/home29.zip"
DOMAIN = "https://agkedu.ru/"
OLD = "a255b348e86afbf60bc031e41f3c3fd194d9116e098687fa035eccdd14595048"
ZIP = "914d977c39e00ebbe0df790983b0d34ca912103768126faf46c411d48e562fbb"
ASSETS = "agk-home-29dec5"
CLUB = "club-tariffs"
ROOT = Path("/var/www/agkedu-stage-2237948")
BACK = Path("/var/backups")
def check(ok, msg):
    if not ok:
        raise RuntimeError("STOP: "+msg)
def digest(data):
    return hashlib.sha256(data).hexdigest()
def fetch(url):
    req=urllib.request.Request(url,headers={"Cache-Control":"no-cache","User-Agent":"AGK-Site-Check/5"})
    with urllib.request.urlopen(req, timeout=22) as r:
        check(r.geturl()==url and r.status==200,"URL "+url)
        return r.read(7000000)
def run():
    home=ROOT/"page28861814.html"
    check(ROOT.resolve()==ROOT and home.is_file() and not home.is_symlink(),"root")
    check(digest(home.read_bytes())==OLD,"homepage has changed")
    for n in (ASSETS,CLUB):
        check(not os.path.lexists(ROOT/n), n+" already exists")
    print("Checking AGK RU files...",flush=True)
    archive=fetch(ARCHIVE)
    check(digest(archive)==ZIP,"bundle")
    with ZipFile(BytesIO(archive)) as z:
        paths=z.namelist()
        check(len(paths)==len(set(paths))==45,"file count")
        for p in paths:
            check(p in ("index.html",CLUB+"/index.html") or
                  re.fullmatch(r"(?:agk-home-29dec5/|club-tariffs/assets/)[A-Za-z0-9_-]+\.(?:jpg|jpeg|webp|svg|woff2|png)",p), "unexpected file")
        data={p:z.read(p) for p in paths}
    check(b'id="agk-choice"' in data['index.html'] and b'noindex' not in data['index.html'] and
          b'master-groop' in data[CLUB+'/index.html'],"content")
    check(digest(fetch(DOMAIN))==OLD,"live host changed")
    backup=Path(tempfile.mkdtemp(dir=str(BACK),prefix="agk-home29-"))
    print("Backup:", backup, flush=True)
    shutil.copy2(str(home),str(backup/"index.html"))
    check(digest((backup/"index.html").read_bytes())==OLD,"backup")
    # Never place the old document in a public folder.
    with tempfile.TemporaryDirectory(prefix=".agk-publish-",dir=str(ROOT)) as work:
        stage=Path(work)
        for p,v in data.items():
            f=stage/p
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(v)
            f.chmod(0o644)
            check(f.read_bytes()==v,"staging "+p)
        for n in (ASSETS,CLUB,CLUB+"/assets"):
            (stage/n).chmod(0o755)
        def verify(p):
            url=DOMAIN+(p[:-10] if p.endswith("index.html") else p)
            for attempt in range(2):
                try:
                    check(fetch(url)==data[p],"HTTP content "+p)
                    return
                except Exception:
                    if attempt: raise
                    time.sleep(1)
        installed=[]
        changed=False
        try:
            for n in (ASSETS,CLUB):
                check(not os.path.lexists(ROOT/n),"path conflict")
                (stage/n).rename(ROOT/n)
                installed.append(n)
            verify(ASSETS+"/manrope-cyrillic.woff2")
            verify(CLUB+"/index.html")
            verify(CLUB+"/assets/cheetah.webp")
            check(digest(home.read_bytes())==OLD,"changed while staging")
            os.replace(str(stage/"index.html"),str(home))
            changed=True
            verify("index.html")
            for p,v in data.items():
                check((home if p=="index.html" else ROOT/p).read_bytes()==v,p)
        except BaseException:
            if changed:
                check(home.read_bytes()==data["index.html"],"newer change to home; inspect backup")
                rollback=stage/"restore.html"
                shutil.copy2(str(backup/"index.html"),str(rollback))
                os.replace(str(rollback),str(home))
            for n in reversed(installed):
                shutil.move(str(ROOT/n),str(backup/n))
            print("AGK RU rollback",flush=True)
            raise
    print("AGK RU HOME + CLUB 29 OK",flush=True)
if __name__=="__main__": run()
