"""Procedural PBR textures. Everything here is synthesised (no photo sources)."""
import numpy as np, cv2, sys, os
from mh import *
from geo import norm, sstep
OUT = sys.argv[1] if len(sys.argv) > 1 else '../../assets/3d'
rng = np.random.default_rng(7)
def fbm(n, beta=1.0, lo=1, hi=1e9, seed=0, ax=1.0, ay=1.0):
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((n,n))); ky = np.fft.fftfreq(n)[:,None]*n*ay; kx = np.fft.rfftfreq(n)[None]*n*ax; k = np.hypot(kx,ky); k[0,0] = 1e9; f *= k**-beta*(k >= lo)*(k <= hi); x = np.fft.irfft2(f, s=(n,n)); return (x-x.mean())/x.std()
def wblur(a, s): p = int(s*4)+1; return cv2.GaussianBlur(np.pad(a, p, mode='wrap').astype(np.float32), (0,0), s)[p:-p,p:-p]
def worley(n, cnt, seed, k=2):
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); P = r.random((cnt,2)); Q = np.concatenate([P+[i,j] for i in (-1,0,1) for j in (-1,0,1)]); g = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1,2)+.5)/n; d, i = cKDTree(Q).query(g, k=k); return d.reshape(n,n,k), (i%cnt).reshape(n,n,k)
def nrm(h, s): dx = (np.roll(h,-1,1)-np.roll(h,1,1))*s; dy = (np.roll(h,-1,0)-np.roll(h,1,0))*s; v = np.stack([-dx, dy, np.ones_like(h)], -1); return v/np.linalg.norm(v, axis=-1, keepdims=True)
def ao(h, s, k): return np.clip(1-np.maximum(0, wblur(h,s)-h)*k, 0.25, 1)
u8 = lambda a: np.clip(a*255+.5, 0, 255).astype(np.uint8)
def save(name, rgb, q=86): cv2.imwrite(f'{OUT}/{name}.webp', u8(rgb)[...,::-1], [cv2.IMWRITE_WEBP_QUALITY, q]); print(name, os.path.getsize(f'{OUT}/{name}.webp')//1024, 'KB')
def layers(n=512):
    X, Y = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); L = []
    def lay(alb, rough, metal, h, s): L.append((np.stack([alb, rough, metal], -1), nrm(h, s)))
    tw = 2*np.pi
    # 0 handloom cloth
    k = 64; wa = np.abs(np.sin(X*k*np.pi)); wb = np.abs(np.sin(Y*k*np.pi)); ck = (np.floor(X*k)+np.floor(Y*k))%2; h = np.where(ck > 0, wa*0.6+0.4, wb*0.6+0.4)*(0.9+0.1*fbm(n,.5,1,60,1,ax=.1)); lay(0.80+0.10*h+0.05*fbm(n,1.2,1,30,2), np.full((n,n),0.86), 0*X, h, 1.2)
    # 1 brocade: gold buti motifs on silk
    b = 0*X; 
    for oy, ox in ((0.25,0.25),(0.75,0.75),(0.25,0.75),(0.75,0.25)):
        dx, dy = X-ox, Y-oy; r = np.hypot(dx,dy); a = np.arctan2(dx,dy); pet = 0.078*(0.62+0.38*np.cos(a*8)**2); b = np.maximum(b, (r < pet)*(r > pet*0.35)*1.0); b = np.maximum(b, (np.abs(r-0.105) < 0.006)*1.0); b = np.maximum(b, (r < 0.016)*1.0)
    for oy, ox in ((0,0),(0.5,0.5),(0,0.5),(0.5,0)):
        for sx in (-1,0,1):
            for sy in (-1,0,1): r = np.hypot(X-ox-sx,Y-oy-sy); b = np.maximum(b, (r < 0.022)*1.0)
    b = wblur(b, 0.8); h = np.where(ck > 0, wa, wb)*0.35+b*1.3; lay(0.72+0.08*h+b*0.6, 0.66-0.28*b, b, h, 1.5)
    # 2 repousse gold: scrolling creeper
    b = 0*X
    for i in range(2):
        for j in range(2):
            for sx in (-1,0,1):
                for sy in (-1,0,1):
                    cx, cy = (i+.5)/2+sx, (j+.5)/2+sy; dx, dy = X-cx, Y-cy; r = np.hypot(dx,dy); sg = 1 if (i+j)%2 else -1; a = np.arctan2(dy,dx*sg); sp = np.abs(((r/0.05-a/tw)%1)-.5)*0.05; b = np.maximum(b, np.where((r < 0.175)&(r > 0.02), np.exp(-((0.025-sp)/0.007)**2), 0)); b = np.maximum(b, np.exp(-(r/0.022)**4))
                    pr = 0.215*(0.86+0.14*np.cos(a*6)); b = np.maximum(b, np.exp(-((r-pr)/0.0075)**2)*0.9)
    bead = np.exp(-((((X*16)%1-.5)**2+((Y*16)%1-.5)**2)/0.05))*(np.abs(((Y*2+.03)%1)-.03) < .032); b = np.maximum(b, bead); h = b+0.05*fbm(n,.8,4,90,3); a_ = ao(h, 5, 0.9); lay(0.55+0.45*a_*(0.6+0.4*b), 0.42-0.20*b+0.05*fbm(n,.8,2,60,4)+0.18*(1-a_), 0*X+1, h, 2.4)
    # 3 worn polished gold
    h = fbm(n,1.0,6,40,5)*0.25; sc = fbm(n,.3,10,250,6,ax=.06); lay(0.92+0.03*h, np.clip(0.26+0.06*fbm(n,1.2,2,40,8)+0.05*np.maximum(0,sc-1), .1, .7), 0*X+1, h+0.02*sc, 0.9)
    # 4 leather
    d, _ = worley(n, 1500, 9); cr = np.clip((d[...,1]-d[...,0])*28, 0, 1); h = cr**.6+0.2*fbm(n,1,2,30,10); lay(0.62+0.26*cr+0.08*fbm(n,1.3,1,20,11), 0.72-0.18*cr, 0*X, h, 1.1)
    # 5 hair strands (length runs along v)
    st = fbm(n,.35,3,250,12,ax=1,ay=22); h = st*0.35; lay(np.clip(0.62+0.20*st,.2,1), np.clip(0.46-0.05*st,.25,.8), 0*X, h, 1.6)
    # 6 lamellar scales
    r_, c_ = 12, 10; best = np.zeros((n,n))-9; al = np.ones((n,n))*.3; rs = np.random.default_rng(3).random((r_*2,c_*2))
    for row in range(-1, r_+2):
        yv = Y*r_-row; off = 0.5*(row%2); xv = X*c_-off; ci = np.floor(xv); xf = xv-ci-.5; ins = (np.abs(xf) < 0.46)&(yv > 0)&(yv < 1.55-1.9*np.maximum(0,np.abs(xf)-.1)**1.6-0.0); hh_ = 1.0-0.62*yv*0.0+yv*0.55-0.9*xf*xf; m = ins; best = np.where(m, hh_*0.7+0.3, best); al = np.where(m, 0.72+0.28*rs[row%r_, (ci.astype(int)%c_)], al)
        ho = ((xf)**2+((yv-0.28)*0.8)**2) < 0.006; best = np.where(m&ho, 0, best)
    h = np.maximum(best, 0); a_ = ao(h, 4, 0.8); lay(al*(0.45+0.55*a_), 0.42+0.25*(1-a_)+0.05*fbm(n,1,2,50,14), 0*X+0.92, h, 2.2)
    # 7 battle-worn steel
    sc = fbm(n,.3,10,250,15,ay=.05); ru = np.clip(fbm(n,1.3,2,60,16)-1.0,0,1); lay(0.82-0.35*ru, np.clip(0.30+0.05*sc+0.35*ru,.15,.9), 1-0.7*ru, 0.05*sc+0.2*fbm(n,1,4,60,17), 0.8)
    # 8 wood
    g = fbm(n,.7,2,200,18,ay=14); lay(0.62+0.13*g, 0.66-0.04*g, 0*X, g*0.4, 1.1)
    A = np.concatenate([l[0] for l in L]); N = np.concatenate([np.stack([l[1][...,0]*.5+.5, l[1][...,1]*.5+.5, l[1][...,2]], -1) for l in L]); save('mat_arm', A, 80); save('mat_nrm', N, 82)
