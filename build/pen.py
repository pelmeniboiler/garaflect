"""Garaflect's pen for straight strokes: sources/strokes.py's centrelines drawn with an elliptical pen whose angle
is solved per stroke, so every stem, hairline and diagonal comes out at its target width; and the serifs, fangs
(beaks) and balls at their ends."""
import re, sys, math, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'sources'), str(ROOT/'build')]
from strokes import G
from shapely.geometry import LineString, Polygon, box, Point
from shapely.ops import unary_union
from shapely import affinity
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

P = {}
K = 0.8
# ---- the weight model ------------------------------------------------------------------------
# An elliptical pen with half-axes A (along the edge) and B, held at angle ALPHA, drawn along direction θ,
# leaves a stroke  w(θ, α) = 2·√(A²·sin²(θ−α) + B²·cos²(θ−α))  wide.
STEM  = P.get('stem', 76)     # straight vertical strokes, and \ diagonals
HAIR  = P.get('hair', 28)     # horizontals
THIN  = P.get('thin', 36)     # / diagonals (the pen's thin direction in old-style faces)
ROUND = P.get('round', 1.05)  # curves' heaviest point is this much heavier than a stem, so they look as heavy
ALPHA = P.get('alpha', 12)    # pen angle for curves: their stress tilts this far
A = STEM*ROUND/2
# choose B so a horizontal drawn at ALPHA is exactly HAIR
_s=math.sin(math.radians(ALPHA)); _c=math.cos(math.radians(ALPHA))
B = math.sqrt(max(1.0, ((HAIR/2)**2 - (A*_s)**2) / _c**2))

def width(theta, alpha):
    d=math.radians(theta-alpha); return 2*math.sqrt((A*math.sin(d))**2+(B*math.cos(d))**2)

def solve_alpha(theta, target):
    best=None
    for k in range(-900, 901):
        al=k/10
        err=abs(width(theta,al)-target)
        key=(round(err,1), abs(al-ALPHA))
        if best is None or key<best[0]: best=(key,al)
    return best[1]

def target_for(theta, opt):
    w=opt.get('w')
    if w=='thick': return STEM
    if w=='thin':  return THIN*1.1
    t=theta%180
    if t<15 or t>165: return HAIR
    if 75<=t<=105:    return STEM
    return STEM*0.97 if t>90 else THIN       # \ thick, / thin

DEBUG=[]
SERIF_OUT=34; SERIF_H=15; BR=22; SB=38; FANG=92
BALL=0.62*STEM
TOP=700*K; HANG_BOT=200*K

CP={k:int(v[2:],16) for k,v in json.load(open(ROOT/'sources'/'codepoints.json',encoding='utf-8')).items()}

def ymap(y, hang):
    """Fairfax centreline heights -> ours: flat bars (672/28/228) sit exactly on the line,
    round extremes (660/40/240) overshoot it slightly."""
    OV=8
    bot = HANG_BOT if hang else 0
    if y==672: return TOP-HAIR/2
    if y==660: return TOP+OV-HAIR/2
    if hang and y==228: return bot+HAIR/2
    if hang and y==240: return bot-OV+HAIR/2
    if not hang and y==28: return HAIR/2
    if not hang and y==40: return -OV+HAIR/2
    return y*K

def parse(d, hang):
    """-> list of pieces: ('L', [p0,p1]) or ('C', [pts...])"""
    t=d.split(); i=0; cur=None; pieces=[]
    while i<len(t):
        c=t[i]; i+=1
        if c=='M': cur=(float(t[i])*K, ymap(float(t[i+1]),hang)); i+=2
        elif c=='L':
            p=(float(t[i])*K, ymap(float(t[i+1]),hang)); i+=2; pieces.append(('L',[cur,p])); cur=p
        elif c=='C':
            a=(float(t[i])*K, ymap(float(t[i+1]),hang)); b=(float(t[i+2])*K, ymap(float(t[i+3]),hang)); e=(float(t[i+4])*K, ymap(float(t[i+5]),hang)); i+=6
            pts=[cur]
            for k in range(1,41):
                u=k/40; v=1-u
                pts.append((v**3*cur[0]+3*v*v*u*a[0]+3*v*u*u*b[0]+u**3*e[0], v**3*cur[1]+3*v*v*u*a[1]+3*v*u*u*b[1]+u**3*e[1]))
            pieces.append(('C',pts)); cur=e
    return pieces

