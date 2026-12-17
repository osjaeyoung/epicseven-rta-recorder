"""Korean Epic Seven RTA screen recognition. Input only. No window or network access.

analyze(BGR) reads an unobstructed 16:9 game client and returns five slots
per side plus four preban slots when visible. A score is normalized template
correlation, not an estimated probability. None means leave that slot alone.
"""
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np

_DATA=Path(__file__).with_name('vision_data.npz')
_BAN_X=(303,345,400,442)

def _unit(samples):
    f=np.asarray(samples,np.float32).reshape(len(samples),-1)
    def standard(u):
        t=u-u.mean(1,keepdims=True)
        return t / np.maximum(1e-6,np.linalg.norm(t,axis=1,keepdims=True))
    x=f.reshape(-1,20,20)
    high=np.array([row-cv2.GaussianBlur(row,(7,7),1.5) for row in x])
    return np.hstack((standard(f)*np.float32(.7),standard(high.reshape(len(f),-1))*np.float32(.71414284)))

def _descriptor(g):
    return cv2.resize(g,(20,20),interpolation=cv2.INTER_AREA)

def _ref(g,sz,ban=False):
    tmp=cv2.resize(g,(sz,sz),interpolation=cv2.INTER_LINEAR)
    n=(12 if ban else 24)
    x=sz//2
    return _descriptor(tmp[x-n:x+n,x-n:x+n])

def _match_anchor(g,t,x,y,rx=8,ry=18):
    h,w=t.shape
    x0=max(0,x-rx)
    y0=max(0,y-ry)
    if g.shape[1]<x0+w or g.shape[0]<y0+h:return -1,0,0
    _,s,_,(dx,dy)=cv2.minMaxLoc(cv2.matchTemplate(g[y0:y+h+ry,x0:x+w+rx],t,cv2.TM_CCOEFF_NORMED))
    return s,dx+x0-x,dy+y0-y

@lru_cache(maxsize=1)
def _load():
    with np.load(_DATA,allow_pickle=False) as z:
        return {k:(_unit(z[k]) if k in ('bank','ban_bank') else z[k]) for k in z.files}

def _corners(g,data):
    # First test lobby before draft. The ban popup can cover a former board.
    s,dx,dy=_match_anchor(g,data['preban'],89,55)
    if s>.72:return 'preban',0,1
    # The left edge of the title may be obscured. Require a second landmark
    # when recognizing only its right half.
    if (_match_anchor(g,data['preban_title'],128,55)[0]>.73 and
            _match_anchor(g,data['preban_recent'],815,54)[0]>.72):
        return 'preban',0,1
    s,dx,dy=_match_anchor(g,data['final'],328,17)
    if s>.69:
        t,_,off=_match_anchor(g,data['final_bottom'],305,431,rx=12,ry=27)
        if t>.55:
            scale=(414+off-dy)/414
            return 'final',17+dy-17*scale,scale
    s,dx,dy=_match_anchor(g,data['meeting'],325,460,ry=27)
    if s>.62:
        top,_,to=max(_match_anchor(g,data[label],350,17) for label in ('mine','theirs'))
        if top>.65:
            scale=(443+dy-to)/443
            return 'draft',17+to-17*scale,scale
    return 'unknown',0,1

