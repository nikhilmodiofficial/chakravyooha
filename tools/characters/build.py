"""python3 build.py <tmpdir>: bodies x wardrobe -> raw float buffers for pack.mjs"""
import sys, json, os, time
from costume import *
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LR = lambda n, w: {n % s: w for s in 'lr'}
TONE = {'torso/torso-muscle-pectoral-incr':.6,'torso/torso-muscle-dorsi-incr':.5,'stomach/stomach-tone-incr':1} | LR('armslegs/%s-upperarm-muscle-incr',.5) | LR('armslegs/%s-upperarm-shoulder-muscle-incr',.5) | LR('armslegs/%s-lowerleg-muscle-incr',.3)
FACE = LR('eyes/%s-eye-height2-incr',.12) | LR('eyes/%s-eye-scale-incr',.12)
BODIES = {
 'youth':   (macro(.70,-.22), 1.76, FACE | {'torso/torso-vshape-incr':.35,'nose/nose-hump-incr':.25,'chin/chin-width-incr':.15,'chin/chin-prominent-incr':.25} | LR('eyes/%s-eye-scale-incr',.22)),
 'warrior': (macro(1,.05),    1.86, FACE | {'nose/nose-hump-incr':.5,'nose/nose-scale-vert-incr':.2,'chin/chin-width-incr':.4,'chin/chin-prominent-incr':.3}),
 'heavy':   (macro(1,.42),    1.95, FACE | {'nose/nose-hump-incr':.7,'nose/nose-width2-incr':.4,'chin/chin-width-incr':.7,'neck/neck-scale-horiz-incr':.5,'eyebrows/eyebrows-angle-down':.7,'head/head-square':.4}),
 'elder':   (macro(.55,-.05,old=.75), 1.80, FACE | {'nose/nose-hump-incr':.6,'chin/chin-prominent-incr':.3}),
}
BUDGET = dict(torso=1300, body=9000, eyes=500, dhoti=4200, dhoti_long=4800, sash=1200, belt=900, cuirass=3200, breastplate=2600, jerkin=2200, baldric=1100, pauldron_l=1300, pauldron_r=1300, bracers=1100, bracers_leather=800, greaves=900, greaves_leather=700, armlets=700, anklets=420, sandals=900, neck_bare=1500, neck_armor=1500, kundal=300, haircap=700, hair_long=15000, hair_tied=9000, hair_shaggy=13000, hair_jata=8000, hair_under=7000, mous_thin=600, moustache=1000, mous_full=1300, beard_trim=4200, beard_short=5200, beard_long=6500, mukut_prince=3000, mukut_king=4600, helm_crest=3200, helm_soldier=700, turban=1100, headband=700, mani=200, scarf=1000)
KEEP = {'youth': 'body torso eyes dhoti sash belt baldric cuirass pauldron_l pauldron_r bracers greaves armlets anklets sandals neck_bare neck_armor kundal hair_long hair_under headband mous_thin mukut_prince scarf'.split(),
 'warrior': 'body torso eyes dhoti sash belt cuirass breastplate jerkin pauldron_l pauldron_r bracers bracers_leather greaves greaves_leather armlets anklets sandals neck_bare neck_armor kundal hair_tied hair_shaggy hair_under mous_thin moustache mous_full beard_trim beard_short mukut_prince mukut_king helm_crest helm_soldier turban headband mani'.split(),
 'heavy': 'body torso eyes dhoti sash belt cuirass breastplate pauldron_l pauldron_r bracers greaves armlets anklets sandals neck_armor neck_bare kundal hair_under hair_shaggy moustache mous_full beard_short mukut_prince mukut_king helm_crest'.split(),
 'elder': 'body torso eyes dhoti_long sash belt cuirass breastplate pauldron_l pauldron_r bracers armlets anklets sandals neck_armor neck_bare kundal hair_jata beard_long mous_full'.split()}
def main():
    from mathutils import Vector
    rng = np.random.default_rng(5); D = norm(rng.standard_normal((20,3)))
    for seed, (nm, (mac, h, ex)) in enumerate(BODIES.items()):
        t = time.time(); b = Body(mac | TONE | ex, h); P, info = build(b, seed+1); parts = {k: P[k] for k in KEEP[nm]}
        col = BVH(join([P[k] for k in ('body','torso','dhoti','haircap') if k in P])).t; meta = dict(name=nm, bones=BONES, parent=[BONES.index(PARENT[x]) if PARENT[x] else -1 for x in BONES], rest=b.rest().round(5).tolist(), grip={s[1:]: [x.round(5).tolist() for x in info['grip'][s]] for s in ('_l','_r')}, top=info['top'], parts=[]); blob = bytearray()
        for k, m in parts.items():
            N = m.normals(); n = len(m.V); ao = np.ones(n)
            if k != 'eyes':
                key = np.round(m.V*250).astype(np.int64); _, fi, iv = np.unique(key, axis=0, return_index=True, return_inverse=True); iv = iv.reshape(-1); a = np.zeros(len(fi))
                for q, i in enumerate(fi):
                    nn = N[i]; o = Vector(m.V[i]+nn*0.004); c = 0; w = 0
                    for d in D:
                        dt = d@nn
                        if dt < 0.05: continue
                        w += dt; r = col.ray_cast(o, Vector(d), 0.30); c += dt*(0 if r[0] is None else 1-r[3]/0.30)
                    a[q] = 1-c/max(w,1e-6)
                ao = a[iv]
            W = m.W.copy(); 
            if k == 'dhoti' or k == 'dhoti_long':  # cloth follows both thighs near the centre line, so strides do not pinch it
                L, R = BONES.index('thigh_l'), BONES.index('thigh_r'); mx = 0.5+0.5*np.tanh(m.V[:,0]/0.055); tot = W[:,L]+W[:,R]; W[:,L] = tot*mx; W[:,R] = tot*(1-mx)
                for bn, f in (('calf_l','thigh_l'),('calf_r','thigh_r')): i, j = BONES.index(bn), BONES.index(f); W[:,j] += W[:,i]*.75; W[:,i] *= .25
            W /= np.maximum(W.sum(1, keepdims=True), 1e-9); I = np.argsort(-W, 1)[:,:4]; w4 = np.take_along_axis(W, I, 1); w4 /= w4.sum(1, keepdims=True)
            fm = np.zeros(n); vm = np.zeros(n, int); order = np.argsort(m.mat, kind='stable')
            # one material per vertex: duplicate where materials meet
            u, inv = np.unique(np.stack([m.F.reshape(-1), np.repeat(m.mat,3)],1), axis=0, return_inverse=True); vi, mt = u[:,0], u[:,1]; F = inv.reshape(-1,3)
            arr = np.concatenate([m.V[vi], N[vi], m.UV[vi], ao[vi,None], m.flex[vi,None], mt[:,None], I[vi], w4[vi]], 1).astype('<f4'); meta['parts'].append(dict(name=k, off=len(blob), nv=len(arr), nf=len(F), budget=BUDGET[k])); blob += arr.tobytes()+F.astype('<u4').tobytes()
        json.dump(meta, open(f'{OUT}/{nm}.json','w')); open(f'{OUT}/{nm}.raw','wb').write(blob); print(nm, len(blob)//1024, 'KB', round(time.time()-t,1), 's')
main()