def nib(c, a, b, alpha):
    e=affinity.scale(Point(0,0).buffer(1,quad_segs=20), a, b)
    return affinity.translate(affinity.rotate(e, alpha, origin=(0,0)), c[0], c[1])

def sweep(pts, alpha, ab=None):
    """ab: per-point (a,b) or None for the plain pen"""
    if ab is None:
        ls=LineString(pts); r=math.radians(alpha)
        t=affinity.scale(affinity.rotate(ls,-r,origin=(0,0),use_radians=True),1/A,1/B,origin=(0,0))
        return affinity.rotate(affinity.scale(t.buffer(1,quad_segs=24),A,B,origin=(0,0)),r,origin=(0,0),use_radians=True)
    nibs=[nib(p,a,b,alpha) for p,(a,b) in zip(pts,ab)]
    return unary_union([nibs[i].union(nibs[i+1]).convex_hull for i in range(len(nibs)-1)])

def unit(p,q):
    d=math.hypot(p[0]-q[0],p[1]-q[1]) or 1; return ((p[0]-q[0])/d,(p[1]-q[1])/d)

def ang_of(p,q): return math.degrees(math.atan2(q[1]-p[1], q[0]-p[0]))

def expand(strokes):
    """Split straight multi-segment strokes (V, A, ∀, Λ) into one stroke per segment, each with its own pen."""
    out=[]
    for st in strokes:
        d,t0,t1=st[:3]; opt=st[3] if len(st)>3 else {}
        if 'C' not in d.split() and d.count(' L ')>1:
            t=d.split(); pts=[]; i=0
            while i<len(t):
                if t[i] in 'ML': pts.append((t[i+1],t[i+2])); i+=3
                else: i+=1
            for j in range(len(pts)-1):
                out.append((f"M {pts[j][0]} {pts[j][1]} L {pts[j+1][0]} {pts[j+1][1]}", t0 if j==0 else 'N', t1 if j==len(pts)-2 else 'N', opt))
        else: out.append((d,t0,t1,opt))
    return out

