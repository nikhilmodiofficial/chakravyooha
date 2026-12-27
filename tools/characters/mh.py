"""MakeHuman base mesh (CC0) -> posed, rigged numpy body. Units: metres, y up, facing +z."""
import json, os, re, numpy as np
MH = os.environ.get('MH_DATA', '/home/claude/src/mh/makehuman/data')
MPFB = os.environ.get('MPFB_DATA', '/home/claude/src/mpfb2/src/mpfb/data')
BONES = ['pelvis','spine_01','spine_02','spine_03','neck_01','head'] + [b+s for s in ('_l','_r') for b in ('clavicle','upperarm','lowerarm','hand','thigh','calf','foot','ball')]
PARENT = {'pelvis':None,'spine_01':'pelvis','spine_02':'spine_01','spine_03':'spine_02','neck_01':'spine_03','head':'neck_01'}
for s in ('_l','_r'): PARENT.update({'clavicle'+s:'spine_03','upperarm'+s:'clavicle'+s,'lowerarm'+s:'upperarm'+s,'hand'+s:'lowerarm'+s,'thigh'+s:'pelvis','calf'+s:'thigh'+s,'foot'+s:'calf'+s,'ball'+s:'foot'+s})
BONES.sort(key=lambda b: (lambda d: d(d, b))(lambda d, x: 0 if PARENT[x] is None else 1 + d(d, PARENT[x])))
FINGERS = ['thumb','index','middle','ring','pinky']

def load_obj():
    V, T, F, FT, G = [], [], [], [], []; g = ''
    for ln in open(MH + '/3dobjs/base.obj'):
        p = ln.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': T.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f':
            c = [x.split('/') for x in p[1:]]; F.append([int(x[0])-1 for x in c]); FT.append([int(x[1])-1 for x in c]); G.append(g)
    return np.array(V), np.array(T), F, FT, G
_t = {}
def target(name):
    if name not in _t:
        a = np.loadtxt(f'{MH}/targets/{name}.target', comments='#', ndmin=2).reshape(-1,4); _t[name] = (a[:,0].astype(int), a[:,1:4])
    return _t[name]
def rot(axis, a):
    x, y, z = axis/np.linalg.norm(axis); c, s = np.cos(a), np.sin(a); C = 1-c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s],[y*x*C+z*s, c+y*y*C, y*z*C-x*s],[z*x*C-y*s, z*y*C+x*s, c+z*z*C]])

