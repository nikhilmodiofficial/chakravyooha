"""Small mesh toolkit: implicit-surface clipping, shells, rims, lathes, rings on body, hair clumps."""
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mh import BONES
NB = len(BONES)
def norm(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def sstep(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
class M:
    def __init__(s, V, F, UV=None, W=None, mat=0, flex=None, N=None):
        s.V = np.asarray(V, float); s.F = np.asarray(F, int).reshape(-1,3); n = len(s.V)
        s.UV = np.zeros((n,2)) if UV is None else np.asarray(UV, float); s.W = np.zeros((n,NB)) if W is None else np.asarray(W, float)
        s.mat = np.full(len(s.F), mat) if np.isscalar(mat) else np.asarray(mat, int); s.flex = np.zeros(n) if flex is None else np.asarray(flex, float); s.N = N
    def compact(s):
        u, inv = np.unique(s.F, return_inverse=True); return M(s.V[u], inv.reshape(-1,3), s.UV[u], s.W[u], s.mat, s.flex[u], None if s.N is None else s.N[u])
    def normals(s):
        if s.N is not None: return s.N
        # weld by position so uv seams stay smooth
        key = np.round(s.V*20000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); fn = np.cross(s.V[s.F[:,1]]-s.V[s.F[:,0]], s.V[s.F[:,2]]-s.V[s.F[:,0]])
        acc = np.zeros((inv.max()+1,3)); 
        for k in range(3): np.add.at(acc, inv[s.F[:,k]], fn)
        return norm(acc)[inv]
    def clip(s, f):
        """keep f>0, cutting triangles exactly on f=0"""
        f = np.where(np.abs(f) < 1e-6, 1e-6, f); pos = f[s.F] > 0; cnt = pos.sum(1); V=[s.V]; UV=[s.UV]; W=[s.W]; FX=[s.flex]; F=[s.F[cnt==3]]; mt=[s.mat[cnt==3]]; n = len(s.V); cache = {}; ex = []
        def edge(a, b):
            nonlocal n
            k = (a,b) if a < b else (b,a)
            if k not in cache: cache[k] = n; ex.append((k[0],k[1],f[k[0]]/(f[k[0]]-f[k[1]]))); n += 1
            return cache[k]
        nf, nm = [], []
        for t in np.where((cnt==1)|(cnt==2))[0]:
            a, b, c = s.F[t]; p = pos[t]
            if cnt[t] == 1:
                while not f[a] > 0: a, b, c = b, c, a
                nf.append((a, edge(a,b), edge(a,c))); nm.append(s.mat[t])
            else:
                while f[a] > 0: a, b, c = b, c, a
                e1, e2 = edge(a,b), edge(a,c); nf += [(e1,b,c),(e1,c,e2)]; nm += [s.mat[t]]*2
        if ex:
            e = np.array([(x[0],x[1]) for x in ex]); t = np.array([x[2] for x in ex])[:,None]; L = lambda A: A[e[:,0]]*(1-t)+A[e[:,1]]*t
            V.append(L(s.V)); UV.append(L(s.UV)); W.append(L(s.W)); FX.append(L(s.flex[:,None])[:,0]); F.append(np.array(nf)); mt.append(np.array(nm))
        return M(np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(W), np.concatenate(mt), np.concatenate(FX)).compact()
    def split(s):
        """1->4 midpoint subdivision"""
        e = np.concatenate([s.F[:,[0,1]], s.F[:,[1,2]], s.F[:,[2,0]]]); es = np.sort(e, 1); u, inv = np.unique(es, axis=0, return_inverse=True); inv = inv.reshape(3,-1)+len(s.V); L = lambda A: np.concatenate([A, (A[u[:,0]]+A[u[:,1]])/2]); a,b,c = s.F.T; x,y,z = inv
        return M(L(s.V), np.concatenate([np.stack(k,1) for k in ((a,x,z),(x,b,y),(z,y,c),(x,y,z))]), L(s.UV), L(s.W), np.tile(s.mat,4), L(s.flex))
    def smooth(s, n=2, k=0.5, fix=None):
        key = np.round(s.V*20000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); m = inv.max()+1; V = np.zeros((m,3)); V[inv] = s.V; e = np.concatenate([s.F[:,[0,1]], s.F[:,[1,2]], s.F[:,[2,0]]]); e = inv[e]; e = np.concatenate([e, e[:,::-1]]); e = np.unique(e, axis=0); e = e[e[:,0]!=e[:,1]]; d = np.bincount(e[:,0], minlength=m)
        for _ in range(n): A = np.zeros((m,3)); np.add.at(A, e[:,0], V[e[:,1]]); A /= np.maximum(d,1)[:,None]; V = V+(A-V)*k*(d>0)[:,None]
        s.V = V[inv]; return s
    def offset(s, d): s.V = s.V+s.normals()*(d if np.isscalar(d) else np.asarray(d)[:,None]); return s
    def loops(s):
        key = np.round(s.V*20000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); f = inv[s.F]; e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); S = set(map(tuple, e)); nx = {}
        for a, b in S:
            if (b,a) not in S and a != b: nx.setdefault(a, []).append(b)
        out = []
        while nx:
            st = next(iter(nx)); lp = [st]; cur = st
            while cur in nx:
                b = nx[cur].pop(); 
                if not nx[cur]: del nx[cur]
                if b == st: break
                lp.append(b); cur = b
            if len(lp) > 8: out.append(first[np.array(lp)])
        return out
    def shell(s, th, lip=True):
        """give an open sheet visible thickness by folding its border inward"""
        N = s.normals(); parts = [s]
        for lp in s.loops():
            a = lp; b = np.roll(lp, -1); n = len(a); V = np.concatenate([s.V[a], s.V[a]-N[a]*th]); i = np.arange(n); j = (i+1)%n; F = np.concatenate([np.stack((j,i,i+n),1), np.stack((j,i+n,j+n),1)]); parts.append(M(V, F, np.concatenate([s.UV[a]]*2), np.concatenate([s.W[a]]*2), int(s.mat[0]), np.concatenate([s.flex[a]]*2)))
        return join(parts)
    def rims(s, r, mat, sides=6, flat=1.0, lift=0.0):
        N = s.normals(); return [tube(resample_closed(s.V[l]+N[l]*lift, max(16, int(per(s.V[l])/0.011))), r, mat, W=(s.V[l], s.W[l]), closed=True, sides=sides, flex=s.flex[l].mean()) for l in s.loops() if per(s.V[l]) > 0.08]
def per(P): return np.linalg.norm(np.roll(P,-1,0)-P, axis=1).sum()
def resample_closed(P, n):
    Q = np.vstack([P, P[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, d[-1], n, endpoint=False); R = np.stack([np.interp(t, d, Q[:,k]) for k in range(3)], 1)
    for _ in range(3): R = R*0.5+0.25*(np.roll(R,1,0)+np.roll(R,-1,0))
    return R
def join(ms):
    ms = [m for m in ms if m is not None and len(m.F)]; o = np.cumsum([0]+[len(m.V) for m in ms]); return M(np.concatenate([m.V for m in ms]), np.concatenate([m.F+k for m,k in zip(ms,o)]), np.concatenate([m.UV for m in ms]), np.concatenate([m.W for m in ms]), np.concatenate([m.mat for m in ms]), np.concatenate([m.flex for m in ms]), np.concatenate([m.normals() for m in ms]))
def near_weights(P, src):
    V, W = src; i = np.argmin(((P[:,None]-V[None])**2).sum(-1), 1) if len(V) < 6000 else np.array([np.argmin(((V-p)**2).sum(1)) for p in P]); return W[i]
def tube(P, r, mat, W=None, closed=False, sides=6, flex=0.0, prof=None, up=None, uvs=1.0):
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(r, (n,)) if np.ndim(r) == 0 else np.asarray(r); T = norm(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else norm(np.gradient(P, axis=0)); 
    if up is None:
        c = P.mean(0); U = norm(P-c) if closed else np.tile(np.array([0,1.0,0]), (n,1))
    else: U = np.asarray(up)
    bad = np.abs((U*T).sum(1)) > 0.95; U[bad] = [0.3,0.2,0.9]; U = norm(U-T*(U*T).sum(1,keepdims=True)); B = np.cross(T, U); a = np.arange(sides)/sides*2*np.pi; pu, pb = (1,1) if prof is None else prof
    V = (P[:,None]+ (U[:,None]*np.cos(a)[None,:,None]*pu+B[:,None]*np.sin(a)[None,:,None]*pb)*r[:,None,None]).reshape(-1,3); N = norm((U[:,None]*np.cos(a)[None,:,None]/pu+B[:,None]*np.sin(a)[None,:,None]/pb)).reshape(-1,3); F = []; m = n if closed else n-1; i = np.repeat(np.arange(m), sides); k = np.tile(np.arange(sides), m); i2 = (i+1)%n; k2 = (k+1)%sides
    A, B_, C, D = i*sides+k, i*sides+k2, i2*sides+k2, i2*sides+k; F = np.concatenate([np.stack((A,B_,C),1), np.stack((A,C,D),1)]); fn = np.cross(V[F[0,1]]-V[F[0,0]], V[F[0,2]]-V[F[0,0]])
    if np.dot(fn, N[F[0,0]]) < 0: F = F[:,::-1]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; UV = np.stack([np.tile(np.arange(sides)/sides, n), np.repeat(d*uvs, sides)], 1); w = None
    if W is not None: w = np.repeat(near_weights(P, W), sides, 0) if isinstance(W, tuple) else np.tile(W, (n*sides,1))
    return M(V, F, UV, w, mat, np.full(n*sides, flex) if np.ndim(flex) == 0 else np.repeat(flex, sides), N)
def bw(**k):
    w = np.zeros(NB)
    for b, v in k.items(): w[BONES.index(b)] = v
    return w/w.sum()
def lathe(prof, seg, mat, W, center=(0,0,0), axis=None, ell=(1,1), mod=None, closed_top=True):
    """prof: [(r,h)]; axis frame default y up. mod(theta, i)->(dr,dh)"""
    prof = np.array(prof, float); n = len(prof); th = np.arange(seg+1)/seg*2*np.pi; V = []; UV = []
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    for i, (r, h) in enumerate(prof):
        dr, dh = (0, 0) if mod is None else mod(th, i); rr = r+dr; V.append(np.stack([np.sin(th)*rr*ell[0], np.full(seg+1, h)+dh, np.cos(th)*rr*ell[1]], 1)); UV.append(np.stack([th/(2*np.pi)*max(prof[:,0])*6.28, np.full(seg+1, d[i])], 1))
    V = np.concatenate(V); UV = np.concatenate(UV); i = np.repeat(np.arange(n-1), seg); k = np.tile(np.arange(seg), n-1); a = i*(seg+1)+k; F = np.concatenate([np.stack((a,a+1,a+seg+2),1), np.stack((a,a+seg+2,a+seg+1),1)])
    if axis is not None: V = V@np.asarray(axis)
    m = M(V+np.asarray(center), F, UV, np.tile(W,(len(V),1)), mat); a = m.V[m.F]; ok = np.linalg.norm(np.cross(a[:,1]-a[:,0], a[:,2]-a[:,0]), axis=1) > 1e-10; m.F = m.F[ok]; m.mat = m.mat[ok]; return m
def frame(up, fwd): up = norm(np.asarray(up,float)); f = np.asarray(fwd,float); f = norm(f-up*np.dot(f,up)); r = np.cross(up, f); return np.stack([r, up, f])
def sphere(c, r, mat, W, seg=10, rings=6, sc=(1,1,1), axis=None): a = np.linspace(-np.pi/2, np.pi/2, rings+1); m = lathe([(max(1e-5,np.cos(x)*r), np.sin(x)*r) for x in a], seg, mat, W, (0,0,0)); m.V *= np.array(sc); m.V = (m.V if axis is None else m.V@axis)+np.asarray(c); return m
class BVH:
    def __init__(s, m): s.m = m; s.t = BVHTree.FromPolygons([Vector(v) for v in m.V], [tuple(map(int,f)) for f in m.F])
    def ray(s, o, d, L=5): h = s.t.ray_cast(Vector(o), Vector(d), L); return None if h[0] is None else (np.array(h[0]), np.array(h[1]), h[2])
    def near(s, p): h = s.t.find_nearest(Vector(p)); return np.array(h[0]), np.array(h[1]), h[2]
    def ring(s, c, up, fwd, n, h=lambda th: 0*th, R=0.6, off=0.004):
        """points on the body around axis `up` through c; h(theta) shifts along the axis"""
        A = frame(up, fwd); th = np.arange(n)/n*2*np.pi; H = h(th); P = []; Wt = []
        for t, hh in zip(th, H):
            d = np.array([np.sin(t), 0, np.cos(t)])@A; o = np.asarray(c)+A[1]*hh; q = s.ray(o+d*R, -d, R)
            if q is None: P.append(P[-1] if P else o+d*0.05); Wt.append(Wt[-1] if Wt else s.m.W[0]); continue
            P.append(q[0]+q[1]*off); Wt.append(s.m.W[s.m.F[q[2]][0]])
        return np.array(P), np.array(Wt)
