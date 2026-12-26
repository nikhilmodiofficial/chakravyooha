"""Weapons, chariot, horse, standards. Weapon frame: +Y along the shaft from the grip, +Z = cutting edge."""
import sys, json, numpy as np
from geo import *
from costume import CLOTH, CLOTH2, ARMOR, GOLD, LEATHER, HAIR, WHITE, IRIS, GEM, SCALE, WOOD, STEEL
OUT = sys.argv[1]; Z = np.zeros(NB); Z[0] = 1; P = {}; rng = np.random.default_rng(4)
L = lambda prof, mat, seg=20, c=(0,0,0), ax=None, mod=None, ell=(1,1): lathe(prof, seg, mat, Z, c, ax, ell, mod)
T = lambda p, r, mat, **k: tube(np.array(p,float), r, mat, W=Z, **k)
circ = lambda R, n=32, c=(0,0,0), ax=(0,1): np.array([np.eye(3)[ax[0]]*np.cos(a)*R+np.eye(3)[ax[1]]*np.sin(a)*R+np.array(c) for a in np.linspace(0,2*np.pi,n,endpoint=False)])
def box(c, s, mat, R=None):
    v = np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)])*np.array(s)/2; o = []
    for ax in range(3):
        for sg in (-1,1):
            i = [k for k in range(8) if v[k,ax]*sg > 0]; a, b = [k for k in range(3) if k != ax]; q = v[i]; q = q[np.argsort(np.arctan2(q[:,b]-q[:,b].mean(), q[:,a]-q[:,a].mean()))]; n = np.eye(3)[ax]*sg; 
            if np.cross(q[1]-q[0], q[2]-q[0])@n < 0: q = q[::-1]
            o.append(M(q, [(0,1,2),(0,2,3)], q[:,[a,b]], np.tile(Z,(4,1)), mat, None, np.tile(n,(4,1))))
    m = join(o); m.N = m.N if R is None else m.N@R.T; m.V = (m.V if R is None else m.V@R.T)+np.array(c); return m
rosette = lambda c, n, r: join([lathe([(r,-.004),(r*1.02,.003),(r*.86,.008),(r*.66,.004),(r*.58,.010),(.0001,.011)], 20, GOLD, Z, c, frame(n,[0,1,.01] if abs(n[1]) < .9 else [0,0,1]), mod=lambda th,i: (r*.07*np.cos(th*8)*(i < 3),0)), lathe([(r*.4,.008),(r*.34,.016),(.0001,.021)], 12, GEM, Z, c, frame(n,[0,1,.01] if abs(n[1]) < .9 else [0,0,1]))])
# khadga: forward-curved, widening toward the tip
n = 26; t = np.linspace(0,1,n); yb = .085+.80*t; cz = .055*np.sin(t*2.6)*t-.02*t; w = .020+.016*np.sin(np.clip((t-.25)/.75,0,1)*np.pi*.62)*1.4; w *= np.where(t > .86, np.sqrt(np.clip((1-t)/.14,0,1)), 1); th = .0048*(1-.35*t)
V = []; F = []; UV = []
for i in range(n): V += [[0,yb[i],cz[i]+w[i]],[th[i],yb[i],cz[i]+w[i]*.25],[th[i]*.8,yb[i],cz[i]-w[i]],[-th[i]*.8,yb[i],cz[i]-w[i]],[-th[i],yb[i],cz[i]+w[i]*.25]]; UV += [[q,yb[i]] for q in (0,.03,.06,.09,.12)]
for i in range(n-1):
    for k in range(5): a, b = i*5+k, i*5+(k+1)%5; F += [(a,b,b+5),(a,b+5,a+5)]
