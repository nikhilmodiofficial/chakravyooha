"""Animation set: CMU mocap (free for any use, mocap.cs.cmu.edu) for locomotion + IK-authored combat clips. -> anims.bin"""
import sys, json, numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
from scipy.interpolate import PchipInterpolator
from mh import *
from build_bodies import warrior
B = warrior(); H = B.head; ix = BONES.index; rest = B.rest(); par = [ix(PARENT[b]) if PARENT[b] else -1 for b in BONES]; nb = len(BONES); FPS = 30
nz = lambda v: np.asarray(v,float)/max(np.linalg.norm(v),1e-9)
def fr(a, b): a = nz(a); b = nz(np.asarray(b)-a*np.dot(a,b)); return np.stack([a,b,np.cross(a,b)],1)
def between(a, b):
    a, b = nz(a), nz(b); v = np.cross(a,b); c = a@b; 
    if c < -.9999: return R.from_rotvec(np.pi*nz(np.cross(a,[1,0,.1]))).as_matrix()
    K = np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def tolocal(G): return np.stack([R.from_matrix(G[i] if par[i] < 0 else G[par[i]].T@G[i]).as_quat() for i in range(nb)])
# ---- mocap
def bvh(path):
    L = open(path).read().split('MOTION'); names = []; pr = []; off = []; st = []; chan = []; end = False
    for ln in L[0].split('\n'):
        w = ln.split()
        if not w: continue
        if w[0] in ('ROOT','JOINT'): names.append(w[1]); pr.append(st[-1] if st else -1); off.append(None)
        elif w[0] == 'End': end = True
        elif w[0] == '{': st.append(-2 if end else len(names)-1)
        elif w[0] == '}': end = False if st.pop() == -2 else end
        elif w[0] == 'OFFSET' and not end: off[-1] = [float(x) for x in w[1:4]]
        elif w[0] == 'CHANNELS': chan.append(int(w[1]))
    D = np.array([[float(x) for x in l.split()] for l in L[1].strip().split('\n')[2:]]); return names, pr, np.array(off), chan, D
MAP = {'pelvis':'Hips','spine_01':'LowerBack','spine_02':'Spine','spine_03':'Spine1','neck_01':'Neck','head':'Head'}
for s, S in (('_l','Left'),('_r','Right')): MAP.update({'clavicle'+s:S+'Shoulder','upperarm'+s:S+'Arm','lowerarm'+s:S+'ForeArm','hand'+s:S+'Hand','thigh'+s:S+'UpLeg','calf'+s:S+'Leg','foot'+s:S+'Foot','ball'+s:S+'ToeBase'})
CHILD = {'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot','foot':'ball'}
def mocap(f, a, b, loop=True):
    names, pr, off, ch, D = bvh(f); D = D[a:b:4]; n = len(D); G = np.zeros((n,len(names),3,3)); c = 3
    for j in range(len(names)): q = R.from_euler('ZYX', D[:,c:c+3], degrees=True).as_matrix(); G[:,j] = q if pr[j] < 0 else G[:,pr[j]]@q; c += 3
    pos = D[:,:3]; hi = pos[:,1]; fwd = pos[-1]-pos[0]; yaw = np.arctan2(fwd[0],fwd[2]); Y = R.from_euler('y',-yaw).as_matrix(); leg = np.linalg.norm(off[names.index('LeftLeg')])+np.linalg.norm(off[names.index('LeftFoot')]); sc = (np.linalg.norm(H['calf_l']-H['thigh_l'])+np.linalg.norm(H['foot_l']-H['calf_l']))/leg
    cor = {}
    for b_ in BONES:
        k = b_[:-2]; 
        if k in CHILD: cor[b_] = between(H[CHILD[k]+b_[-2:]]-H[b_], off[names.index(MAP[CHILD[k]+b_[-2:]])])
        elif k == 'hand': cor[b_] = cor.get('lowerarm'+b_[-2:]) if 'lowerarm'+b_[-2:] in cor else np.eye(3)
        elif k == 'ball': cor[b_] = cor['foot'+b_[-2:]]
        else: cor[b_] = np.eye(3)
    Q = []; P = []
    restpel = H['pelvis'][1]
    for t in range(n):
        g = [Y@G[t,names.index(MAP[b_])]@cor[b_] for b_ in BONES]; Q.append(tolocal(g)); P.append([0, hi[t]*sc-restpel, 0])
    Q = np.array(Q); P = np.array(P); stride = np.linalg.norm(fwd)*sc
    if loop: Q, P = close(Q, P)
    return Q, P, stride
