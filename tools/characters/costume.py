"""Builds the wardrobe on a body: every part is a separate, toggleable index range."""
import numpy as np
from geo import *
from mh import *
SKIN, CLOTH, CLOTH2, ARMOR, GOLD, LEATHER, HAIR, WHITE, IRIS, GEM, SCALE, WOOD, STEEL = range(13)
def tri(faces): return np.array([t for f in faces for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f) == 4 else (tuple(f),))])
def build(body, seed=1, elder=False):
    rng = np.random.default_rng(seed); V, W, T = body.V, body.WM, body.T; P = {}; H = body.head; S = body.height_scale if hasattr(body,'height_scale') else 1
    def grab(g):  # split on uv so every vertex has one uv
        fs, ft = zip(*[(f, t) for f, t, gg in zip(body.F, body.FT, body.G) if gg in g]); f = tri(fs); t = tri(ft); u, inv = np.unique(np.stack([f.reshape(-1), t.reshape(-1)], 1), axis=0, return_inverse=True); return M(V[u[:,0]], inv.reshape(-1,3), np.c_[T[u[:,1],0], 1-T[u[:,1],1]], W[u[:,0]], SKIN)
    skin = grab(('body',)); tights = grab(('helper-tights',)); skirt = grab(('helper-skirt',)); bv = BVH(skin); wt = (skin.V, skin.W)
    ix = BONES.index; y = lambda b: H[b][1]; yW, yP, yN, ySh = y('spine_01'), y('pelvis'), y('neck_01'), y('upperarm_l'); top = skin.V[:,1].max(); hh = 0.235*(top/1.84)
    armw = lambda m: sum(m.W[:,ix(b+s)] for b in ('upperarm','lowerarm','hand') for s in ('_l','_r')); headw = lambda m: m.W[:,ix('head')]
    cyl = lambda m, k=1: np.c_[np.arctan2(m.V[:,0], m.V[:,2]+0.02)*0.17*k, m.V[:,1]*k]
    def along(m, b, s, e=None): a = H[b+s]; e = H[{'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot'}[b]+s] if e is None else e; d = e-a; return (m.V-a)@d/(d@d)
    # ---- body: cut into pieces so covered skin can be dropped
    zf = skin.V[:,2]; hipcut = yP+0.045
    under = np.minimum(hipcut-skin.V[:,1], skin.V[:,1]-(y('calf_l')+0.17))   # under the dhoti
    under = np.where(armw(skin) > 0.25, -1, under); vis = skin.clip(-under)
    tors = np.minimum.reduce([vis.V[:,1]-(yW+0.0), (ySh+0.0)-vis.V[:,1], 0.165*S-np.abs(vis.V[:,0])]); tors = np.where(armw(vis) > 0.55, -1, tors)
    P['torso'] = vis.clip(tors); rest = vis.clip(-tors); P['body'] = rest
    # ---- eyes
    eye = []
    for s, g in ((1,'helper-l-eye'),(-1,'helper-r-eye')):
        e = grab((g,)); c = (e.V.min(0)+e.V.max(0))/2; R = (e.V[:,2].max()-c[2]); W1 = bw(head=1); d = norm(np.array([-0.02*s, -0.03, 1])); A = frame(np.cross(d,[1,0,0]), d); fr = frame([0,1,0], d)
        ax = np.stack([fr[0], fr[2], -fr[1]])  # lathe axis -> look direction
        prof = lambda a0, a1, n, r: [(max(1e-5,np.sin(a)*r), np.cos(a)*r) for a in np.linspace(a0, a1, n)]
        for a0, a1, r, mt in ((0.52,2.2,R,WHITE),(0,0.54,R*1.012,IRIS)): m = lathe(prof(a0,a1,7,r)[::-1], 16, mt, W1, c, ax); m.UV[:] = np.c_[np.repeat(np.linspace(a1,a0,7)/0.54, 17), np.zeros(7*17)]; eye.append(m)
    P['eyes'] = join(eye)
    # ---- dhoti: pleated, knee length, gold hem
    def dhoti(ylen, mat, pleat=1.0, off=0.0):
        m = skirt.split(); m.V[:,1] = np.where(m.V[:,1] > yW+0.02, yW+0.02, m.V[:,1]); m = m.clip(m.V[:,1]-ylen).split(); th = np.arctan2(m.V[:,0], m.V[:,2]); k = sstep(yW, ylen, m.V[:,1]); r = np.hypot(m.V[:,0], m.V[:,2])
        fr = np.exp(-(th/0.42)**2); a = 0.004+0.016*k; ph = np.sin(th*26+np.sin(m.V[:,1]*9)*0.6)*(1-fr)+np.sin(th*44)*fr*0.8
        d = off+a*ph*pleat+fr*0.022*k+0.006; drag = 0.012*np.sin(m.V[:,1]*38+np.abs(th)*5)*np.exp(-((np.abs(th)-1.4)/0.7)**2)*(1-k)
        rad = np.c_[np.sin(th), 0*th, np.cos(th)]; m.V = m.V+rad*(d+drag)[:,None]; m.V[:,1] -= fr*k*0.05-0.03*k*np.exp(-((np.abs(th)-1.57)/0.5)**2); m.UV = np.c_[th*0.24, m.V[:,1]]; m.flex = k*0.8; m.mat[:] = mat
        # split legs weight evenly in front so strides open the cloth instead of tearing it
        hem = m.V[:,1]-(ylen+0.045-0.05*0+(-fr*0.05+0.03*np.exp(-((np.abs(th)-1.57)/0.5)**2))); a_ = m.clip(hem); b_ = m.clip(-hem); b_.offset(0.002); b_.mat[:] = GOLD; return join([a_, b_])
    P['dhoti'] = dhoti(y('calf_l')+0.02, CLOTH); P['dhoti_long'] = dhoti(y('foot_l')+0.13, CLOTH, 1.2)
    # ---- waist: folded sash, gold belt, buckle, hanging pallu
    cW = np.array([0,yW-0.025,0.0]); bs = BVH(join([P['torso'], P['body'].clip(0.35-armw(P['body'])), P['dhoti']])); w_ = lambda P_: near_weights(P_, wt)
    def band(c, up, fwd, hts, offs, mat, n=48, h=lambda t: 0*t, bvh=None):
        R_ = [(bvh or bs).ring(np.asarray(c)+frame(up,fwd)[1]*hh_, up, fwd, n, h, off=o) for hh_, o in zip(hts, offs)]; Pn = np.array([resample_closed(r[0], n) for r in R_]); k = len(hts); VV = Pn.reshape(-1,3); Wt = np.concatenate([near_weights(r[0], wt) for r in R_]); i = np.repeat(np.arange(k-1), n); j = np.tile(np.arange(n), k-1); a = i*n+j; b = i*n+(j+1)%n; F = np.concatenate([np.stack((a,b,b+n),1), np.stack((a,b+n,a+n),1)])
        d = per(Pn[0]); return M(VV, F, np.stack([np.tile(np.arange(n)/n*d, k), np.repeat(np.cumsum(np.r_[0,np.abs(np.diff(hts))]), n)], 1), Wt, mat)
    up, fw = [0,1,0], [0,0,1]
    P['sash'] = join([band(cW, up, fw, [-0.055,-0.045,-0.03,-0.01,0.01,0.03,0.045,0.055], [0.0,0.016,0.02,0.015,0.02,0.015,0.018,0.0], CLOTH2, 56, lambda t: 0.012*np.sin(t*2))]+[M(*_strip(bs, x0, yW-0.05, L, wd, rng), None, None, CLOTH2) for x0, L, wd in ()])
    fr, nr = [], None
    def hang(x0, L, wd, z0=0.03, mat=CLOTH2):  # hanging cloth end with folds
        n, k = 12, 7; q = bs.ray([x0, yW-0.03, 0.8], [0,0,-1]); z = q[0][2]+0.022; vs = []; uv = []; fx = []
        for i in range(n+1):
            t = i/n; 
            for j in range(k): u = j/(k-1)-0.5; vs.append([x0+u*wd*(0.55+0.6*t)+0.02*t*np.sign(x0), yW-0.02-L*t, z+0.012*np.cos(u*19)+0.05*t**0.8+0.012]); uv.append([u*wd, t*L]); fx.append(t*0.9)
        F = [(i*k+j, i*k+k+j, i*k+j+1) for i in range(n) for j in range(k-1)]+[(i*k+j+1, i*k+k+j, i*k+k+j+1) for i in range(n) for j in range(k-1)]; vs = np.array(vs); t = np.repeat(np.arange(n+1)/n, k); W0 = np.stack([bw(pelvis=1)]*len(vs)); s = '_l' if x0 >= 0 else '_r'; W0 = W0*(1-0.6*t)[:,None]+(bw(**{'thigh_l':.5,'thigh_r':.5}) if abs(x0) < .04 else bw(**{'thigh'+s:1}))*(0.6*t)[:,None]
        m = M(vs, F, uv, W0, mat, fx); hem = m.V[:,1]-(yW-0.02-L+0.035); a = m.clip(hem); b = m.clip(-hem); b.mat[:] = GOLD; m = join([a,b]); bk = M(m.V-m.normals()*0.004, m.F[:,::-1], m.UV, m.W, m.mat, m.flex); return join([m, bk])
    P['sash'] = join([P['sash'], hang(0.0, 0.44, 0.14), hang(0.115, 0.34, 0.07)])
    gemd = lambda c, n, r, w, mat=GEM, k=0.55: sphere(c, r, mat, w, 10, 5, axis=None, sc=(1,1,1)) if n is None else M(*_disc(c, n, r, k), np.tile(w,(1,1)).repeat(_disc_n,0), mat)
    def boss(c, n, r, w, gem=True):  # ornament: gold rosette with a gem
        A = frame(n, [0,1,0.01] if abs(n[1]) < 0.9 else [0,0,1]); o = [lathe([(r,-0.004),(r*1.02,0.003),(r*0.86,0.007),(r*0.7,0.004),(r*0.62,0.008),(0.0001,0.009)], 20, GOLD, w, c, A, mod=lambda th, i: (r*0.07*np.cos(th*8)*(i < 3), 0))]
        if gem: o.append(lathe([(r*0.42,0.006),(r*0.38,0.012),(r*0.2,0.017),(0.0001,0.018)], 12, GEM, w, c, A))
        return join(o)
    def at(o, d, off=0.0, bvh=None): q = (bvh or bs).ray(o, d); return q[0]+q[1]*off, q[1]
    bcl = BVH(join([bs.m, P['sash']])); c, n = at([0,yW-0.02,0.8],[0,0,-1], 0.02, BVH(P['sash']))
    P['belt'] = join([band(cW, up, fw, [-0.024,-0.02,-0.008,0.008,0.02,0.024], [0.014,0.026,0.028,0.028,0.026,0.014], ARMOR, 56), band(cW, up, fw, [0.018,0.022,0.028,0.032], [0.02,0.032,0.032,0.02], GOLD, 56), band(cW, up, fw, [-0.032,-0.028,-0.022,-0.018], [0.02,0.032,0.032,0.02], GOLD, 56), boss(c+n*0.014, n, 0.042, bw(pelvis=1,spine_01=1))])
    # ---- cuirass
    t = tights.split(); t.UV = cyl(t); aw = armw(t); x, yy, z = t.V.T; collar = yN-0.055-0.05*sstep(0.0,0.10,z)*np.exp(-(x/0.09)**2)+0.02*sstep(0.02,-0.06,z)
    def torso_shell(lo, hi, armhole, off, mat, th=0.012, sm=3):
        f = np.minimum.reduce([yy-lo, hi-yy, armhole-np.abs(x), 0.5-aw]); m = t.clip(f); m.smooth(sm, 0.45); m.offset(off); m.mat[:] = mat; return m
    ah = np.where(yy < ySh-0.17, 9, H['upperarm_l'][0]*0.76+0.35*np.clip(ySh-0.10-yy,0,1))
    brk = yW+0.155-0.035*np.exp(-(x/0.07)**2)
    chest = torso_shell(brk, collar, ah, 0.022, ARMOR, sm=26); belly = torso_shell(yW-0.02, brk+0.03, ah, 0.009, SCALE)
    m1 = chest.shell(0.014); tr = chest.rims(0.0065, GOLD); c, n = at([0,yW+0.29,0.8],[0,0,-1], 0.0, BVH(chest))
    bc = BVH(chest); filig = []
    for s in (-1,1):  # raised breast scroll-work
        for r0, tw in ((0.052,1.0),(0.03,1.0)):
            pts = [];
            for a in np.linspace(0, 4.6, 26): px, py = s*(0.088+np.cos(a)*r0*(1-a*0.09)), yW+0.265+np.sin(a)*r0*(1-a*0.09); q = bc.ray([px,py,0.8],[0,0,-1]); pts.append(q[0]+q[1]*0.001)
            filig.append(tube(np.array(pts), np.linspace(0.0052,0.0022,26), GOLD, W=wt, sides=5))
    P['cuirass'] = join([m1, belly]+tr+[boss(c, n, 0.05, near_weights(c[None], wt)[0])])
    up_ch = torso_shell(yW+0.20-0.05*np.exp(-(x/0.05)**2), collar, ah, 0.021, ARMOR, sm=26); P['breastplate'] = join([up_ch.shell(0.012)]+up_ch.rims(0.006, GOLD)+[boss(c, n, 0.045, near_weights(c[None], wt)[0])])
    # leather jerkin with scales for the rank and file
    jk = torso_shell(yW-0.02, collar-0.01, ah-0.012, 0.012, SCALE); P['jerkin'] = join([jk.shell(0.01)]+jk.rims(0.006, LEATHER))
    # baldric + shoulder strap (Abhimanyu keeps a bare chest)
    dn = norm(np.array([0.72,1,0])); 
    def strap(sgn, wdt, mat, off=0.006):
        nrm = norm(np.array([sgn*0.80,-0.60,0.0])); d = (t.V-np.array([0,yW+0.225,0]))@nrm; f = np.minimum.reduce([wdt-np.abs(d), 0.62-aw, ySh+0.10-yy, yy-(yW-0.03)]); m = t.clip(f); m.smooth(2,.4); m.offset(off); m.mat[:] = mat; m.UV = np.c_[d[:0].sum()*0+m.V[:,1]*1.2, (m.V-np.array([0,yW+.225,0]))@nrm]; return m
    st = strap(1, 0.036, ARMOR, 0.008); c2, n2 = at([0.0,yW+0.225,0.8],[0,0,-1], 0.008); P['baldric'] = join([st.shell(0.006)]+st.rims(0.0045, GOLD)+[boss(c2, n2, 0.036, near_weights(c2[None], wt)[0])])
    # ---- shoulders
    sk2 = skin.clip(armw(skin)-0.02).split()
    for s, nm in (('_l','pauldron_l'),('_r','pauldron_r')):
        sg = 1 if s == '_l' else -1; a = along(sk2, 'upperarm', s); side = np.where(sk2.V[:,0]*sg > 0, 1.0, -1.0); ax = norm(H['lowerarm'+s]-H['upperarm'+s]); upv = np.array([0,1,0.0]); upv = norm(upv-ax*(upv@ax)); hgt = (sk2.V-H['upperarm'+s])@upv; ps = []
        for k, (a0, a1, off) in enumerate(((0.26,0.50,0.013),(0.10,0.36,0.021),(-0.13,0.21,0.030))):
            f = np.minimum.reduce([(a-a0)*0.3, (a1+0.05*np.cos(np.clip(hgt*20,-3,3))*0-a)*0.3, hgt+0.030-0.012*k, side]); m = sk2.clip(f); 
            if len(m.F) < 10: continue
            m.smooth(6,.5); m.offset(off); m.mat[:] = ARMOR; m.UV = np.c_[(m.V-H['upperarm'+s])@np.cross(ax,upv), (m.V-H['upperarm'+s])@ax]; ps += [m.shell(0.01)]+m.rims(0.005, GOLD)
        pm = join(ps); c, n = pm.V[np.argmax((pm.V-H['upperarm'+s])@upv)], upv; q = BVH(pm).ray(H['upperarm'+s]+upv*0.4+ax*0.02, -upv); P[nm] = join([pm, boss(q[0], q[1], 0.026, near_weights(q[0][None], wt)[0])])
    # ---- arms and legs
    def cuff(src, b, s, a0, a1, off, mat, rim=0.0045, wmin=0.4):
        a = along(src, b, s); sg = 1 if s == '_l' else -1; w = src.W[:,ix(b+s)]+(src.W[:,ix('hand'+s)] if b == 'lowerarm' else 0)+(src.W[:,ix('foot'+s)] if b == 'calf' else 0); f = np.minimum.reduce([(a-a0)*0.3, (a1-a)*0.3, np.where(src.V[:,0]*sg > 0, 1., -1.)]); m = src.clip(f); m.smooth(3,.4); m.offset(off); m.mat[:] = mat; e = H[{'upperarm':'lowerarm','lowerarm':'hand','calf':'foot'}[b]+s]-H[b+s]; A = frame(e, [0,0,1]); q = (m.V-H[b+s])@A.T; m.UV = np.c_[np.arctan2(q[:,0], q[:,2])*0.045, q[:,1]]; return join([m.shell(0.008)]+m.rims(rim, GOLD))
    arms = skin.clip(armw(skin)-0.3).split(); lw = sum(skin.W[:,ix(b+s)] for b in ('calf','foot') for s in ('_l','_r')); legs = skin.clip(lw-0.3)
    P['bracers'] = join([cuff(arms,'lowerarm',s,0.32,0.90,0.008,ARMOR) for s in ('_l','_r')]); P['bracers_leather'] = join([cuff(arms,'lowerarm',s,0.40,0.88,0.006,LEATHER,0.003) for s in ('_l','_r')])
    P['greaves'] = join([cuff(legs,'calf',s,0.10,0.86,0.010,ARMOR) for s in ('_l','_r')]); P['greaves_leather'] = join([cuff(legs,'calf',s,0.22,0.84,0.007,LEATHER,0.003) for s in ('_l','_r')])
    al = []; ank = []; san = []
    for s in ('_l','_r'):
        d = norm(H['lowerarm'+s]-H['upperarm'+s]); c = H['upperarm'+s]*0.42+H['lowerarm'+s]*0.58; ba = BVH(arms.clip(np.where(arms.V[:,0]*(1 if s == '_l' else -1) > 0, 1., -1.))); of = [-0.014,-0.012,-0.004,0.004,0.012,0.014]; al.append(band(c, d, [0,0,1], of, [0.002,0.008,0.0095,0.0095,0.008,0.002], GOLD, 28, bvh=ba)); sg = 1 if s == '_l' else -1; o = np.array([sg*0.9,0.35,0.25]); o = norm(o-d*(o@d)); q = ba.ray(c+o*0.3, -o); al.append(boss(q[0]+q[1]*0.008, q[1], 0.021, bw(**{'upperarm'+s:1})))
        c = H['foot'+s]+np.array([0,0.045,0]); bl = BVH(legs.clip(np.where(legs.V[:,0]*sg > 0, 1., -1.))); ank += [tube(resample_closed(bl.ring(c+np.array([0,k*0.013,0]), up, fw, 24, off=0.006, R=0.18)[0], 24), 0.0055, GOLD, W=bw(**{'calf'+s:1,'foot'+s:.3}), closed=True, sides=5) for k in (0,1)]
        ft = skin.clip(np.minimum(np.where(skin.V[:,0]*sg > 0, 1., -1.), 0.05-skin.V[:,1])); xz = ft.V[:,[0,2]]; from scipy.spatial import ConvexHull; hu = xz[ConvexHull(xz).vertices]; cc = hu.mean(0); hu = cc+(hu-cc)*1.05; hp = resample_closed(np.c_[hu[:,0], np.zeros(len(hu)), hu[:,1]], 26); n = len(hp); vs = np.concatenate([hp+[0,-0.012,0], hp+[0,0.006,0], [[cc[0],-0.012,cc[1]],[cc[0],0.006,cc[1]]]]); i = np.arange(n); j = (i+1)%n; F = np.concatenate([np.stack((i,j,j+n),1),np.stack((i,j+n,i+n),1),np.stack((j,i,i*0+2*n),1),np.stack((i+n,j+n,i*0+2*n+1),1)]); sole = M(vs, F, vs[:,[0,2]], None, LEATHER); 
        if np.cross(sole.V[F[0,1]]-sole.V[F[0,0]], sole.V[F[0,2]]-sole.V[F[0,0]])@(hp[0]-np.r_[cc[0],0,cc[1]]) < 0: sole.F = sole.F[:,::-1]
        toe = sstep(0.09, 0.14, sole.V[:,2]-H['foot'+s][2]); sole.W = bw(**{'foot'+s:1})[None]*(1-toe)[:,None]+bw(**{'ball'+s:1})[None]*toe[:,None]; san.append(sole)
        for z0, tl in ((0.10,0.4),(0.045,0.9)):
            rp = bl.ring(H['foot'+s]+np.array([0.006*sg,-0.02,z0]), [0,tl,1-0.3*tl], [0,1,0], 22, off=0.004, R=0.13)[0]; san.append(tube(resample_closed(rp,22), 0.006, LEATHER, W=wt, closed=True, sides=4, prof=(0.35,1.6)))
    P['armlets'] = join(al); P['anklets'] = join(ank); P['sandals'] = join(san)
    # ---- necklaces
    top_b = BVH(join([P['torso'], P['body']])); neck = []; chest_b = BVH(join([P['torso'], P['body'], P['cuirass']]))
    def haar(bvh, drop, back, r, bead, mat, pend=0):
        pts = []
        for a in np.linspace(-np.pi, np.pi, bead, endpoint=False):
            f = (1+np.cos(a))/2; yy_ = yN-0.035*0+back-(drop+back)*f**1.15; x_ = np.sin(a)*(0.070+0.022*np.sin(f*np.pi)*(drop > 0.12)); front = np.cos(a) > -0.25; q = None
            o = np.array([x_, yy_, 0.8 if front else -0.8]); q = bvh.ray(o, [0,0,-1 if front else 1]); pts.append(q[0]+q[1]*r*0.6 if q else [x_, yy_, 0])
        pts = resample_closed(np.array(pts), bead); return pts
    def beads(pts, r, mat): return [sphere(p, r*(1.0+0.25*np.cos(i*np.pi)), mat if i%4 else GEM, near_weights(p[None], wt)[0], 7, 4) for i, p in enumerate(pts)]
    for nm, bb in (('neck_bare', top_b), ('neck_armor', chest_b)):
        k1 = haar(bb, 0.075, 0.0, 0.006, 40, GOLD); k2 = haar(bb, 0.17 if nm == 'neck_bare' else 0.115, 0.01, 0.006, 46, GOLD); o = [tube(k1, 0.0085, GOLD, W=wt, closed=True, sides=5, prof=(0.6,1.5)), tube(k2, 0.003, GOLD, W=wt, closed=True, sides=4)]+beads(k2, 0.0075, GOLD)
        i = np.argmin(k2[:,1]+(k2[:,2] < 0)*9); o = o if nm == 'neck_bare' else o; q = bb.ray([0,k2[i][1]-0.012,0.8],[0,0,-1]); o.append(boss(q[0]+q[1]*0.004, q[1], 0.026 if nm == 'neck_bare' else 0.012, near_weights(q[0][None], wt)[0])); P[nm] = join(o)
    # uttariya wound loosely around the neck
    q_ = haar(top_b, 0.115, 0.020, 0.02, 40, CLOTH2); N_ = 40; a_ = np.arange(N_)/N_*2*np.pi; o_c = np.array([0,yN-.04,0.0]); q1 = q_+norm((q_-o_c)*[1,.25,1])*0.016; q2 = np.roll(q1,0,0)+np.c_[0*a_, -0.026-0.02*(1+np.cos(a_-np.pi)), 0*a_]+norm((q_-o_c)*[1,.1,1])*0.012*(1+np.cos(a_-np.pi))[:,None]
    P['scarf'] = join([tube(resample_closed(q1,N_), 0.019+0.006*np.sin(a_*7+1)+.003*np.sin(a_*13), CLOTH2, W=wt, closed=True, sides=9, prof=(.5,1.5)), tube(resample_closed(q2,N_), 0.016+0.005*np.sin(a_*6)+.003*np.sin(a_*11), CLOTH2, W=wt, closed=True, sides=9, prof=(.45,1.6))])
    # ---- ears
    ear = []; hw = bw(head=1); hd = skin.clip(headw(skin)-0.5); 
    for s in (1,-1):
        cy = top-hh*0.60; e = hd.V[(np.abs(hd.V[:,1]-cy) < 0.02)&(hd.V[:,0]*s > 0)&(hd.V[:,2] < H['head'][2]+0.03)]; p = e[np.argmax(e[:,0]*s)]; c = p+np.array([s*0.003,-0.020,0.004]); a = np.linspace(0,2*np.pi,18,endpoint=False); ear += [tube(np.c_[np.full(18,c[0]), c[1]+np.cos(a)*0.017, c[2]+np.sin(a)*0.017], 0.0042, GOLD, W=hw, closed=True, sides=5), sphere(c+[0,-0.023,0], 0.0065, GEM, hw, 7, 4)]
    P['kundal'] = join(ear)
    # ---- hair
    hc = np.array([0, top-hh*0.43, H['head'][2]-0.005]); 
    def scalp(v): q = (v-hc)/(hh/0.235); fz = sstep(-0.035, 0.075, q[:,2]); side = np.abs(q[:,0]); lim = (-0.075+0.125*fz)+0.018*np.exp(-((q[:,2]-0.045)/0.02)**2)*0-0.03*np.exp(-((q[:,2]-0.022)/0.014)**2)*sstep(0.035,0.06,side); return np.where(np.abs(v[:,0]) > 0.092*hh/0.235, -1, q[:,1]-lim)
    sf = np.where(headw(skin) > 0.3, scalp(skin.V), -1); cap = skin.clip(sf); cap = cap.clip(np.where(cap.V[:,2] > hc[2]+0.11, -1, 1.)); cap.smooth(4,.5); cap.offset(np.clip(scalp(cap.V)*0.35, 0.0015, 0.009)); cap.mat[:] = HAIR; q = cap.V-hc; cap.UV = np.c_[np.arctan2(q[:,0], q[:,1])*0.09, q[:,2]]; P['haircap'] = cap
    body_c = BVH(skin)
    def grow(roots, L, flow, grav, lift, n=8, wave=0.0, curl=0.0, inertia=0.55):
        out = []
        for p, nr in roots:
            Ln = L(p)*rng.uniform(0.85,1.12); st = Ln/n; d = norm(nr*0.6+flow(p)); q = p+nr*0.002; pts = [q]; ph = rng.uniform(0,6.28); sd = norm(np.cross(d,[0,1,0.1]))
            for i in range(n):
                k = (i+1)/n; d = norm(d*inertia+flow(q)*(1-k)*0.9+np.array([0,-1,0])*grav*(0.25+k)+sd*np.sin(ph+k*7)*wave*k); q = q+d*st; h, hn, dist = body_c.near(q); sg = np.dot(q-h, hn); m = lift*(0.45+0.55*np.sin(min(1,k*1.6)*np.pi/2))
                if sg < m: q = q+hn*(m-sg)
                pts.append(q)
            out.append(np.array(pts))
        return out
    def clumps(strands, wd, mat=HAIR, tip=0.12, flexs=1.0, thick=0.28, headonly=False, sides=5):
        o = []
        for s_ in strands:
            n = len(s_); k = np.linspace(0,1,n); r = wd*rng.uniform(0.7,1.25)*np.minimum(1, 0.55+k*2.2)*(1-(1-tip)*k**2.2); ups = np.array([norm(p-body_c.near(p)[0]+1e-6) for p in s_]); m = tube(s_, r, mat, W=bw(head=1), sides=sides, prof=(thick,1.0), up=ups, uvs=1.0); kk = np.repeat(k, sides); yk = m.V[:,1]; dn_ = sstep(top-hh*0.85, top-hh*1.7, yk)*(0 if headonly else 0.7); m.W = bw(head=1)[None]*(1-dn_)[:,None]+bw(spine_03=1)[None]*dn_[:,None]; m.flex = kk**1.5*flexs*np.clip((top-hh*0.55-yk)/0.12,0,1); m.UV = np.c_[m.UV[:,0]*0.03+rng.uniform(0,1), m.UV[:,1]]; o.append(m)
        return join(o)
    def roots(n, cond=lambda q: True):
        fc = cap.V[cap.F].mean(1); fn = norm(np.cross(cap.V[cap.F[:,1]]-cap.V[cap.F[:,0]], cap.V[cap.F[:,2]]-cap.V[cap.F[:,0]])); ar = np.linalg.norm(np.cross(cap.V[cap.F[:,1]]-cap.V[cap.F[:,0]], cap.V[cap.F[:,2]]-cap.V[cap.F[:,0]]), axis=1); i = rng.choice(len(fc), n*12, p=ar/ar.sum()); r = [(fc[k], fn[k]) for k in i if cond(fc[k]-hc)]; return r[:n]
    back = lambda p: norm(np.array([(p[0])*2.2, 0.25-(p[1]-hc[1] < 0.05)*0.5, -1.0]))
    edge = lambda q: 0.0 < scalp((q+hc)[None])[0] < 0.016
    fringe = lambda tgt, k=150: clumps(grow(roots(k, lambda q: edge(q) and q[2] > -0.03), lambda p: np.linalg.norm(p-tgt)*0.75, lambda p: norm(tgt-p+np.array([0,0.03,0])), 0.0, 0.007, 6, 0.06), 0.0048, tip=0.5, headonly=True, sides=3)
    # Abhimanyu: swept-back, wavy, to the shoulders
    P['hair_long'] = join([cap, clumps(grow(roots(330), lambda p: 0.25+0.06*(p[2] < hc[2]), back, 0.75, 0.017, 7, 0.30), 0.0105, sides=4), clumps(grow(roots(150, lambda q: q[2] > -0.02), lambda p: 0.21, back, 0.45, 0.026, 7, 0.32), 0.0085, sides=4), clumps(grow(roots(14, lambda q: q[2] > 0.045 and abs(q[0]) > 0.03), lambda p: 0.13, lambda p: norm(np.array([np.sign(p[0])*1.0,-0.2,0.35])), 0.8, 0.012, 7, 0.5), 0.0055)])
    # Satyaki / maharathis: pulled back, tied knot + tail
    kn = hc+np.array([0,0.045,-0.105])*(hh/0.235); topull = lambda p: norm(kn-p+np.array([0,0.02,0]))
    tail = [np.array([kn+np.array([np.sin(a)*0.012, -0.0-0.022*i, -0.03-0.004*i+0.01*np.sin(i*.7+a)])+np.array([np.sin(a)*0.004*i*0.5,0,np.cos(a)*0.003*i]) for i in range(9)]) for a in np.linspace(0,6.28,13)]
    tie = tube(np.array([kn+[np.cos(a)*0.020,0.010*np.sin(a)-0.01,-0.018+np.sin(a)*0.010] for a in np.linspace(0,6.28,14,endpoint=False)]), 0.005, GOLD, W=hw, closed=True, sides=5)
    P['hair_tied'] = join([cap, fringe(kn), clumps(grow(roots(210, lambda q: np.linalg.norm(q+hc-kn) > 0.05), lambda p: np.linalg.norm(p-kn)*1.05, topull, 0.0, 0.009, 6, 0.05), 0.0095, tip=0.5, headonly=True, sides=4), sphere(kn, 0.030, HAIR, hw, 12, 8), clumps(tail, 0.0085), tie])
    # shaggy (Karna): thick, jaw length
    P['hair_shaggy'] = join([cap, clumps(grow(roots(360), lambda p: 0.17, lambda p: norm(np.array([p[0]*9,0.2,(-0.9 if p[2] < hc[2]+0.05 else -0.25)])), 0.95, 0.016, 7, 0.55), 0.0095, sides=4)])
    # sage: white topknot
    jt = hc+np.array([0,0.115,-0.03])*(hh/0.235); P['hair_jata'] = join([cap, fringe(jt), clumps(grow(roots(110), lambda p: np.linalg.norm(p-jt)*0.95, lambda p: norm(jt-p), 0.0, 0.008, 7, 0.05), 0.012, tip=0.6, headonly=True)]+[tube(jt+np.array([[np.cos(a)*(0.034-0.012*k), 0.002+0.017*k+0.002*np.sin(a*3), np.sin(a)*(0.034-0.012*k)] for a in np.linspace(0,6.28,16,endpoint=False)]), 0.0115, HAIR, W=hw, closed=True, sides=6) for k in range(3)]+[sphere(jt+[0,0.045,0], 0.018, HAIR, hw)])
    # hair that shows under a crown or helmet: only the lower fringe, falling to the nape
    P['hair_under'] = join([cap, clumps(grow(roots(210, lambda q: q[1] < 0.045 and q[2] < 0.03), lambda p: 0.15, lambda p: norm(np.array([p[0]*3,-0.4,-0.7])), 0.9, 0.013, 6, 0.40), 0.0095, sides=4)])
    # ---- face hair
    # everything is measured on this face: lip outline (from the lip mask), mouth corners, base of the nose
    import cv2; lm = cv2.imread(f'{MPFB}/textures/mpfb_lips.jpg', 0)/255.; lm = lm if lm.mean() < .5 else 1-lm
    front = hd.V[:,2] > H['head'][2]+0.03; lp = hd.V[(lm[np.clip((hd.UV[:,1]*lm.shape[0]).astype(int),0,lm.shape[0]-1), np.clip((hd.UV[:,0]*lm.shape[1]).astype(int),0,lm.shape[1]-1)] > .5)&front]
    fb = BVH(hd); mx = np.abs(lp[:,0]).max(); cy_ = lp[np.abs(lp[:,0]) > mx*0.93][:,1].mean(); bins = np.linspace(0, mx, 9); ut = []; lb = []
    for a_, b_ in zip(bins[:-1], bins[1:]): q = lp[(np.abs(lp[:,0]) >= a_-.001)&(np.abs(lp[:,0]) <= b_+.001)][:,1]; ut.append(q.max()); lb.append(q.min())
    bc_ = (bins[:-1]+bins[1:])/2; lipT = lambda x: np.interp(np.abs(x), bc_, ut); lipB = lambda x: np.interp(np.abs(x), bc_, lb)
    mid = hd.V[(np.abs(hd.V[:,0]) < 0.004)&front]; tip = mid[np.argmax(mid[:,2]*(mid[:,1] > ut[0]))]; col = mid[(mid[:,1] > ut[0]+.002)&(mid[:,1] < tip[1])]; ys = np.linspace(ut[0]+.002, tip[1], 40); zs = np.array([fb.ray([0,q,0.6],[0,0,-1])[0][2] for q in ys]); noseB = ys[np.argmax(np.diff(zs))]  # where the philtrum turns out into the septum
    chinY = min(lp[:,1])-0.040*(hh/.235); P_info = dict(lipTop=ut[0], corner=(mx,cy_), noseBase=noseB)
    def on(px, py, lift=0.0): q = fb.ray([px,py,0.6],[0,0,-1]); return None if q is None else (q[0]+q[1]*lift, q[1])
    def mous(over, curl, droop, dens=46, wdm=0.0021):
        """hairs rooted between nose base and upper-lip border, combed outward along the lip to (and past) the corner"""
        o = []; gap = noseB-ut[0]
        for s_ in (-1,1):
            for k in range(dens):
                u0 = rng.uniform(0.02,0.90)**1.1; x0 = u0*mx; lo = lipT(x0)+0.0012; hi = lipT(x0)+gap*(0.80-0.45*u0); y0 = lo+(hi-lo)*rng.uniform(0,1); e = min(1.0, u0+0.42)+(over if u0 > .45 else 0); pts = []; n = 6
                for i in range(n):
                    t = i/(n-1); u = u0+(e-u0)*t; x = u*mx; border = lipT(min(x,mx))+0.0008-max(0,u-0.75)*droop+max(0,u-1.0)*curl; yy_ = y0*(1-t**.7)+(border+(y0-lo)*0.35)*t**.7; q = on(s_*x, yy_, 0.0012+0.0030*np.sin(np.pi*min(1,t*.8+.1)))
                    if q is None: break
                    pts.append(q[0])
                if len(pts) == n: o.append(np.array(pts))
        return clumps(o, wdm, thick=0.6, flexs=0, headonly=True, tip=0.25)
    P['mous_thin'] = mous(0.0, 0, 0.004, 26, 0.0015); P['moustache'] = mous(0.42, 0.022, 0.004); P['mous_full'] = mous(0.28, -0.012, 0.010, 60, 0.0024)
    def beard(L, n, wdc, spread, seg=6, sd_=4):
        jaw = []; tries = 0
        while len(jaw) < n and tries < n*40:
            tries += 1; a = rng.uniform(-1.3,1.3); py = rng.uniform(chinY-0.006, cy_+0.055); d = np.array([np.sin(a),0,np.cos(a)]); q = fb.ray(np.array([0,py,hc[2]+0.0])+d*0.4, -d)
            if q is None: continue
            p = q[0]; ax_ = abs(p[0]); cheek = cy_-0.010+0.060*sstep(mx*1.15, mx*2.35, ax_)    # cheek line climbs to the sideburn
            if p[1] > cheek or p[2] < hc[2]-0.005: continue
            if ax_ < mx*1.12 and p[1] > lipB(min(ax_,mx))-0.0035: continue                      # never on the lips
            if mx*0.42 < ax_ < mx*0.95 and p[1] > lipB(ax_)-0.010 and rng.random() < .8: continue   # bare notch beside the soul patch
            jaw.append((p, q[1]))
        return clumps(grow(jaw, lambda p: L*(0.5+0.75*np.exp(-(p[0]/0.034)**2)), lambda p: norm(np.array([p[0]*spread,-1.0,0.22])), 0.8, 0.0030 if seg < 6 else 0.0045, seg, 0.22), wdc, flexs=0.5, headonly=True, tip=0.15, sides=sd_)
    P['beard_trim'] = beard(0.013, 900, 0.0019, 3, 3, 3); P['beard_short'] = beard(0.028, 750, 0.0027, 3, 4, 3); P['beard_long'] = beard(0.19, 330, 0.0050, 1.5)
    # ---- headgear. base ellipse is measured from the skull + hair cap
    hb = BVH(join([hd, cap])); 
    def hring(yo, off, n=48, tilt=0.0): c = np.array([0,hc[1]+yo,hc[2]]); return hb.ring(c, norm(np.array([0,1,tilt])), fw, n, off=off, R=0.3)[0]
    def crown(levels, mat_fn, n=64, peak=None):
        base = resample_closed(hring(0.045*hh/.235, 0.008, n, 0.16), n); cen = base.mean(0); rows = []; 
        for (rs, yo, zoff) in levels: rows.append(cen+(base-cen)*rs+np.array([0,yo,zoff]))
        th = np.arange(n)/n*2*np.pi
        R_ = np.array(rows)
        if peak is not None:
            for i, (r_, l) in enumerate(zip(R_, levels)): R_[i][:,1] += peak(th, i)
        k = len(levels); VV = R_.reshape(-1,3); i = np.repeat(np.arange(k-1), n); j = np.tile(np.arange(n), k-1); a = i*n+j; b = i*n+(j+1)%n; F = np.concatenate([np.stack((a,b,b+n),1), np.stack((a,b+n,a+n),1)]); mt = np.array([mat_fn(q) for q in i]*2); d = np.r_[0, np.cumsum([np.hypot((levels[q+1][0]-levels[q][0])*0.09, levels[q+1][1]-levels[q][1]) for q in range(k-1)])]
        return M(VV, F, np.stack([np.tile(th*0.095, k), np.repeat(d, n)], 1), np.tile(hw,(len(VV),1)), mt), cen, base, R_
    fpk = lambda th, w: np.exp(-(np.minimum(th, 2*np.pi-th)/w)**2)
    def gems(R_, row, cnt, r, off=0.006, only=None):
        cen = R_[row].mean(0); o = []; n = R_.shape[1]
        for g in range(cnt):
            j = int(round(g*n/cnt))%n; p = R_[row][j]; d = norm((p-cen)*[1,0,1]); 
            if only is None or only(j/n*2*np.pi): o.append(boss(p-d*0.0025, d, r, hw))
        return o
    # prince: open diadem, five leaf peaks, tall centre
    pk = lambda th, i: (i in (4,5,6))*0.85*(0.060*fpk(th,0.20)**0.7+0.030*(fpk(th-0.62,0.17)+fpk(2*np.pi-th-0.62,0.17)*0+np.exp(-((2*np.pi-th-0.62)/0.17)**2))+0.022*(np.exp(-((th-1.15)/0.16)**2)+np.exp(-((2*np.pi-th-1.15)/0.16)**2)))
    c_, cen, base, R_ = crown([(0.985,-0.012,0),(1.05,-0.012,0),(1.075,-0.004,0),(1.05,0.006,0),(1.055,0.020,0.002),(1.04,0.022,0.002),(1.015,0.018,0),(0.99,0.004,0)], lambda i: GOLD if i in (1,2,4,5) else ARMOR, 72, pk); P['mukut_prince'] = join([c_]+[tube(R_[4], 0.0032, GOLD, W=hw, closed=True, sides=5)]+gems(R_+np.array([0,0.0,0.0]), 3, 14, 0.0062)+[boss(R_[4][0]+np.array([0,-0.026,0.003]), np.array([0,0.1,1.0]), 0.012, hw)])
    # king: tiered kirita-mukut
    lv = [(0.99,-0.016,0),(1.09,-0.016,0),(1.13,-0.006,0),(1.09,0.006,0),(1.07,0.034,0),(1.12,0.040,0),(1.11,0.048,0),(1.02,0.054,0),(0.95,0.085,-0.004),(0.98,0.091,-0.005),(0.96,0.099,-0.006),(0.84,0.106,-0.008),(0.70,0.136,-0.012),(0.73,0.142,-0.012),(0.69,0.149,-0.013),(0.55,0.156,-0.014),(0.36,0.182,-0.017),(0.38,0.188,-0.017),(0.24,0.196,-0.018),(0.14,0.206,-0.019),(0.17,0.216,-0.019),(0.12,0.228,-0.019),(0.02,0.250,-0.02)]
    pk2 = lambda th, i: (i in (5,6))*(0.05*fpk(th,0.26)+0.024*(np.exp(-((th-0.75)/0.2)**2)+np.exp(-((2*np.pi-th-0.75)/0.2)**2))); lv = [(1+(a-1)*0.62 if a > 1 else a*0.97, b*0.80, c) for a, b, c in lv]; c_, cen, base, R_ = crown(lv, lambda i: GOLD if i in (1,2,5,6,9,10,13,14,17,18,19,20,21) else ARMOR, 64, pk2)
    fl = []; 
    P['mukut_king'] = join([c_]+gems(R_, 3, 14, 0.007)+gems(R_, 8, 10, 0.006)+gems(R_, 12, 8, 0.005)+[boss(R_[5][0]+np.array([0,-0.028,0.004]), np.array([0,0.15,1.0]), 0.015, hw)])
    # crest: open helm with a mane
    lvc = [(1.0,-0.045,0),(1.07,-0.045,0),(1.09,-0.038,0),(1.07,-0.030,0),(1.06,0.005,0),(1.10,0.010,0),(1.10,0.020,0),(1.04,0.026,0),(0.96,0.052,-0.004),(0.78,0.080,-0.008),(0.48,0.100,-0.012),(0.18,0.109,-0.014),(0.09,0.125,-0.014),(0.01,0.150,-0.014)]
    fcut = lambda th, i: (i < 4)*0.045*fpk(th,0.95)+(i in (5,6))*0.028*fpk(th,0.3); helm, cen, base, R_ = crown(lvc, lambda i: GOLD if i in (1,2,5,6,11,12) else ARMOR, 56, fcut); sp = np.array([cen+[0,0.112*1.0-0.0,0.02]]); mane = []
    for k in range(46): a = k/45; ang = 0.9-a*2.5; p0 = cen+np.array([rng.uniform(-.004,.004), 0.02+np.cos(ang)*0.088, -0.012+np.sin(ang)*0.092]); dr = norm(np.array([rng.uniform(-.12,.12), np.cos(ang)+0.25, np.sin(ang)-0.35])); mane.append(np.array([p0+dr*0.075*u+np.array([0,-0.02*u*u,-0.03*u*u]) for u in np.linspace(0,1,5)]))
    P['helm_crest'] = join([helm, clumps(mane, 0.0065, CLOTH2, headonly=True, flexs=0.5)]+gems(R_, 6, 14, 0.0085))
    lvs = lvc[:8]+[(0.95,0.050,-0.003),(0.76,0.078,-0.006),(0.45,0.098,-0.01),(0.14,0.107,-0.012),(0.05,0.125,-0.012),(0.004,0.16,-0.012)]; helm2, *_ = crown(lvs, lambda i: STEEL if i not in (1,2,5,6) else GOLD, 40, fcut); P['helm_soldier'] = helm2
    # turban for archers
    tb = [];
    for k in range(5): r = hring((0.045+0.014*k)*hh/.235, 0.012-0.0018*k*k*0.4, 40, 0.30-0.16*k+0.1*(k%2)); tb.append(tube(resample_closed(r,40), 0.0145-0.0012*k, CLOTH2, W=hw, closed=True, sides=8, prof=(0.85,1.0)))
    tt = hring(0.098*hh/.235, 0.004, 24); tc = tt.mean(0)+[0,0.022,0]; dome = M(np.vstack([tt,[tc]]), [(i,(i+1)%24,24) for i in range(24)], None, np.tile(hw,(25,1)), CLOTH2); P['turban'] = join(tb+[dome])
    # headband (Abhimanyu)
    hbnd = resample_closed(hring(0.052*hh/.235, 0.006, 40, 0.16), 40); P['headband'] = join([tube(hbnd, 0.0095, CLOTH2, W=hw, closed=True, sides=6, prof=(0.3,1.0)), ])
    bk = hbnd[20]; tl = [np.array([bk+np.array([s_*(0.006+0.012*u+0.01*np.sin(u*4)), -0.17*u*L_, -0.012-0.05*np.sqrt(u)]) for u in np.linspace(0,1,8)]) for s_, L_ in ((-1,1.0),(1,.8))]; P['headband'] = join([P['headband'], sphere(bk+[0,0,-0.006], 0.012, CLOTH2, hw, 8, 5)]+[_flex(tube(q, np.linspace(0.011,0.019,8), CLOTH2, W=hw, sides=6, prof=(1.0,0.16), up=np.tile([1.,0,0],(8,1)))) for q in tl]); P['mani'] = boss(hbnd[0]+[0,0.004,0.004], np.array([0,0.12,1.0]), 0.017, hw)
    return P, dict(grip=body.grip, top=top, face=P_info)
def _flex(m): k = np.repeat(np.linspace(0,1,8), 6); m.flex = k; return m
_disc_n = 0
def _disc(*a): raise NotImplementedError
def _strip(*a): raise NotImplementedError