bl = M(V,F,UV,np.tile(Z,(len(V),1)),STEEL); vol = np.einsum('ij,ij->i', bl.V[bl.F[:,0]], np.cross(bl.V[bl.F[:,1]],bl.V[bl.F[:,2]])).sum()
if vol < 0: bl.F = bl.F[:,::-1]
bl = M(bl.V[bl.F].reshape(-1,3), np.arange(len(bl.F)*3).reshape(-1,3), bl.UV[bl.F].reshape(-1,2), None, STEEL); fn = np.repeat(norm(np.cross(bl.V[1::3]-bl.V[::3], bl.V[2::3]-bl.V[::3])),3,0); bl.N = fn; bl.W = np.tile(Z,(len(bl.V),1))
P['khadga'] = join([bl, T([[0,-.075+.02*i,0] for i in range(8)], .0135, LEATHER, sides=10), T(circ(.0145,14,(0,.066,0),(0,2)), .004, GOLD, closed=True), L([(.001,-.115),(.018,-.108),(.027,-.092),(.022,-.080),(.014,-.074)], GOLD, 14), T([[0,.078+.010*abs(q)**2,.066*q] for q in np.linspace(-1,1,11)], np.r_[.006,np.full(9,.0085),.006]*1.0, GOLD, sides=8), sphere([0,.088,.066], .0105, GOLD, Z), sphere([0,.088,-.066], .0105, GOLD, Z), rosette(np.array([.010,.082,0]), np.array([1.,0,0]), .017), rosette(np.array([-.010,.082,0]), np.array([-1.,0,0]), .017)])
# gada: ribbed bulb, tiers, finial
bp = [(.013,.52),(.030,.535),(.040,.548),(.034,.562),(.060,.580)]+[(.060+.058*np.sin(a), .60+.115*(1-np.cos(a))) for a in np.linspace(.25,np.pi-.35,11)]+[(.046,.828),(.052,.838),(.040,.850),(.028,.862),(.032,.874),(.016,.890),(.006,.925),(.0005,.945)]
P['gada'] = join([T([[0,-.20+.06*i,0] for i in range(13)], .0165, WOOD, sides=10), T([[0,-.10+.022*i,0] for i in range(10)], .0195, LEATHER, sides=10), L(bp, ARMOR, 40, mod=lambda th,i: ((.0075*np.abs(np.cos(th*5))-.004)*(5 <= i <= 14),0)), T(circ(.119,40,(0,.715,0),(0,2)), .0075, GOLD, closed=True), T(circ(.060,24,(0,.583,0),(0,2)), .007, GOLD, closed=True), T(circ(.050,24,(0,.832,0),(0,2)), .007, GOLD, closed=True), L([(.0005,-.245),(.018,-.235),(.028,-.215),(.020,-.198)], GOLD, 16), T(circ(.021,16,(0,.16,0),(0,2)), .006, GOLD, closed=True)]+[rosette(np.array([np.sin(a)*.118,.715,np.cos(a)*.118]), np.array([np.sin(a),0,np.cos(a)]), .021) for a in np.arange(10)/10*2*np.pi])
# dhanush: recurve, belly toward -Z (archer), limbs sweep back
u = np.linspace(-1,1,45); by = .74*np.sin(u*1.35)/np.sin(1.35); bz = .035-.20*np.abs(u)**1.8+.13*np.clip(np.abs(u)-.78,0,1)**1.3*3.2; r = .0165*(1-.55*np.abs(u)); P['dhanush'] = join([T(np.c_[0*u,by,bz], r, WOOD, sides=8, prof=(1.35,.8), up=np.tile([1.,0,0],(45,1))), T([[0,-.06+.02*i,.036] for i in range(7)], .0205, LEATHER, sides=10)]+[T(circ(.021-.004*abs(s)*2,14,(0,np.interp(s,u,by),np.interp(s,u,bz)),(0,2)), .0045, GOLD, closed=True) for s in (-.8,-.62,-.44,-.26,-.12,.12,.26,.44,.62,.8)]+[sphere([0,by[k],bz[k]], .012, GOLD, Z) for k in (0,-1)]); tipY, tipZ = float(by[-3]), float(bz[-3])
# dhaal: domed hide shield, faces +Z
A = np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
P['dhaal'] = join([L([(.31,-.02),(.305,.0),(.25,.035),(.17,.062),(.085,.078),(.0005,.083)], LEATHER, 44, ax=A), L([(.0005,.060),(.10,.055),(.2,.03),(.30,-.012),(.31,-.02)], WOOD, 32, ax=A), T(circ(.306,48,(0,0,-.012)), .0135, GOLD, closed=True), T(circ(.205,40,(0,0,.056)), .006, GOLD, closed=True), L([(.085,.074),(.080,.088),(.055,.105),(.030,.112),(.0005,.128)], ARMOR, 28, ax=A)]+[rosette(np.array([np.sin(a)*.15,np.cos(a)*.15,.070]), norm(np.array([np.sin(a)*.25,np.cos(a)*.25,1.])), .026) for a in np.arange(4)/4*2*np.pi+.785]+[sphere([np.sin(a)*.256,np.cos(a)*.256,.036], .0085, GOLD, Z, 6, 4) for a in np.arange(16)/16*2*np.pi]+[T([[-.05,-.0+.0,.04],[-.05,0,.0],[0,0,-.02],[.05,0,.0],[.05,0,.04]], .009, LEATHER)])
def leaf(y0, L_, w, mat=STEEL): v = np.array([[0,y0,0],[w,y0+L_*.35,0],[0,y0+L_,0],[-w,y0+L_*.35,0],[0,y0+L_*.35,w*.22],[0,y0+L_*.35,-w*.22]]); f = np.array([(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]); q = M(v[f].reshape(-1,3), np.arange(24).reshape(-1,3), None, np.tile(Z,(24,1)), mat); q.N = np.repeat(norm(np.cross(q.V[1::3]-q.V[::3], q.V[2::3]-q.V[::3])),3,0); return q
P['spear'] = join([T([[0,-1.02+.28*i,0] for i in range(9)], .0135, WOOD, sides=7), leaf(1.22,.30,.040), L([(.012,1.16),(.022,1.18),(.022,1.22),(.010,1.24)], GOLD, 10), L([(.0005,-1.10),(.014,-1.02)], STEEL, 7)]+[T([[0,1.15,0],[.03*np.cos(a),1.09,.03*np.sin(a)],[.035*np.cos(a),1.02,.035*np.sin(a)]], .007, CLOTH2, sides=4) for a in np.arange(6)])
P['spear_lo'] = join([T([[0,-1.0,0],[0,1.22,0]], .0145, WOOD, sides=3), leaf(1.2,.30,.042)]); P['dhaal'].V *= .82; P['dhaal_lo'] = join([L([(.31,-.02),(.24,.035),(.0005,.083)], LEATHER, 10, ax=A), T(circ(.306,10,(0,0,-.01)), .016, GOLD, closed=True, sides=3), L([(.09,.072),(.0005,.125)], GOLD, 6, ax=A)])
P['arrow'] = join([T([[0,-.40,0],[0,0,0],[0,.40,0]], .0055, WOOD, sides=5), leaf(.39,.075,.015)]+[M([[0,-.40,0],[np.cos(a)*.030,-.385,np.sin(a)*.030],[np.cos(a)*.030,-.31,np.sin(a)*.030],[0,-.26,0]]*2, [(0,1,2),(0,2,3),(6,5,4),(7,6,4)], None, np.tile(Z,(8,1)), CLOTH2) for a in (0,2.09,4.19)])
P['quiver'] = join([L([(.0005,-.30),(.045,-.30),(.052,-.28),(.062,.20),(.068,.21),(.064,.225),(.050,.21)], LEATHER, 16)]+[T(circ(rr,20,(0,y,0),(0,2)), .006, GOLD, closed=True) for y, rr in ((-.27,.053),(0,.059),(.20,.066))]+[T([[x,.05,z],[x*1.25,.36,z*1.25]], .005, WOOD, sides=4) for x, z in rng.uniform(-.036,.036,(9,2))]+[sphere([x*1.25,.345,z*1.25], .017, CLOTH2, Z, 5, 4, sc=(.5,1.8,.5)) for x, z in rng.uniform(-.036,.036,(9,2))])
# rath-chakra: chariot wheel in the XY plane
P['wheel'] = join([T(circ(.46,48), .036, WOOD, closed=True, sides=8, prof=(1.0,1.15)), T(circ(.50,48), .013, STEEL, closed=True, sides=6, prof=(.7,2.6)), T(circ(.405,40,(0,0,.03)), .007, GOLD, closed=True), T(circ(.405,40,(0,0,-.03)), .007, GOLD, closed=True), L([(.0005,-.15),(.04,-.145),(.055,-.11),(.050,-.06),(.095,-.045),(.095,.045),(.050,.06),(.055,.11),(.04,.145),(.0005,.15)], WOOD, 20, ax=A), T(circ(.097,20,(0,0,.035)), .010, GOLD, closed=True), T(circ(.097,20,(0,0,-.035)), .010, GOLD, closed=True)]+[T([[np.cos(a)*q, np.sin(a)*q, 0] for q in (.08,.16,.25,.34,.43)], [.022,.016,.021,.016,.019], WOOD, sides=8) for a in np.arange(12)/12*2*np.pi]+[sphere([np.cos(a)*.25,np.sin(a)*.25,0], .027, GOLD, Z, 8, 5) for a in np.arange(12)/12*2*np.pi]+[rosette(np.array([np.cos(a)*.46,np.sin(a)*.46,.036]), np.array([0,0,1.]), .022) for a in np.arange(12)/12*2*np.pi+.26])
# ratha: open war chariot, travels toward +Z, floor at .62
def panel(pts, h0, h1, mat, th=.03):
    pts = np.array(pts,float); o = []
    for a, b in zip(pts[:-1], pts[1:]): d = b-a; L_ = np.linalg.norm(d); ang = np.arctan2(d[0],d[1]); Ry = np.array([[np.cos(ang),0,np.sin(ang)],[0,1,0],[-np.sin(ang),0,np.cos(ang)]]); o.append(box([(a[0]+b[0])/2,(h0+h1)/2,(a[1]+b[1])/2], [th,h1-h0,L_*1.03], mat, Ry))
    return join(o)
arc = [(-.62,-.62),(-.64,-.1),(-.58,.30),(-.36,.60),(0,.70),(.36,.60),(.58,.30),(.64,-.1),(.62,-.62)]; rail = lambda h, k=1.0: np.array([[x*k,h+.10*(z+.6)/1.3,z*k] for x, z in arc])
P['ratha'] = join([box([0,.60,0],[1.22,.06,1.30],WOOD), panel(arc,.62,1.16,ARMOR,.035), T(rail(1.18,1.0), .030, GOLD, sides=8), T(np.array([[x,.66,z] for x,z in arc])*[1.03,1,1.03], .022, GOLD, sides=6), T([[-.98,.50,-.12],[.98,.50,-.12]], .042, WOOD, sides=8), T([[0,.52,.5],[0,.60,1.1],[0,.92,1.8],[0,1.12,2.45],[0,1.15,3.0]], .042, WOOD, sides=8), T([[-.72,1.20,2.75],[-.38,1.28,2.75],[0,1.18,2.75],[.38,1.28,2.75],[.72,1.20,2.75]], .035, WOOD, sides=8), T([[-.52,.62,-.58],[-.54,1.6,-.62],[-.54,3.05,-.62]], .024, WOOD, sides=8), sphere([-.54,3.10,-.62],.055,GOLD,Z)]+[rosette(np.array([x*1.03,.92,z*1.03]), norm(np.array([x,0,z])), .075) for x, z in ((-.62,.1),(-.49,.46),(-.19,.67),(.19,.67),(.49,.46),(.62,.1))])
def flag(w, h, n=16, m=8, notch=.35, mat=CLOTH2):
    a, b = np.meshgrid(np.linspace(0,1,n), np.linspace(0,1,m), indexing='ij'); x = a*w*(1-notch*a*(1-np.abs(b*2-1))); v = np.stack([x, (b-.5)*h*(1-.25*a), 0*x], -1).reshape(-1,3); F = np.array([(i*m+j,(i+1)*m+j,(i+1)*m+j+1) for i in range(n-1) for j in range(m-1)]+[(i*m+j,(i+1)*m+j+1,i*m+j+1) for i in range(n-1) for j in range(m-1)]); g = M(v,F,v[:,:2],np.tile(Z,(len(v),1)),mat,a.reshape(-1)); bd = (np.abs(b.reshape(-1)*2-1) > .82)|(a.reshape(-1) < .06); g.mat = np.where(bd[g.F].all(1), GOLD, mat); bk = M(g.V-[0,0,.004], g.F[:,::-1], g.UV, g.W, g.mat, g.flex); return join([g,bk])
P['flag'] = flag(1.0,.62); P['pole'] = join([T([[0,.5*i,0] for i in range(9)], .035, WOOD, sides=8), L([(.02,3.98),(.07,4.02),(.085,4.09),(.05,4.17),(.02,4.22),(.035,4.27),(.012,4.36),(.0005,4.48)], GOLD, 16)]+[T(circ(.040,14,(0,y,0),(0,2)), .009, GOLD, closed=True) for y in (.3,1.2,2.1,3.0,3.8)])
# gate pillar + torch + nabhi-stambh
fl = lambda k, amp: (lambda th, i: (amp*np.cos(th*k),0))
P['stambh'] = join([L([(.34,0),(.34,.16),(.29,.20),(.29,.34),(.22,.40),(.17,.52),(.15,.60)], ARMOR, 32), L([(.15,.58),(.145,1.4),(.135,2.3)], WOOD, 32, mod=fl(16,.008)), L([(.14,2.28),(.20,2.33),(.17,2.40),(.23,2.50),(.26,2.62),(.18,2.70),(.12,2.76),(.15,2.84),(.09,2.94),(.04,3.05),(.05,3.10),(.0005,3.24)], GOLD, 32, mod=fl(8,.006))]+[T(circ(rr,32,(0,y,0),(0,2)), .02, GOLD, closed=True) for y, rr in ((.18,.32),(.6,.16),(1.0,.153),(1.45,.150),(1.9,.143),(2.28,.142))]+[rosette(np.array([np.sin(a)*.29,.27,np.cos(a)*.29]), np.array([np.sin(a),0,np.cos(a)]), .055) for a in np.arange(8)/8*2*np.pi])
P['torch'] = join([T([[0,0,0],[0,.7,0],[0,1.45,0]], .028, WOOD, sides=8), L([(.03,1.36),(.05,1.42),(.10,1.50),(.13,1.60),(.115,1.60),(.05,1.52),(.0005,1.50)], ARMOR, 16)]+[T([[np.cos(a)*.03,.02,np.sin(a)*.03],[np.cos(a)*.18,0,np.sin(a)*.18]], .014, WOOD, sides=5) for a in (0,2.1,4.2)])
P['nabhi'] = join([L([(.95,0),(.95,.14),(.82,.18),(.82,.36),(.66,.42),(.60,.56),(.46,.64),(.40,.80)], ARMOR, 48), L([(.40,.78),(.36,1.6),(.33,2.6),(.31,3.4)], ARMOR, 48, mod=fl(12,.020)), L([(.32,3.38),(.46,3.48),(.40,3.60),(.56,3.76),(.62,3.98),(.44,4.12),(.28,4.22),(.36,4.36),(.20,4.52),(.08,4.70),(.10,4.80),(.0005,5.05)], GOLD, 48, mod=fl(12,.016))]+[T(circ(rr,48,(0,y,0),(0,2)), .035, GOLD, closed=True) for y, rr in ((.16,.89),(.8,.42),(1.5,.385),(2.3,.36),(3.1,.34))]+[rosette(np.array([np.sin(a)*.82,.27,np.cos(a)*.82]), np.array([np.sin(a),0,np.cos(a)]), .10) for a in np.arange(16)/16*2*np.pi])
# gem, rock, crystal
def poly(v, f, mat): v = np.array(v,float); f = np.array(f); q = M(v[f].reshape(-1,3), np.arange(len(f)*3).reshape(-1,3), None, np.tile(Z,(len(f)*3,1)), mat); q.N = np.repeat(norm(np.cross(q.V[1::3]-q.V[::3], q.V[2::3]-q.V[::3])),3,0); q.UV = q.V[:,:2]*1.0+q.V[:,2:]*.5; return q
from scipy.spatial import ConvexHull
def hull(p, mat): h = ConvexHull(p); f = h.simplices.copy(); c = p.mean(0); s = np.einsum('ij,ij->i', np.cross(p[f[:,1]]-p[f[:,0]], p[f[:,2]]-p[f[:,0]]), p[f[:,0]]-c) < 0; f[s] = f[s][:,::-1]; return poly(p, f, mat)
P['shard'] = hull(np.array([[0,.17,0],[0,-.17,0]]+[[np.cos(a)*.085,.02,np.sin(a)*.085] for a in np.arange(6)/6*2*np.pi]), GEM)
q = norm(rng.standard_normal((26,3)))*rng.uniform(.75,1.05,(26,1)); P['rock'] = hull(q*[.5,.38,.5], SCALE*0+LEATHER); P['spike'] = hull(np.array([[np.cos(a)*r*rng.uniform(.8,1.2),y,np.sin(a)*r*rng.uniform(.8,1.2)] for y, r in ((-.2,.34),(.7,.26),(1.5,.15),(2.1,.05)) for a in np.arange(7)/7*2*np.pi]), LEATHER)
P['crystal'] = hull(np.array([[np.cos(a)*r,y,np.sin(a)*r] for y, r in ((-.1,.12),(.9,.13)) for a in np.arange(6)/6*2*np.pi]+[[0,1.25,0]]), GEM)
# ashva: smooth union of capsules
from skimage.measure import marching_cubes
def sdf(caps, k, lo, hi, h=.018):
    g = [np.arange(a,b,h) for a,b in zip(lo,hi)]; X = np.stack(np.meshgrid(*g, indexing='ij'), -1); d = np.full(X.shape[:3], 9.)
    for a, b, ra, rb, sx in caps:
        a, b = np.array(a,float), np.array(b,float); p = X-a; ba = b-a; t = np.clip((p@ba)/(ba@ba),0,1); q = p-t[...,None]*ba; q = q*np.array([1/sx,1,1]); e = np.linalg.norm(q,axis=-1)-(ra+(rb-ra)*t); hh = np.clip(.5+.5*(d-e)/k,0,1); d = d*(1-hh)+e*hh-k*hh*(1-hh)
    v, f, _, _ = marching_cubes(d, 0); v = v*h+np.array(lo); m = M(v, f, None, np.tile(Z,(len(v),1)), LEATHER); c = np.cross(m.V[f[:,1]]-m.V[f[:,0]], m.V[f[:,2]]-m.V[f[:,0]]); 
    if np.einsum('ij,ij->i', m.V[f[:,0]]-m.V.mean(0), c).sum() < 0: m.F = m.F[:,::-1]
    m.UV = np.c_[m.V[:,2], m.V[:,1]]; return m.smooth(2,.4)
hb = [((0,1.22,.45),(0,1.24,-.42),.265,.275,.88),((0,1.16,.52),(0,1.10,.62),.22,.19,.85),((0,1.24,-.50),(0,1.20,-.66),.265,.22,.95),((0,1.30,.55),(0,1.72,.95),.19,.115,.62),((0,1.72,.95),(0,1.80,1.04),.115,.105,.75),((0,1.78,1.04),(0,1.52,1.34),.112,.062,.72),((0,1.51,1.32),(0,1.47,1.38),.066,.052,.85),((.05,1.86,.98),(.065,1.97,.99),.030,.008,.8),((-.05,1.86,.98),(-.065,1.97,.99),.030,.008,.8)]+[((s*.12,1.12,-.55),(s*.13,.92,-.58),.17,.12,.8) for s in (-1,1)]+[((s*.12,1.06,.50),(s*.13,.90,.52),.13,.095,.8) for s in (-1,1)]
H_ = sdf(hb, .07, (-.4,.6,-1.0), (.4,2.05,1.5)); mane = []
for i in range(90): u = rng.uniform(0,1); p = np.array([rng.uniform(-.015,.015),1.44+.46*u,.60+.42*u]); s = rng.choice([-1,1]); mane.append(T([p+np.array([s*.10*np.sin(q*1.5),.03*np.sin(q*3)-.20*q*q,-.05*q]) for q in np.linspace(0,1,6)], np.linspace(.016,.003,6), HAIR, sides=4))
for i in range(60): a = rng.uniform(-1,1); mane.append(T([[a*.03+a*.07*q,1.30-.10*q-.72*q*q,-.84-.16*np.sin(q*2.2)] for q in np.linspace(0,1,8)], np.linspace(.018,.006,8), HAIR, sides=4))
for m in mane: m.flex = np.tile(np.repeat(np.linspace(0,.6,len(m.V)//4),4),1)
sad = box([0,1.50,0],[.36,.05,.55],CLOTH); P['horse'] = join([H_]+mane+[T([[x*.27,1.22+.285*y,.02] for x,y in ((np.sin(a),np.cos(a)) for a in np.linspace(0,2*np.pi,28,endpoint=False))], .020, GOLD, closed=True, prof=(.4,1.8)), T([[np.sin(a)*.215,1.36+.10*np.cos(a)-.14,.62+.12*np.cos(a)] for a in np.linspace(0,2*np.pi,24,endpoint=False)], .016, ARMOR, closed=True), T([[np.sin(a)*.082,1.62+.075*np.cos(a),1.20+.055*np.cos(a)] for a in np.linspace(0,2*np.pi,16,endpoint=False)], .009, GOLD, closed=True), rosette(np.array([0,1.80,1.155]), norm(np.array([0,.6,.75])), .034)]+[T([[0,1.92,1.0],[s*.02,2.06,.98],[s*.05,2.16,.93]], [.012,.016,.004], CLOTH2) for s in (-1,0,1)])
P['hleg_f'] = sdf([((0,.02,0),(0,-.38,.02),.095,.055,.85),((0,-.38,.02),(0,-.42,.03),.058,.052,.9),((0,-.42,.03),(0,-.76,.0),.042,.034,.9),((0,-.76,0),(0,-.86,.045),.042,.040,.95),((0,-.88,.05),(0,-.90,.055),.052,.056,.95)], .03, (-.2,-1.0,-.2), (.2,.2,.25), .013)
P['hleg_b'] = sdf([((0,.04,.02),(0,-.34,-.06),.125,.062,.8),((0,-.34,-.06),(0,-.42,-.09),.060,.052,.85),((0,-.42,-.09),(0,-.78,-.04),.044,.036,.9),((0,-.78,-.04),(0,-.88,.01),.043,.040,.95),((0,-.90,.015),(0,-.92,.02),.052,.056,.95)], .03, (-.2,-1.02,-.3), (.2,.25,.25), .013)
BUD = dict(horse=5200, hleg_f=420, hleg_b=460, ratha=2600, khadga=700, gada=2200, dhaal=1500, wheel=3200, spear=260, arrow=90, stambh=1800, nabhi=4000, dhanush=1100, quiver=600, torch=500, pole=700)
meta = dict(name='props', parts=[], bow=[tipY,tipZ]); blob = bytearray()
for k, m in P.items():
    N = m.normals(); n = len(m.V); col = BVH(m).t; ao = np.ones(n); D = norm(np.random.default_rng(1).standard_normal((16,3)))
    from mathutils import Vector
    if n < 20000:
        for i in range(n):
            o = Vector(m.V[i]+N[i]*.004); c = w = 0
            for d in D:
                dt = d@N[i]
                if dt > .05: w += dt; r = col.ray_cast(o, Vector(d), .15); c += 0 if r[0] is None else dt*(1-r[3]/.15)
            ao[i] = 1-.9*c/max(w,1e-6)
    u, inv = np.unique(np.stack([m.F.reshape(-1), np.repeat(m.mat,3)],1), axis=0, return_inverse=True); vi, mt = u[:,0], u[:,1]; F = inv.reshape(-1,3)
    arr = np.concatenate([m.V[vi], N[vi], m.UV[vi], ao[vi,None], m.flex[vi,None], mt[:,None], np.zeros((len(vi),4)), np.tile([1,0,0,0],(len(vi),1))],1).astype('<f4'); meta['parts'].append(dict(name=k, off=len(blob), nv=len(arr), nf=len(F), budget=BUD.get(k,99999))); blob += arr.tobytes()+F.astype('<u4').tobytes()
json.dump(meta, open(f'{OUT}/props.json','w')); open(f'{OUT}/props.raw','wb').write(blob); print({k:len(m.F) for k,m in P.items()})