def _normalized(f,stage,dy,scale):
    if abs(dy)<.4 and abs(scale-1)<.001:return f
    if .94<scale<1.05:
        shift=np.float32([[scale,0.,0.],[0.,scale,dy]])
        out=cv2.warpAffine(f,shift,(960,540),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        shift[0,2]=960*(1-scale)
        out[:,520:]=cv2.warpAffine(f,shift,(960,540),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)[:,520:]
        return out
    return f

def _rail(im,j):
    y=90+75*(j%5)
    return im[y:y+64,:140] if j<5 else im[y:y+64,607:747][:,::-1]

def _patches(gray,j,ban):
    if ban:
        x,y,w=_BAN_X[j],509,12
        # Small scale differences can move a pre-ban by two horizontal
        # pixels because these portraits stay centered between the rails.
        horizontal=(-2,-1,0,1,2)
        delta=(-1,0,1)
    else:
        gray=_rail(gray,j)
        x,y,w=81,31,24
        horizontal=delta=(-2,0,2)
    return [_descriptor(gray[y+v-w:y+v+w,x+u-w:x+u+w])for u in horizontal for v in delta]

def _scores(data,gray,ban):
    n=4 if ban else 10
    return _score_patches(data,[_patches(gray,j,ban) for j in range(n)],ban)

def _score_patches(data,patches,ban):
    bank=data['ban_bank' if ban else 'bank']
    indexes=data['ban_ids' if ban else 'ids']
    n=len(patches)
    q=_unit([r for group in patches for r in group])
    similarities=cv2.gemm(q,bank,1,None,0,flags=cv2.GEMM_2_T).reshape(n,-1,len(bank)).max(axis=1)
    out=np.full((n,len(data['codes'])),-1,dtype=np.float32)
    np.maximum.at(out.T,indexes,similarities.T)
    return out

def _committed(f,j):
    # Hovered heroes are tinted and display live slot-edge glow. A locked
    # portrait has a level badge with a saturated gold foreground.
    y=90+75*(j%5)
    row=f[y:y+64] if j<5 else f[y:y+64,:747][:,::-1]
    x=(161,130,111,116,129)[j%5]
    level=row[25:42,x:x+43].astype(np.int16)
    if np.count_nonzero((level[:,:,2]>204)&(level[:,:,2]-level[:,:,0]>102))<32:
        return False
    edge=row[14:48,12:16]
    if edge[:,:,0 if j<5 else 2].mean()>134:
        return False
    if j%5==2:
        guard=row[7:40,20:54]
        if np.count_nonzero((guard[:,:,0]>200)&(guard[:,:,1]>108))<125:
            return False
    return True

def _recognize(dat,g,ban=False):
    return _identify(dat,_scores(dat,g,ban),ban)

def portraits(g,ban=False):
    # The frame itself remains valuable even if the portrait bank is incomplete.
    try:
        return _recognize(_load(),g,ban)
    except (cv2.error, KeyError, ValueError, IndexError):
        return [None] * (4 if ban else 10)

def _identify(dat,rows,ban):
    result=[]
    for row in rows:
        i=int(row.argmax())
        score=float(row[i])
        row[i]=-1
        cutoff=.70 if ban else .65
        margin=.105 if ban else .085
        if score<cutoff or score-float(row.max())<margin:
            result.append(None)
        else:
            result.append(dict(code=str(dat['codes'][i]),name=str(dat['names'][i]),score=round(min(1.,score),4)))
    return result

def _suppress_repeats(group):
    ids=[q['code'] for q in group if q]
    return [q if not q or ids.count(q['code'])==1 else None for q in group]

def _selected_bans(dat,g):
    # At 1/2 the sole portrait is in the RIGHT slot. It moves left when the
    # second hero is selected. Never commit that moving slot as a pair.
    two,dx,dy=_match_anchor(g,dat['selected_two'],54,422,rx=12,ry=16)
    if two<.69 or two<=_match_anchor(g,dat['selected_one'],54,422,rx=12,ry=16)[0]:
        return []
    patches=[]
    for x in (510,577):
        patches.append([_descriptor(g[y-w:y+w,a-w:a+w])
                        for a in range(x-2,x+3)
                        for y in range(455+dy,459+dy)
                        for w in (17,18,19,20)])
    pair=_suppress_repeats(_identify(dat,_score_patches(dat,patches,True),True))
    return pair+[None,None] if all(pair) else []

def analyze(frame):
    """Parse a BGR game client (16:9). Four bans are in L1,L2,R1,R2 order.

    Absent/obscured slots never authorize removing a previously known entry.
    A preban can legitimately appear on both sides.
    """
    blank={'stage':'unknown','left':[None]*5,'right':[None]*5,'bans':[]}
    if not isinstance(frame,np.ndarray) or frame.ndim!=3 or frame.shape[2]!=3 or frame.dtype!=np.uint8:
        return blank
    h,w=frame.shape[:2]
    if w<640 or h<360 or abs(w/h-16/9)>.013:
        return blank
    dat=_load()
    f=cv2.resize(frame,(960,540),interpolation=cv2.INTER_AREA if w>=960 else cv2.INTER_LINEAR)
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    stage,dy,scale=_corners(g,dat)
    if stage in ('unknown','preban'):
        blank['stage']=stage
        return blank
    f=_normalized(f,stage,dy,scale)
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    bans=[]
    if stage=='draft':
        b=portraits(g,True)
        bans=_suppress_repeats(b[:2])+_suppress_repeats(b[2:])
    picks=portraits(g)
    locked=[_committed(f,j) for j in range(10)] if stage=='draft' else [True]*10
    banned={q['code'] for q in bans if q}
    for j,pick in enumerate(picks):
        if pick and (pick['code'] in banned or not locked[j]):
            picks[j]=None
    picks=_suppress_repeats(picks)
    return dict(stage=stage,left=picks[:5],right=picks[5:],bans=bans,locked=locked)