def close(Q, P, k=5):
    n = len(Q)
    for i in range(k):
        w = (k-i)/(k+1)*.5
        for A in (Q, P):
            a, b = A[i].copy(), A[n-1-i].copy(); 
            if A is Q: b = np.where((a*b).sum(-1,keepdims=True) < 0, -b, b)
            A[i] = a*(1-w)+b*w; A[n-1-i] = b*(1-w)+a*w
    return Q/np.linalg.norm(Q,axis=-1,keepdims=True), P
def cycle(f, lo, hi, st=0):
    names, pr, off, ch, D = bvh(f); X = D[st:,3:]; X = (X-X.mean(0)); best = None
    for a in range(0, len(X)-hi, 6):
        for L in range(lo, hi, 3):
            e = sum(np.linalg.norm((X[a+k]-X[a+L+k]+180)%360-180) for k in (0,6,12) if a+L+k < len(X)) if a+L+12 < len(X) else 9e9
            if best is None or e < best[0]: best = (e, a+st, a+L+st)
    return best
# ---- IK
GR = {s: fr(B.grip[s][1], B.grip[s][2]) for s in ('_l','_r')}
DEF = dict(p=[0,-.05,0], pr=[0,0,0], sp=[0,4,0], hd=[0,0], rh=[-.34,1.08,.24], rw=[.12,.72,.68], re=[0,-.6,.8], lh=[.30,1.16,.28], lw=[-.05,1,.15], le=[.55,0,.83], rf=[-.17,-.17], rfy=-32, rfl=0, rfp=0, lf=[.15,.20], lfy=8, lfl=0, lfp=0, rp=[-.75,-.7,-.35], lp=[.8,-.65,-.3], knee=[0,0])
def solve(k):
    k = {**DEF, **k}; e = lambda y,p,r: R.from_euler('YXZ',[y,p,r],degrees=True).as_matrix(); G = [None]*nb; pos = [None]*nb; P = H['pelvis']+k['p']; G[0] = e(*k['pr']); pos[0] = P; s3 = [x/3 for x in k['sp']]; g = G[0]
    def child(b): i = ix(b); p = par[i]; pos[i] = pos[p]+G[p]@(rest[i]-rest[p]); return i
    for b in ('spine_01','spine_02','spine_03'): i = child(b); g = g@e(*s3); G[i] = g
    face = e(k['hd'][0]+k.get('look',0), k['hd'][1], 0); i = child('neck_01'); G[i] = R.from_matrix(g).as_matrix(); mid = Slerp([0,1], R.from_matrix(np.stack([g,face]))); G[i] = mid(.5).as_matrix(); i = child('head'); G[i] = mid(.92).as_matrix()
    for s, hp, wd, ed, pl in (('_r','rh','rw','re','rp'),('_l','lh','lw','le','lp')):
        i = ix('clavicle'+s); pos[i] = pos[par[i]]+G[par[i]]@(rest[i]-rest[par[i]]); tgt = np.array(k[hp],float); sh = pos[i]+g@(H['upperarm'+s]-H['clavicle'+s]); rise = np.clip((tgt[1]-sh[1])*55,-8,26); fw = np.clip((g.T@(tgt-sh))[2]*28,-10,14); sg = 1 if s == '_l' else -1; G[i] = g@e(-sg*fw,0,sg*rise)
        u, l, h = ix('upperarm'+s), ix('lowerarm'+s), ix('hand'+s); pos[u] = pos[i]+G[i]@(rest[u]-rest[i]); a = rest[l]-rest[u]; b = rest[h]-rest[l]; La, Lb = np.linalg.norm(a), np.linalg.norm(b); d = tgt-pos[u]; D = min(np.linalg.norm(d), (La+Lb)*.995); d = nz(d); c = np.clip((La*La+D*D-Lb*Lb)/(2*La*D),-1,1); pole = g@np.array(k[pl],float); pole = nz(pole-d*(pole@d)); el = pos[u]+d*La*c+pole*La*np.sqrt(1-c*c); wr = pos[u]+d*D; n = np.cross(el-pos[u], wr-el); n = n if np.linalg.norm(n) > 1e-5 else np.cross(d,pole); nr = np.cross(a,b)
        G[u] = fr(el-pos[u], n)@fr(a, nr).T; G[l] = fr(wr-el, n)@fr(b, nr).T; pos[l], pos[h] = el, wr; G[h] = fr(k[wd], k[ed])@GR[s].T
        # share the wrist twist with the forearm
        ax = nz(wr-el); q = R.from_matrix(G[h]@G[l].T).as_rotvec(); tw = np.clip(q@ax,-1.6,1.6); G[l] = R.from_rotvec(ax*tw*.5).as_matrix()@G[l]
    for s, f in (('_r','rf'),('_l','lf')):
        t, cf, ft, bl = ix('thigh'+s), ix('calf'+s), ix('foot'+s), ix('ball'+s); pos[t] = pos[0]+G[0]@(rest[t]-rest[0]); a = rest[cf]-rest[t]; b = rest[ft]-rest[cf]; La, Lb = np.linalg.norm(a), np.linalg.norm(b); tgt = np.array([k[f][0], H['foot'+s][1]+k[f+'l'], k[f][1]]); d = tgt-pos[t]; D = min(np.linalg.norm(d),(La+Lb)*.997); d = nz(d); yaw = np.radians(k[f+'y']); fw = np.array([np.sin(yaw),0.05,np.cos(yaw)]); pole = nz(fw-d*(fw@d)); c = np.clip((La*La+D*D-Lb*Lb)/(2*La*D),-1,1); kn = pos[t]+d*La*c+pole*La*np.sqrt(1-c*c); an = pos[t]+d*D; rf = np.array([0,0,1.]); lat = lambda v, w: np.cross(v,w); G[t] = fr(kn-pos[t], fw)@fr(a, rf).T; G[cf] = fr(an-kn, fw)@fr(b, rf).T; pos[cf], pos[ft] = kn, an; out = np.arctan2(*(rest[bl]-rest[ft])[[0,2]]); G[ft] = e(k[f+'y']-np.degrees(out)*0, k[f+'p'], 0); G[bl] = G[ft]@e(0,-max(0,k[f+'p'])*.8,0)
    return tolocal(G), np.array(k['p'],float)