def ground(n=1024):
    base = fbm(n,1.5,1,12,21); mid = fbm(n,1.15,8,80,22); fine = fbm(n,.6,60,500,23); d, _ = worley(n, 190, 24); w = fbm(n,1.2,4,60,25)*0.004; cr = np.clip((d[...,1]-d[...,0]+w)*60, 0, 1); crm = sstep(0.1, 1.2, base+0.3*mid); cr = 1-(1-cr)*crm
    h = base*0.25+mid*0.16+fine*0.05+cr*0.35; alb = np.ones((n,n,3))*np.array([.62,.60,.58]); alb *= (1+0.10*base+0.09*mid+0.05*fine)[...,None]; alb *= (0.55+0.45*cr)[...,None]; ro = 0.90-0.03*mid
    r = np.random.default_rng(26); yy, xx = np.mgrid[0:n,0:n]
    for i in range(1500):
        R = 1.6+abs(r.standard_normal())*3.2+(r.random() < .05)*r.uniform(4,10); cx, cy = r.integers(0,n,2); m = int(R*1.6)+2; ys = np.arange(cy-m,cy+m+1); xs = np.arange(cx-m,cx+m+1); a = r.uniform(0,3.14); e = r.uniform(.6,1); dx = np.arange(-m,m+1)[None]; dy = np.arange(-m,m+1)[:,None]; u = dx*np.cos(a)+dy*np.sin(a); v = (-dx*np.sin(a)+dy*np.cos(a))/e; q = (np.abs(u)**2.4+np.abs(v)**2.4)**(1/2.4)/R; dome = np.sqrt(np.clip(1-q*q,0,1)); I = np.ix_(ys%n, xs%n); mk = q < 1
        sh = np.clip(1.35-q,0,.35)/.35*(~mk); alb[I] *= (1-0.35*sh)[...,None]; h[I] = np.where(mk, h[I]*.3+dome*min(1.6,R*.16)+0.15, h[I]); t = np.array([1,.97,.92])*r.uniform(.6,1.25) if r.random() < .8 else np.array([1.1,.85,.7]); alb[I] = np.where(mk[...,None], .55*t*(0.8+.2*dome[...,None])*(1+.06*fine[I][...,None]), alb[I]); ro[I] = np.where(mk, .72, ro[I])
    for i in range(420):  # straw, splinters
        cx, cy = r.uniform(0,n,2); a = r.uniform(0,6.28); L = r.uniform(8,26); t = np.linspace(0,1,int(L*2)); bx = (cx+np.cos(a)*L*t+3*np.sin(t*3)).astype(int)%n; by = (cy+np.sin(a)*L*t).astype(int)%n; h[by,bx] += .35; alb[by,bx] = np.array([.80,.72,.52])*r.uniform(.7,1.1)
    a_ = ao(h, 6, 0.7)*ao(h, 2, .5); alb *= a_[...,None]; N = nrm(h, 2.2); save('ground_alb', alb, 80); hm = (h-h.min())/(h.max()-h.min()); save('ground_nrh', np.stack([N[...,0]*.5+.5, N[...,1]*.5+.5, np.clip(wblur(hm,1),0,1)], -1), 82)