class Body:
    def __init__(self, targets, height=1.80):
        self.V0, self.T, self.F, self.FT, self.G = load_obj(); V = self.V0.copy()
        for n, w in targets.items():
            i, d = target(n); V[i] += d*w
        self.groups = {}
        for f, g in zip(self.F, self.G): self.groups.setdefault(g, []).append(f)
        body = np.unique(np.concatenate([np.array(f) for f in self.groups['body']]))
        self.nbody = len(body); lo = V[body,1].min(); s = height/(V[body,1].max()-lo)
        V[:,1] -= lo; V *= s; self.V = V; self.scale = s
        rig = json.load(open(f'{MPFB}/rigs/standard/rig.game_engine.json')); rig = rig.get('bones', rig)
        def pt(e):
            if e['strategy'] == 'CUBE': idx = np.unique(np.concatenate([np.array(f) for f in self.groups[e['cube_name']]])); return V[idx].mean(0)
            if e['strategy'] == 'MEAN': return V[e['vertex_indices']].mean(0)
            if e['strategy'] == 'VERTEX': return V[e['vertex_index']]
            if e['strategy'] == 'XYZ': i = e['vertex_indices']; return np.array([V[i[0]][0], V[i[1]][1], V[i[2]][2]])
            raise KeyError(e['strategy'])
        self.head = {b: pt(r['head']) for b, r in rig.items()}; self.tail = {b: pt(r['tail']) for b, r in rig.items()}
        w = json.load(open(f'{MPFB}/rigs/standard/weights.game_engine.json'))['weights']
        self.W = {b: np.zeros(len(V)) for b in rig}
        for b, l in w.items():
            if b in self.W:
                a = np.array(l); 
                if len(a): self.W[b][a[:,0].astype(int)] = a[:,1]
        self.make_fists(); self.merge()
    def make_fists(self):
        """Curl the fingers around a grip and bake it, so the game rig needs no finger bones."""
        V = self.V; self.grip = {}
        for sd in ('_l','_r'):
            h = self.head; k = {f: h[f+'_01'+sd] for f in FINGERS}
            across = k['pinky'] - k['index']; along = (k['middle'] - h['hand'+sd]); n = np.cross(along, across); n /= np.linalg.norm(n)
            # palm side: thumb tip lies on it
            side = np.sign(np.dot(self.tail['thumb_03'+sd] - k['middle'], n)) or 1; n = n*side
            M = {}
            P = {'hand'+sd: np.eye(4)}
            for f in FINGERS:
                par = 'hand'+sd
                for j, a in zip(('_01','_02','_03'), (62, 82, 50) if f != 'thumb' else (18, 32, 38)):
                    b = f+j+sd; d = self.tail[b]-h[b]; ax = np.cross(d, n)
                    if f == 'thumb': ax = np.cross(d, across + n*0.55*np.linalg.norm(across))
                    R = rot(ax, np.radians(a)); L = np.eye(4); L[:3,:3] = R; L[:3,3] = h[b]-R@h[b]; M[b] = P[par]@L; P[b] = M[b]; par = b
            Vh = np.c_[V, np.ones(len(V))]; keep = np.ones(len(V)); acc = np.zeros((len(V),3))
            for b, m in M.items(): w = self.W[b]; keep -= w; acc += w[:,None]*(Vh@m.T)[:,:3]
            nv = V*keep[:,None]+acc; ch = keep < 0.9999; V[ch] = nv[ch]
            for b in M: self.W['hand'+sd] += self.W[b]; self.W.pop(b)
            pk = lambda f: (P[f+'_02'+sd]@np.r_[h[f+'_02'+sd],1])[:3]
            c = (pk('index')+pk('pinky'))/2*0.5 + (k['index']+k['pinky'])/2*0.5 + n*0.012
            up = -across/np.linalg.norm(across); out = along/np.linalg.norm(along); out = out-up*np.dot(out,up); out /= np.linalg.norm(out)
            self.grip[sd] = (c, up, out)   # weapon shaft runs along `up` (thumb side), knuckles face `out`
    def merge(self):
        W = np.stack([self.W.get(b, np.zeros(len(self.V))) for b in BONES], 1); root = self.W.get('Root')
        if root is not None: W[:,0] += root
        s = W.sum(1, keepdims=True); W = np.where(s > 1e-6, W/np.maximum(s,1e-6), 0); self.WM = W
    def rest(self):
        """bone rest: joint positions, identity orientation (animation is authored in model space)"""
        return np.array([self.head[b] for b in BONES])

def macro(muscle, weight=0.0, old=0.0, height=0.0, ideal=1.0, eth=(0.6,0.25,0.15)):
    """muscle 0..1 above average, weight -1..1, old 0..1"""
    t = {}
    add = lambda n, w: t.__setitem__(n, t.get(n,0)+w) if w > 1e-4 else None
    for age, wa in (('young',1-old),('old',old)):
        for e, we in zip(('caucasian','african','asian'), eth): add(f'macrodetails/{e}-male-{age}', we*wa)
        for mn, wm in (('averagemuscle',1-muscle),('maxmuscle',muscle)):
            for wn, ww in (('averageweight',1-abs(weight)),('maxweight',max(0,weight)),('minweight',max(0,-weight))):
                w = wa*wm*ww; add(f'macrodetails/universal-male-{age}-{mn}-{wn}', w)
                add(f'macrodetails/height/male-{age}-{mn}-{wn}-maxheight', w*max(0,height)); add(f'macrodetails/proportions/male-{age}-{mn}-{wn}-idealproportions', w*ideal)
    return t