def clip(keys, loop=False, n=None, lin=False):
    """keys: [(t, {partial pose})]; each pose inherits from the previous key"""
    ts = [t for t,_ in keys]; cur = {**DEF, 'look':0}; full = []
    for _, k in keys: cur = {**cur, **k}; full.append(cur)
    names = list(cur); vec = [np.concatenate([np.atleast_1d(np.asarray(f[x],float)) for x in names]) for f in full]; A = np.array(vec); n = n or int(round(ts[-1]*FPS))+1; T = np.linspace(ts[0], ts[-1], n); I = PchipInterpolator(ts, A)(T) if len(ts) > 1 else np.repeat(A,n,0); Q = []; P = []
    for row in I:
        d = {}; o = 0
        for x in names: m = np.size(full[0][x]); d[x] = row[o] if np.ndim(full[0][x]) == 0 else row[o:o+m]; o += m
        q, p = solve(d); Q.append(q); P.append(p)
    return np.array(Q), np.array(P)
C = {}; add = lambda nm, q, p, **k: C.__setitem__(nm, dict(q=q, p=p, **k))
BV = sys.argv[1]
e = cycle(f'{BV}/09_01.bvh', 72, 100); q, p, st = mocap(f'{BV}/09_01.bvh', e[1], e[2]); add('run', q, p, loop=1, stride=st); print('run', e, len(q), st)
e = cycle(f'{BV}/02_01.bvh', 110, 160); q, p, st = mocap(f'{BV}/02_01.bvh', e[1], e[2]); add('walk', q, p, loop=1, stride=st); print('walk', e, len(q), st)
G0 = {}
def breathe(base, T=2.6, a=1.0, n=40):
    ks = []
    for i in range(5):
        s = np.sin(i/4*2*np.pi)*a; b = {**DEF, **base}; ks.append((T*i/4, {**base, 'p':[b['p'][0], b['p'][1]-.010*s, b['p'][2]], 'sp':[b['sp'][0]+1.2*s, b['sp'][1]-1.6*s, b['sp'][2]], 'rh':[b['rh'][0], b['rh'][1]+.014*s, b['rh'][2]], 'lh':[b['lh'][0], b['lh'][1]+.012*s, b['lh'][2]]}))
    return clip(ks, n=n)