def skin(n=1024):
    b = Body(macro(1,.05), 1.84); V = b.V; f = [x for x, g in zip(b.F, b.G) if g == 'body']; t = [x for x, g in zip(b.FT, b.G) if g == 'body']; pos = np.zeros((n,n,3), np.float32); hit = np.zeros((n,n), bool); T = np.c_[b.T[:,0], 1-b.T[:,1]]*n
    for q, w in zip(f, t):
        for tri in ((0,1,2),(0,2,3)):
            P = T[[w[i] for i in tri]]; A = V[[q[i] for i in tri]]; lo = np.floor(P.min(0)-1.2).astype(int); hi = np.ceil(P.max(0)+1.2).astype(int); lo = np.maximum(lo,0); hi = np.minimum(hi,n-1); gx, gy = np.meshgrid(np.arange(lo[0],hi[0]+1)+.5, np.arange(lo[1],hi[1]+1)+.5); a, b_, c = P; D = (b_[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b_[1]-a[1])
            if abs(D) < 1e-9: continue
            u = ((gx-a[0])*(c[1]-a[1])-(c[0]-a[0])*(gy-a[1]))/D; v = ((b_[0]-a[0])*(gy-a[1])-(gx-a[0])*(b_[1]-a[1]))/D; tol = 1.3/np.sqrt(abs(D)); m = (u > -tol)&(v > -tol)&(u+v < 1+tol); s = np.s_[lo[1]:hi[1]+1, lo[0]:hi[0]+1]; pt = A[0]+(A[1]-A[0])*u[...,None]+(A[2]-A[0])*v[...,None]; inn = (u >= 0)&(v >= 0)&(u+v <= 1); wr = inn|(m&~hit[s]); pos[s][wr] = pt[wr]; hit[s] |= m
    x, y, z = pos[...,0], pos[...,1], pos[...,2]; ax = np.abs(x); H = b.head; top = 1.84; mask = lambda k: cv2.resize(cv2.imread(f'{MPFB}/textures/mpfb_{k}.jpg',0), (n,n), interpolation=cv2.INTER_AREA)/255.
    g = lambda d, s: np.exp(-(d/s)**2); eyeL = np.mean([V[i] for q in b.groups['helper-l-eye'] for i in q], 0); eR = eyeL[2]; face = (y > 1.58)&(z > 0.02)
    lips, are, fn, tn = mask('lips'), mask('aureolae'), mask('fingernails'), mask('toenails'); lips = lips if lips[hit].mean() < .5 else 1-lips; are = are if are[hit].mean() < .5 else 1-are; fn = fn if fn[hit].mean() < .5 else 1-fn; tn = tn if tn[hit].mean() < .5 else 1-tn
    n1, n2, n3 = fbm(n,1.3,2,14,31), fbm(n,.9,40,160,32), fbm(n,.3,80,500,33); al = np.ones((n,n,3))*0.86*(1+.022*n1+.011*n2+.008*n3)[...,None]
    def tint(m, c): nonlocal al; al = al*(1-m[...,None])+al*np.array(c)*m[...,None]
    nose = np.array([0, eyeL[1]-0.045, z[face].max()]); tint(np.clip(.65*g(np.linalg.norm(pos-nose,axis=-1),.022)+.5*face*g(np.hypot(ax-.047,y-(eyeL[1]-.045)),.024),0,1), (1.06,.84,.80))
    for s in ('_l','_r'):
        for j, r in (('lowerarm',.045),('calf',.06),('hand',.05)): p = H[j+s]; back = (z < p[2]) if j != 'calf' else (z > p[2]); tint(np.clip(.55*g(np.linalg.norm(pos-p,axis=-1),r)*back,0,1), (.90,.74,.70))
        h = H['hand'+s]; tint(np.clip(.45*(np.linalg.norm(pos-h,axis=-1) < .2)*g(np.linalg.norm(pos-h,axis=-1)-.10,.05),0,1), (.98,.80,.76))
    tint(np.clip(.5*(y < .1)*g(y,.05),0,1), (.85,.75,.68)); tint(lips*.85, (.92,.58,.54)); tint(are*.8, (.70,.50,.45)); tint(np.maximum(fn,tn)*.7, (1.12,1.0,.98)); under = (y < eyeL[1])*g(np.hypot((ax-eyeL[0])*.8,(y-(eyeL[1]-.014))*1.6),.017)*face; tint(np.clip(under*.4,0,1), (.80,.66,.66)); tint(np.clip(.35*(y < 1.58)*(y > 1.50)*(z > 0),0,1)*.5, (.9,.82,.78))
    # kajal + brows + scalp + stubble
    ed = np.hypot((ax-eyeL[0])/.0165, (y-eyeL[1])/.0090); kaj = face*g(ed-1.05,.30)*(z > eR-.004)*.85; bu = (ax-.010)/.047; by = eyeL[1]+.0185+.0065*np.sin(np.clip(bu,0,1)*2.4)-.004*np.clip(bu-.6,0,1); bw_ = .0064*(1-.55*np.clip(bu,0,1)); st = .75+.25*np.sin((ax*900+y*1400)+n2*1.5); brow = face*sstep(-.02,.12,bu)*(1-sstep(.85,1.05,bu))*g((y-by)/bw_,1.0)*st*(z > .04)
    hh = .235; hc = np.array([0, top-hh*.43, H['head'][2]-.005]); q = pos-hc; fz = sstep(-.035,.075,q[...,2]); lim = (-.075+.125*fz)-.03*np.exp(-((q[...,2]-.022)/.014)**2)*(ax > .05); sc = sstep(-.006,.012,q[...,1]-lim)*(y > 1.56); nz = np.array([0, eyeL[1]-.045, 0]); lipY = eyeL[1]-.045-.031; stb = face*sstep(lipY+.018+np.maximum(0,ax-.045)*1.2, lipY+.004+np.maximum(0,ax-.045)*1.2, y)*(1-lips)*sstep(1.555,1.60,y); stb = stb*(1-.6*g(np.hypot(ax,y-(lipY-.018))/.012,1.))
    til = face*(np.clip(1-np.abs(x)/(.0042*np.clip(1-(y-eyeL[1]-.012)/.045,.25,1)),0,1) > .15)*(y > eyeL[1]+.014)*(y < eyeL[1]+.050); hair = np.clip(np.maximum.reduce([kaj, np.clip(brow*1.9,0,1), sc]),0,1)
    fill = lambda a: np.where(hit[...,None] if a.ndim == 3 else hit, a, (a[hit].mean(0)))
    save('skin_alb', fill(np.clip(al,0,1)), 84); save('skin_msk', np.stack([np.where(hit,hair,0), np.where(hit,stb*(.75+.25*np.clip(n3,-1,1)),0), np.where(hit,wblur(til.astype(float),.8),0)], -1), 86)
    # height: pores, abdomen, veins
    fr = (z > .02)*(ax < .11)*(y > H['spine_01'][1]-.03)*(y < H['spine_03'][1]+.12); W0 = H['spine_01'][1]; gr = g(x,.006)*sstep(W0+.17,W0+.10,y)*0+g(x,.007); ro = sum(g(y-(W0+k)-.012*ax/.06,.0065)*(ax < .075) for k in (.045,.105,.163)); sd = g(ax-.078+.02*(y-W0-.1),.010); ab = -1.0*fr*(gr*.9+ro*.75+sd*.7); ab = cv2.GaussianBlur(ab.astype(np.float32),(0,0),5.0)*3.4
    vn = np.abs(fbm(n,1.5,3,24,35)); arm = np.zeros((n,n))
    for s in ('_l','_r'): a_, e_ = H['lowerarm'+s], H['hand'+s]; tt = ((pos-a_)@(e_-a_))/((e_-a_)@(e_-a_)); d = np.linalg.norm(pos-(a_+np.clip(tt,0,1)[...,None]*(e_-a_)),axis=-1); arm = np.maximum(arm, (d < .08)*sstep(-.6,.2,tt)*sstep(1.7,1.1,tt))
    h = ab*1.0+arm*np.exp(-(vn/.07)**2)*.35+.020*n3+.016*n2+brow*.3*st*0+brow*.15; N = nrm(np.where(hit,h,0), 1.5); N[~hit] = (0,0,1); save('skin_nrm', np.stack([N[...,0]*.5+.5, N[...,1]*.5+.5, fill(np.clip(.50+.02*n2+.10*stb-.14*lips-.10*face*g(ax,.02)+.015*n3,0,1))], -1), 84)
if __name__ == '__main__': os.makedirs(OUT, exist_ok=True); [f() for k, f in (("layers", layers), ("ground", ground), ("skin", skin)) if len(sys.argv) < 3 or k in sys.argv[2:]]