def glyph(name, audit=None):
    strokes=expand(G[name])
    hang = all(min(float(y) for y in st[0].split()[2::3] if re.match(r'^-?\d',y)) >= 190 for st in strokes) if False else None
    ys=[float(v) for st in strokes for v in re.findall(r'-?\d+(?:\.\d+)?', st[0])[1::2]]
    hang = min(ys) >= 190
    bottom = HANG_BOT if hang else 0
    inks=[]; adds=[]
    for d,t0,t1,opt in strokes:
        pieces=parse(d,hang)
        straight = all(k=='L' for k,_ in pieces) and len(pieces)==1
        if straight:
            p0,p1=pieces[0][1]; th=ang_of(p0,p1)
            alpha=solve_alpha(th, target_for(th,opt))
            if audit is not None: audit.append((name, th%180, target_for(th,opt), round(width(th,alpha),1), alpha))
            pts=[p0]+[ (p0[0]+(p1[0]-p0[0])*k/20, p0[1]+(p1[1]-p0[1])*k/20) for k in range(1,21)]
        else:
            alpha=ALPHA; pts=[pieces[0][1][0]]
            for k,pp in pieces:
                if k=='L': pts += [(pp[0][0]+(pp[1][0]-pp[0][0])*j/12, pp[0][1]+(pp[1][1]-pp[0][1])*j/12) for j in range(1,13)]
                else: pts += pp[1:]
        start_curved = pieces[0][0]=='C'; end_curved = pieces[-1][0]=='C'
        cuts=[]; clefts=[]
        # ---- ends ----
        for which,term in ((0,t0),(1,t1)):
            if term in ('N','ball','cleft'): continue
            e = pts[0] if which==0 else pts[-1]; q = pts[1] if which==0 else pts[-2]
            u=unit(e,q); L=A*2
            if term in ('S','sL','sR','H'):
                g = bottom if u[1]<0 else TOP
                k=(g-e[1])/u[1] if u[1] else 0
                e2=(e[0]+u[0]*(k+30), e[1]+u[1]*(k+30))
                pts = [e2]+pts if which==0 else pts+[e2]
                cx=e[0]+u[0]*k
                cuts.append(box(cx-2*L, g, cx+2*L, g+2*L) if u[1]>0 else box(cx-2*L, g-2*L, cx+2*L, g))
                if term!='H': adds.append(('serif', term, cx, g, (u[1]>0, u[0])))
            else:
                x,y=e; ux,uy=u; W_=A+6; L_=A*1.2       # just the pen's overhang past the end, nothing else
                cuts.append(Polygon([(x-uy*W_, y+ux*W_),(x+uy*W_, y-ux*W_),(x+uy*W_+ux*L_, y-ux*W_+uy*L_),(x-uy*W_+ux*L_, y+ux*W_+uy*L_)]))
                if term[0] in 'bB': adds.append(('fang', term, x, y, (ux, width(0, alpha))))
        # ---- pen pressure ----
        n=len(pts); ab=[(A,B)]*n; varied=False
        for which,term,curvedend in ((0,t0,start_curved),(1,t1,end_curved)):
            if term=='N' and curvedend and not straight:      # a curve eases off as it runs into a stem
                span=max(2,int(n*0.14)); varied=True
                for k in range(span):
                    f=(1-k/span)**2; i=k if which==0 else n-1-k
                    ab[i]=(A*(1-0.40*f), B*(1-0.15*f))
        for which,term in ((0,t0),(1,t1)):
            if term not in ('ball','cleft'): continue
            varied=True
            seq=pts[::-1] if which==0 else pts[:]; sab=ab[::-1] if which==0 else ab[:]
            e=seq[-1]; u=unit(e,seq[-2]); u2=unit(seq[-2], seq[-12] if len(seq)>12 else seq[0])
            far=seq[max(0,len(seq)-1-int(len(seq)*0.35))]
            fx,fy=far[0]-e[0], far[1]-e[1]
            turn = 1 if (u[0]*fy-u[1]*fx)>0 else -1        # curl toward the side the rest of the letter is on
            r=0.58*STEM; curl=[]; a0=math.atan2(u[1],u[0]); p=e
            for k in range(1,9):
                a=a0+turn*math.radians(70)*k/8; p=(p[0]+math.cos(a)*r*0.15, p[1]+math.sin(a)*r*0.15); curl.append(p)
            m=max(3,int(len(seq)*0.22)); tot=m+len(curl)
            seq=seq+curl; sab=sab+[(A,B)]*len(curl)
            for k in range(tot):
                i=len(seq)-tot+k; w=((k+1)/tot)**2.2
                a_,b_=sab[i]; sab[i]=(a_+(r-a_)*w, b_+(r-b_)*w)
            if term=='cleft':
                c=curl[-1]; gx,gy=(250*K-c[0], 350*K-c[1]); gl=math.hypot(gx,gy); gx,gy=gx/gl,gy/gl
                px,py=-gy,gx; half=math.tan(math.radians(26))
                apex=(c[0]+gx*r*0.15, c[1]+gy*r*0.15); far=r*2.5     # a V cut into the ball, facing into the letter
                clefts.append(Polygon([apex,(apex[0]+gx*far+px*far*half, apex[1]+gy*far+py*far*half),(apex[0]+gx*far-px*far*half, apex[1]+gy*far-py*far*half)]))
            if which==0: seq,sab=seq[::-1],sab[::-1]
            pts,ab=seq,sab
            DEBUG.append(('ball',curl[-1],r))
        one = sweep(pts, alpha, ab if varied else None)
        for c in cuts: one=one.difference(c)
        for c in clefts:
            # only cut the ball itself, not strokes beyond it
            one=one.difference(c.intersection(Point(c.exterior.coords[0]).buffer(0.58*STEM*1.25)))
        inks.append(one)
    ov = 9 if any(' C ' in st[0] for st in strokes) else 0
    ink=unary_union(inks).intersection(box(-500, bottom-ov, 2000, TOP+ov))
    parts=[ink]
    for kind,term,x,y,extra in adds:
        if kind=='serif':
            up,slant=extra
            probe=ink.intersection(box(x-80, y-(SERIF_H+3 if up else -SERIF_H), x+80, y-(SERIF_H if up else -SERIF_H-3)))
            if probe.is_empty: continue
            gs=[probe] if probe.geom_type=='Polygon' else list(probe.geoms)
            near=min(gs,key=lambda g:abs((g.bounds[0]+g.bounds[2])/2-x)); x0,_,x1,_=near.bounds
            l = 0 if term=='sR' else SERIF_OUT; r = 0 if term=='sL' else SERIF_OUT
            sg=-1 if up else 1
            slab=box(x0-l, y if not up else y-SERIF_H, x1+r, y+SERIF_H if not up else y)
            yy=y+sg*SERIF_H; pc=[slab]
            for side,edge,reach in ((-1,x0,l),(1,x1,r)):
                if not reach or abs(slant)>0.2: continue
                rr=min(BR,reach)
                corner=box(min(edge-side*14,edge+side*rr),min(yy,yy+sg*rr*1.6),max(edge-side*14,edge+side*rr),max(yy,yy+sg*rr*1.6))
                circ=affinity.scale(Point(edge+side*rr, yy+sg*rr*1.6).buffer(rr,quad_segs=16),1,1.6)
                pc.append(corner.difference(circ).intersection(ink.buffer(rr*1.7)))
            parts.append(unary_union(pc))
        else:
            ux,w=extra
            dirs = {'bd':[-1],'bu':[1],'Bd':[-1],'Bu':[1],'bb':[-1,1]}[term]
            big=term[0]=='B'; mid = term=='bb'
            h=FANG*(1.45 if big else (0.62 if mid else 1)); base=FANG*(0.8 if big else (0.45 if mid else 0.6))
            for sg in dirs:
                yb=y - sg*w/2              # the bar's edge on the far side from where the fang points
                inner=[(x-ux*base, yb)]
                for k in range(1,9):
                    t=k/8; inner.append((x-ux*(base*(1-t)**0.75+8*t), yb+sg*(h+w)*t))
                parts.append(Polygon([(x+ux*2, yb),(x+ux*6, yb+sg*(h+w))]+inner[::-1]))
    g=unary_union(parts).buffer(0)
    g=g.buffer(1.5,join_style=2).buffer(-1.5,join_style=2)   # close hairline seams between strokes
    g=g.buffer(-1.2,join_style=2).buffer(1.2,join_style=2)   # drop slivers where a bar's pen pokes past a stem
    return g.simplify(0.4)

def ring_ccw(pts):
    a=0
    for i in range(len(pts)):
        x0,y0=pts[i]; x1,y1=pts[(i+1)%len(pts)]; a+=x0*y1-x1*y0
    return a>0

def draw(pen, geom, dx):
    polys=[geom] if geom.geom_type=='Polygon' else [g for g in geom.geoms if g.geom_type=='Polygon']
    for poly in polys:
        for ring,outer in [(poly.exterior,True)]+[(r,False) for r in poly.interiors]:
            pts=list(ring.coords)[:-1]
            if outer==ring_ccw(pts): pts=pts[::-1]
            pen.moveTo((round(pts[0][0]+dx),round(pts[0][1])))
            for p in pts[1:]: pen.lineTo((round(p[0]+dx),round(p[1])))
            pen.closePath()