add('idle', *breathe({}), loop=1)
SP = dict(p=[0,-.012,0], sp=[0,1,0], rh=[-.36,1.12,.18], rw=[.0,1,.03], re=[0,0,1], lh=[.31,1.10,.24], lw=[-.04,1,.10], le=[.38,.02,.92], rf=[-.13,-.02], rfy=-14, lf=[.13,.04], lfy=12)
add('stand', *breathe(SP, 3.4), loop=1)
add('gidle', *breathe(dict(rh=[-.30,1.20,.10], rw=[-.12,.78,-.62], re=[0,.6,.78], lh=[.26,1.08,.30], lw=[-.4,.2,.9], le=[.4,-.8,.3], p=[0,-.07,0])), loop=1)
add('bidle', *breathe(dict(lh=[.28,1.20,.34], lw=[-.18,.95,.22], le=[.15,-.2,.95], rh=[-.26,1.02,.20], rw=[.2,.5,.85], re=[.3,-.8,.4], sp=[-18,3,0])), loop=1)
# sword: hit lands at t=.15
gd = {k: DEF[k] for k in ('rh','rw','re','lh','lw','le','p','pr','sp','rf','lf','rfy','lfy')}
add('slash1', *clip([(0,{}),(.13,dict(rh=[-.52,1.42,-.05],rw=[-.72,.50,-.48],re=[-.35,.1,.93],sp=[-48,2,3],p=[-.03,-.05,-.05],pr=[-14,0,0],lh=[.22,1.22,.36])),(.19,dict(rh=[-.12,1.26,.52],rw=[-.30,.08,.95],re=[.95,0,.30],sp=[8,9,0],p=[0,-.10,.10],pr=[4,2,0],lf=[.15,.34])),(.27,dict(rh=[.34,1.10,.30],rw=[.88,.02,.30],re=[.30,-.1,-.95],sp=[48,8,-3],p=[.03,-.10,.13],pr=[16,2,0],lh=[.38,1.05,.05])),(.36,dict(rh=[.34,1.08,.24],sp=[50,8,-3])),(.60,gd)]), hit=.18)
add('slash2', *clip([(0,dict(rh=[.30,1.22,.30],rw=[.80,.35,.2],re=[.2,0,-.9],sp=[36,5,0],p=[.02,-.07,.05],pr=[10,0,0],lf=[.15,.28])),(.13,dict(rh=[.36,1.36,.14],rw=[.75,.48,-.45],re=[.45,.2,.87],sp=[52,2,-4],lh=[.40,1.02,.0])),(.19,dict(rh=[-.10,1.28,.54],rw=[.25,.10,.96],re=[-.96,0,.25],sp=[-4,8,0],p=[0,-.11,.13],pr=[0,2,0],lf=[.15,.36])),(.27,dict(rh=[-.56,1.20,.18],rw=[-.90,.05,.15],re=[-.15,0,-.98],sp=[-44,6,4],p=[-.03,-.10,.12],pr=[-14,2,0],lh=[.28,1.18,.32])),(.36,dict(rh=[-.56,1.16,.12],sp=[-46,6,4])),(.60,gd)]), hit=.18)
add('slash3', *clip([(0,dict(rh=[-.42,1.40,.05],rw=[-.3,.9,-.3],re=[0,.3,.95],sp=[-20,0,0])),(.15,dict(rh=[-.16,1.88,-.06],rw=[.05,.35,-.94],re=[0,.94,.35],sp=[-14,-16,0],p=[0,-.02,-.05],lh=[.30,1.40,.36])),(.22,dict(rh=[-.10,1.50,.54],rw=[0,.45,.89],re=[0,-.89,.45],sp=[4,16,0],p=[0,-.14,.18],lf=[.14,.48])),(.29,dict(rh=[-.04,.92,.52],rw=[.03,-.52,.85],re=[0,-.85,-.52],sp=[12,34,0],p=[0,-.22,.22],pr=[4,8,0],lh=[.42,1.02,-.08],hd=[0,8])),(.42,dict(rh=[-.04,.90,.50])),(.72,gd)]), hit=.22)
gg = dict(rh=[-.30,1.20,.10],rw=[-.12,.78,-.62],re=[0,.6,.78],lh=[.26,1.08,.30],lw=[-.4,.2,.9],le=[.4,-.8,.3],p=[0,-.07,0],sp=[0,4,0],pr=[0,0,0],lf=DEF['lf'],hd=[0,0])
add('gslam', *clip([(0,gg),(.33,dict(rh=[-.16,1.86,-.14],rw=[-.08,-.10,-.99],re=[0,.99,-.1],lh=[-.02,1.74,-.10],lw=[-.08,-.1,-.99],le=[.3,.9,-.1],sp=[-22,-22,0],p=[0,.0,-.09],pr=[-8,-4,0],lp=[.9,.1,.6],rp=[-.9,.1,.6])),(.40,dict(rh=[-.10,1.56,.50],rw=[0,.62,.78],re=[0,-.78,.62],lh=[-.02,1.42,.44],lw=[0,.62,.78],le=[.4,-.7,.5],sp=[2,16,0],p=[0,-.12,.16],lf=[.15,.46])),(.45,dict(rh=[-.07,.86,.50],rw=[0,-.50,.86],re=[0,-.86,-.5],lh=[.02,.92,.34],lw=[0,-.5,.86],le=[.4,-.8,-.4],sp=[8,46,0],p=[0,-.30,.20],pr=[2,14,0],hd=[0,12],lp=[.8,-.6,-.2],rp=[-.75,-.6,-.3])),(.62,dict(rh=[-.07,.84,.48])),(.98,gg)]), hit=.44)
add('gsweep', *clip([(0,gg),(.30,dict(rh=[-.48,1.30,-.16],rw=[-.62,.30,-.72],re=[-.5,.1,.85],lh=[-.24,1.24,.10],lw=[-.62,.3,-.72],le=[.6,-.3,.6],sp=[-58,6,3],p=[-.04,-.12,-.05],pr=[-20,0,0])),(.42,dict(rh=[.0,1.12,.54],rw=[.15,-.02,.98],re=[.98,0,-.1],lh=[.10,1.10,.42],lw=[.15,0,.98],le=[.9,-.3,0],sp=[10,12,0],p=[0,-.14,.12],pr=[4,4,0],lf=[.15,.36])),(.54,dict(rh=[.42,1.20,.18],rw=[.92,.12,-.10],re=[-.1,0,-.99],lh=[.38,1.14,.08],lw=[.9,.1,-.1],le=[-.1,-.4,-.9],sp=[62,8,-3],pr=[22,2,0])),(.66,dict()),(1.0,gg)]), hit=.42)
bw_ = dict(p=[0,-.04,0], pr=[-34,0,0], sp=[-38,0,0], lf=[.10,.26], lfy=10, rf=[-.14,-.24], rfy=-62, lh=[.13,1.47,.56], lw=[-.10,.985,.12], le=[.02,-.12,.99], lp=[.5,-.8,0], rh=[.06,1.47,.36], rw=[-.2,.9,.1], re=[.35,.1,.95], rp=[-.7,.35,-.6], hd=[0,0])
add('bow', *clip([(0,bw_),(1.0,dict(rh=[-.085,1.535,.085],sp=[-44,-3,0],lh=[.13,1.49,.57],rp=[-.75,.30,-.55]))], n=16))
add('brel', *clip([(0,dict(bw_,rh=[-.085,1.535,.085],sp=[-44,-3,0],lh=[.13,1.49,.57])),(.05,dict(rh=[-.24,1.50,-.08],sp=[-48,-4,0],lh=[.15,1.46,.57],lw=[-.10,.90,.42])),(.24,dict(lh=[.14,1.45,.55])),(.42,bw_)]))
add('block', *breathe(dict(lh=[.06,1.36,.42],lw=[.05,1,.10],le=[-.05,-.05,1],rh=[-.42,1.18,.02],rw=[-.1,.75,.65],p=[0,-.15,.03],sp=[-14,10,0],lf=[.16,.28],rf=[-.17,-.24],lp=[.9,-.5,0],hd=[0,4]),1.6,.6,20), loop=1)
add('jump', *clip([(0,dict(p=[0,-.16,0],sp=[0,14,0])),(.25,dict(p=[0,.02,0],sp=[-8,-4,0],rh=[-.36,1.66,.10],rw=[0,.7,-.7],re=[0,.7,.7],lh=[.42,1.44,.20],rf=[-.15,-.30],rfl=.20,rfp=40,lf=[.13,.22],lfl=.34,lfp=10)),(.62,dict(rfl=.30,lfl=.24,rf=[-.15,-.22],sp=[0,6,0])),(1.0,dict(p=[0,-.24,0],sp=[4,24,0],rh=[-.20,1.10,.46],rw=[0,.2,.95],re=[0,-.95,.2],lh=[.42,1.1,.05],rfl=0,lfl=0,rfp=20,lfp=0,rf=[-.18,-.24],lf=[.16,.26]))], n=20))
rk = []
for t_, a_ in zip(np.linspace(0,1,9), np.linspace(0,360,9)):
    c_ = np.sin(t_*np.pi); rk.append((t_, a_, c_))
