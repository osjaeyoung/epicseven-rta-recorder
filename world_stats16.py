"""Passive recorder report, built on the statistics thread. Source records stay read-only."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.parse import quote
from functools import lru_cache
import os
import json
import time
import tempfile
import threading

REPORT_NAME='월드아레나_전적.html'
SOURCE='전적_기초자료.json'
LIVE='arena_matches.js'
SIGNAL='arena_revision.js'
HERE=Path(__file__).resolve().parent
lock=threading.Lock()
signatures={}
cached={}
def get(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def encode(d):
    return json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('\u2028',r'\u2028').replace('\u2029',r'\u2029')
def save(p,s):
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.rta-stat-',suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f:
            f.write(s)
        os.replace(tmp,p)
    finally:
        Path(tmp).unlink(missing_ok=True)
def sig(p):
    st=p.stat()
    return (st.st_mtime_ns,st.st_size)
@lru_cache(maxsize=1)
def assets():
    tpl=(HERE/'world_stats16.tpl').read_text(encoding='utf-8-sig')
    for key,ext in [('STYLE','css'),('JS','js')]:
        tpl=tpl.replace('/*__'+key+'__*/',(HERE/('world_stats16.'+ext)).read_text(encoding='utf-8-sig'))
    return tpl,get(HERE/'stats_seed.json')
def clock(t):
    return datetime.fromisoformat(t.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=9))).strftime('%Y-%m-%d %H:%M:%S')
def parse_one(p,archive,base,H):
    r=get(p)
    stamp=r['startedAt']
    if stamp in base.get('skip',[]):return 'duplicate'
    if r.get('outcome') not in ('win','loss'):return 'pending'
    images={}
    for k in ['draft','final','lineup','result']:
        file=r.get('images',{}).get(k,'')
        if file and Path(file).name==file and file.lower().endswith(('.png','.webp','.jpeg','.jpg')) and (p.parent/file).is_file():
            images[k]='./'+quote((p.parent/file).relative_to(archive).as_posix())
    r['images']={k:r['images'][k] for k in images}
    f=r.get('first')
    est=bool(r.get('firstInferred'))
    rating=base.get('ratings',{}).get(stamp)
    delta=base.get('deltas',{}).get(stamp)
    rule=base.get('rules',{}).get(stamp,'')
    rep=base.get('repair',{}).get(stamp,{})
    if f is None and stamp in base.get('orders',{}):
        f=base['orders'][stamp];est=True
    if not rating and not rule and images:
        try:
            from stat_read import read_supplement
            meta=read_supplement(p.parent,r)
            if meta.get('replay'):return 'duplicate'
            score=meta.get('rating')
            rating=score if type(score)==int and 0<score<10000 else None
            rule=meta.get('rule') or ''
        except Exception:
            # An unavailable optional score should not suppress the match.
            pass
    def readteam(k,n):
        return [(x or {}).get('code') if isinstance(x,dict) and x.get('code') in H else None for x in (list(r.get(k) or [])+[None]*n)[:n]]
    teams={'left':readteam('left',5),'right':readteam('right',5),'bans':readteam('bans',4)}
    recovered=[]
    def fill(guess):
        for k,team in teams.items():
            for i,c in guess.get(k,{}).items():
                if str(i).isdigit() and int(i)<len(team) and c in H and not team[int(i)]:
                    if k!='bans' and c in teams['left']+teams['right']+teams['bans']:continue
                    team[int(i)]=c; recovered.append(c)
    fill(rep)
    if images and (f is None or None in teams['left']+teams['right']):
        try:
            from stat_faces import supplement_faces
            guess=supplement_faces(p.parent,r)
            fill(guess)
            if f is None and type(guess.get('first')) is bool:
                f=guess['first']; est=True
        except Exception:pass
    picks=teams['left']+teams['right']
    for c in {x for x in picks if x and picks.count(x)>1}:
        for k in ('left','right'):
            teams[k]=[v if v!=c else None for v in teams[k]]
    def index(k):
        v=r.get(k)
        return v if type(v)==int and v in (0,1,3,4) else None
    return dict(s='auto',t=clock(stamp),id=stamp,first=f if type(f)is bool else None,est=est,win=r['outcome']=='win',L=teams['left'],R=teams['right'],B=teams['bans'],i=index('bannedLeft'),j=index('bannedRight'),img=images,fixed=recovered,rating=rating,delta=delta,rule=rule,quit=stamp in base.get('quit',[]))
def publish(archive):
    """Return True after publishing a changed snapshot. Errors are retried on the next tick."""
    with lock:
        archive=Path(archive).resolve()
        archive.mkdir(parents=True,exist_ok=True)
        seed=archive/SOURCE
        seedkey=sig(seed) if seed.is_file() else None
        files=[(p,sig(p)) for p in sorted(archive.glob('????-??-??/*/기록.json')) if not p.is_symlink() and not p.parent.is_symlink()]
        signature=(seedkey,tuple(files))
        if signatures.get(archive)==signature and all((archive/x).is_file() for x in (REPORT_NAME,LIVE,SIGNAL)):return False
        tpl,H=assets()
        base=get(seed) if seedkey else {}
        rows=[]  # Only matches captured by this recorder. Keep the correction metadata above.
        old=cached.get(archive,{})
        current={}
        seen=set()
        pending=dupes=invalid=0
        for p,ver in files:
            key=(p,ver,seedkey)
            try:
                v=old.get(key)
                if v is None:v=parse_one(p,archive,base,H)
                current[key]=v
                if v=='pending':pending+=1
                elif v=='duplicate' or v['id'] in seen:dupes+=1
                else:
                    seen.add(v['id']); rows.append(dict(v))
            except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError):
                invalid+=1
        rows.sort(key=lambda r:r['t'])
        for i,r in enumerate(rows,1):r['n']=i
        snapshot=dict(matches=rows,pending=pending,dupes=dupes,invalid=invalid,revision=time.time_ns()//1000)
        html=tpl.replace('/*__DATA__*/',encode(dict(snapshot,heroes=H)))
        save(archive/REPORT_NAME,html)
        save(archive/LIVE,'window.arenaLoad('+encode(snapshot)+');')
        save(archive/SIGNAL,'window.arenaCheck('+str(snapshot['revision'])+');')
        cached[archive]=current
        signatures[archive]=signature
        return True
if __name__=='__main__':
    print(publish(Path.home()/'Documents/FribbelsOptimizerSaves/실레나_자동기록'))