def roll():
    Q, P = [], []
    base = dict(sp=[0,62,0],hd=[0,60],rh=[-.22,1.02,.36],lh=[.22,1.02,.36],rw=[-.3,.5,.8],re=[0,-.8,.5],rf=[-.12,.26],lf=[.12,.32],rfl=.42,lfl=.42,rfp=20,lfp=20,p=[0,-.12,0])
    a0, _ = solve(dict(p=[0,-.2,0],sp=[0,30,0])); a1, _ = solve(base)
    for i in range(16):
        t = i/15; c = np.sin(t*np.pi)**.5; q = np.stack([Slerp([0,1],R.from_quat(np.stack([a0[j],a1[j]])))(c).as_quat() for j in range(nb)]); th = np.radians(360*(t*t*(3-2*t))); q[0] = (R.from_rotvec([th,0,0])*R.from_quat(q[0])).as_quat(); Q.append(q); P.append([0,-.20-.46*c,0])
    return np.array(Q), np.array(P)
add('roll', *roll())
add('stun', *clip([(0,dict(p=[.02,-.10,0],sp=[8,20,6],hd=[10,24],rh=[-.32,.86,.12],rw=[0,-.5,.85],re=[0,-.8,-.5],lh=[.30,.92,.16])),(.6,dict(p=[-.03,-.12,0],sp=[-8,24,-6],hd=[-12,28])),(1.2,dict(p=[.02,-.10,0],sp=[8,20,6],hd=[10,24]))]), loop=1)
kn = dict(p=[0,-.47,.0],pr=[0,6,0],sp=[4,26,0],hd=[0,30],rh=[-.14,.80,.42],rw=[.05,-.98,.12],re=[0,.12,.98],lh=[.20,.70,.34],lw=[-.6,.2,.6],le=[0,-1,.2],rf=[-.15,-.42],rfl=.03,rfp=62,rfy=-8,lf=[.16,.26],lfy=6,rp=[-.8,-.3,-.4])
add('kneel', *breathe(kn,2.2,1.6), loop=1)
add('pranam', *clip([(0,{}),(.5,dict(p=[0,-.02,0],sp=[0,6,0],rh=[-.045,1.36,.30],rw=[.55,.35,.75],re=[.2,.95,.0],lh=[.045,1.36,.30],lw=[-.55,.35,.75],le=[-.2,.95,.0],rf=[-.11,-.02],lf=[.11,.02],rfy=-8,lfy=8)),(1.0,dict(sp=[0,30,0],hd=[0,34],rh=[-.045,1.22,.44],lh=[.045,1.22,.44])),(1.6,dict())]))
def die():
    Q, P = [], []; a, _ = solve(dict(sp=[6,-8,0],rh=[-.52,1.40,.02],rw=[-.6,.6,.2],lh=[.50,1.36,.10],hd=[0,-10])); b, _ = solve(dict(sp=[4,-6,0],rh=[-.66,1.24,-.02],rw=[-.8,.5,.1],re=[0,0,-1],lh=[.56,1.02,.04],rf=[-.20,.06],rfl=.10,lf=[.20,.0],hd=[24,-12],p=[0,0,0])); z, _ = solve({})
    for i in range(26):
        t = i/25; u = min(1,t/.22); v = np.clip((t-.12)/.70,0,1)**2.2; q0 = [Slerp([0,1],R.from_quat(np.stack([z[j],a[j]])))(u) for j in range(nb)]; q = np.stack([Slerp([0,1],R.from_quat(np.stack([q0[j].as_quat(),b[j]])))(v).as_quat() for j in range(nb)]); q[0] = (R.from_rotvec([np.radians(-86)*v,0,0])*R.from_quat(q[0])).as_quat(); P.append([0,-.05*u-(.80)*v,-.35*v]); Q.append(q)
    return np.array(Q), np.array(P)
add('die', *die())
add('cast', *clip([(0,{}),(.28,dict(rh=[-.20,1.98,.10],rw=[.05,.99,.10],re=[0,-.1,.99],lh=[.50,1.30,.30],lw=[.3,.9,.2],le=[.6,.2,.7],sp=[-6,-14,0],p=[0,.0,-.02],hd=[0,-14],lp=[.6,-.7,-.2])),(.9,dict(rh=[-.19,2.0,.10])),(1.3,dict(rh=[-.12,1.46,.54],rw=[0,.1,.99],re=[0,-.99,.1],sp=[4,12,0],p=[0,-.12,.12],lf=[.15,.36],hd=[0,0])),(1.8,gd)]))
ch = dict(rh=[-.24,1.20,.40],rw=[-.1,.95,.2],re=[-.2,0,.97],lh=[.24,1.20,.40],lw=[.1,.95,.2],le=[.2,0,.97],p=[0,-.10,0],sp=[0,8,0],rf=[-.20,-.12],lf=[.20,.14])
add('chold', *breathe(ch), loop=1)
add('csweep', *clip([(0,ch),(.10,dict(rh=[-.52,1.22,.0],lh=[-.10,1.24,.36],sp=[-60,6,0],pr=[-22,0,0])),(.24,dict(rh=[-.02,1.26,.56],lh=[.40,1.26,.30],sp=[34,8,0],pr=[14,0,0],p=[0,-.14,.08])),(.38,dict(rh=[.20,1.26,.42],lh=[.52,1.22,-.10],sp=[66,6,0],pr=[26,0,0])),(.65,ch)]), hit=.18)
# ---- write
names = list(C); blob = b''; head = dict(fps=FPS, bones=nb, clips={})
for nm in names:
    c = C[nm]; q = c['q'].copy(); 
    for i in range(1,len(q)): s = (q[i]*q[i-1]).sum(-1) < 0; q[i][s] *= -1
    head['clips'][nm] = [len(blob)//2, len(q), int(c.get('loop',0)), round(float(c.get('stride',0)),4), c.get('hit',0)]; blob += np.concatenate([np.round(c['p']*8000), np.round(q.reshape(len(q),-1)*32767)], 1).astype('<i2').tobytes()
hj = json.dumps(head).encode(); hj += b' '*((4-len(hj)%4)%4); open(sys.argv[2],'wb').write(np.uint32(len(hj)).tobytes()+hj+blob); print('anims', len(blob)//1024, 'KB', {k: len(C[k]['q']) for k in names})
np.savez('/tmp/anim.npz', **{k+'_q': C[k]['q'] for k in names}, **{k+'_p': C[k]['p'] for k in names})
