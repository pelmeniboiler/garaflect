"""Draws Garaflect's letters. Straight strokes come from build/pen.py; curves are swept with a round nib whose
width follows the stroke's direction, smoothly (no kink at the thinnest point):
    w(θ) = HAIR + (W_MAX − HAIR) · s²(1 + ε²) / (s² + ε²),   s = sin(θ − φ)
and is then smoothed along the stroke. Letters in sources/hand.py replace their curves with outlines drawn by hand;
their stems, serifs and fangs are still drawn here."""
import re, sys, math, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'sources'), str(ROOT/'build')]
from strokes import G
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
import pen as D4          # ymap, expand, target widths for straight strokes, outline writer

P_ = {}
K=0.8; STEM=D4.STEM; HAIR=D4.HAIR; THIN=D4.THIN
PHI   = P_.get('phi', 12)          # stress angle, degrees
POW   = P_.get('pow', 0.62)        # <1: curves stay heavy longer and thin only near the stress
W_MAX = STEM*P_.get('round', 1.10) # rounds a little heavier than straight stems, so they look equal
TOP=D4.TOP; HANG_BOT=D4.HANG_BOT
SERIF_OUT=34; SERIF_H=15; BR=22; SB=38; FANG=92
BALL_R=0.58*STEM

EPS = P_.get('eps', 0.20)          # how soon a curve leaves its hairline: smooth at the thinnest point, no cusp
def wcurve(theta):
    s2=math.sin(math.radians(theta-PHI))**2
    return HAIR + (W_MAX-HAIR)*s2*(1+EPS*EPS)/(s2+EPS*EPS)

def ang_of(p,q): return math.degrees(math.atan2(q[1]-p[1], q[0]-p[0]))
def unit(p,q):
    d=math.hypot(p[0]-q[0],p[1]-q[1]) or 1; return ((p[0]-q[0])/d,(p[1]-q[1])/d)

def ribbon(pts, ws, bias=None):
    """Outline of a centreline with a width at each point: quads between neighbours, unioned.
    bias moves the ink toward one side (+ = left of the direction of travel)."""
    n=len(pts); L=[]; R=[]
    if bias is None: bias=[0]*n
    src=list(pts); pts=list(pts)
    for i in range(n):
        a=src[max(0,i-1)]; b=src[min(n-1,i+1)]
        tx,ty=b[0]-a[0], b[1]-a[1]; l=math.hypot(tx,ty) or 1
        pts[i]=(pts[i][0]-ty/l*bias[i], pts[i][1]+tx/l*bias[i])
    for i in range(n):
        a=pts[max(0,i-1)]; b=pts[min(n-1,i+1)]
        tx,ty=b[0]-a[0], b[1]-a[1]; l=math.hypot(tx,ty) or 1; nx,ny=-ty/l, tx/l
        h=ws[i]/2; L.append((pts[i][0]+nx*h, pts[i][1]+ny*h)); R.append((pts[i][0]-nx*h, pts[i][1]-ny*h))
    # each edge is smoothed along its own length, so no corner or lump survives inside a stroke
    SM=P_.get('smooth',40)
    for E in (L,R):
        for _ in range(SM):
            E[1:-1]=[((E[i-1][0]+2*E[i][0]+E[i+1][0])/4,(E[i-1][1]+2*E[i][1]+E[i+1][1])/4) for i in range(1,n-1)]
    quads=[Polygon([L[i],L[i+1],R[i+1],R[i]]).buffer(0) for i in range(n-1)]
    return unary_union(quads)

def endcut(e,u,w):
    """What lies past a flat end: as wide as the stroke and a little more, no further, so nothing else is cut."""
    a=w/2+6; L=w*0.7
    return Polygon([(e[0]-u[1]*a,e[1]+u[0]*a),(e[0]+u[1]*a,e[1]-u[0]*a),(e[0]+u[1]*a+u[0]*L,e[1]-u[0]*a+u[1]*L),(e[0]-u[1]*a+u[0]*L,e[1]+u[0]*a+u[1]*L)])

NIB=W_MAX-HAIR
def _fair_ring(coords, iters):
    pts=list(coords)[:-1]
    # even spacing first, so the fairing acts by length
    L=[0]
    for i in range(1,len(pts)+1): L.append(L[-1]+math.dist(pts[i-1],pts[i%len(pts)]))
    n=max(24,int(L[-1]/3)); out=[]; j=1
    for k in range(n):
        t=L[-1]*k/n
        while L[j]<t: j+=1
        a=pts[j-1]; b=pts[j%len(pts)]; f=(t-L[j-1])/((L[j]-L[j-1]) or 1)
        out.append((a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f))
    P=out; m=len(P)
    for it in range(iters):
        lam=0.5 if it%2==0 else -0.53          # Taubin: smooth without shrinking
        P=[(P[i][0]+lam*((P[i-1][0]+P[(i+1)%m][0])/2-P[i][0]), P[i][1]+lam*((P[i-1][1]+P[(i+1)%m][1])/2-P[i][1])) for i in range(m)]
    return P

def fair(geom, iters):
    """Fair a stroke's outline: every corner a sweep leaves (the tips of a counter, the inside of a turn) is
    eased into the curve around it, without the stroke getting thinner."""
    polys=[geom] if geom.geom_type=='Polygon' else [g for g in getattr(geom,'geoms',[]) if g.geom_type=='Polygon']
    out=[]
    for pg in polys:
        ext=_fair_ring(pg.exterior.coords, iters); holes=[_fair_ring(h.coords, iters) for h in pg.interiors]
        out.append(Polygon(ext, holes).buffer(0))
    return unary_union(out)

def sweep_nib(pts, kk, rd):
    """A broad nib held at the stress angle, its corners rounded to a hairline: a segment NIB·k long at PHI,
    thickened by a disc of radius rd. Its sweep's outline is the nib's own corners moving along the path, so the
    outline is as smooth as the path, whatever the weight does."""
    vx,vy=math.cos(math.radians(PHI))*NIB/2, math.sin(math.radians(PHI))*NIB/2
    n=len(pts); shapes=[]
    def nib(i):
        x,y=pts[i]; k=kk[i]; r=rd[i]
        return [Point(x+vx*k,y+vy*k).buffer(r,quad_segs=16), Point(x-vx*k,y-vy*k).buffer(r,quad_segs=16)]
    prev=nib(0)
    for i in range(1,n):
        cur=nib(i); shapes.append(unary_union(prev+cur).convex_hull); prev=cur
    return unary_union(shapes)

def sweep(pts, ws, bias=None):
    """A round nib whose size follows the width, swept along the centreline: the outline is the envelope of
    the circles, so it is smooth wherever the widths are, and the inside of a tight curve can't fold."""
    n=len(pts)
    if bias is None: bias=[0]*n
    c=[]
    for i in range(n):
        a=pts[max(0,i-1)]; b=pts[min(n-1,i+1)]
        tx,ty=b[0]-a[0], b[1]-a[1]; l=math.hypot(tx,ty) or 1
        c.append((pts[i][0]-ty/l*bias[i], pts[i][1]+tx/l*bias[i]))
    discs=[Point(c[i]).buffer(ws[i]/2, quad_segs=24) for i in range(n)]
    hulls=[unary_union([discs[i],discs[i+1]]).convex_hull for i in range(n-1)]
    return unary_union(hulls)

def dense(pieces):
    pts=[pieces[0][1][0]]; kinds=[]
    for k,pp in pieces:
        if k=='L':
            n=max(2,int(math.dist(pp[0],pp[1])/4))
            pts += [(pp[0][0]+(pp[1][0]-pp[0][0])*j/n, pp[0][1]+(pp[1][1]-pp[0][1])*j/n) for j in range(1,n+1)]
            kinds += ['L']*n
        else:
            # resample the Bézier evenly by length
            seg=pp; acc=[0]
            for i in range(1,len(seg)): acc.append(acc[-1]+math.dist(seg[i-1],seg[i]))
            n=max(4,int(acc[-1]/3)); j=1
            for s in range(1,n+1):
                t=acc[-1]*s/n
                while j<len(acc)-1 and acc[j]<t: j+=1
                f=(t-acc[j-1])/((acc[j]-acc[j-1]) or 1)
                pts.append((seg[j-1][0]+(seg[j][0]-seg[j-1][0])*f, seg[j-1][1]+(seg[j][1]-seg[j-1][1])*f))
            kinds += ['C']*n
    return pts, kinds

def glyph(name):
    hand=None
    import hand as H
    hand=H.HAND.get(name)
    strokes=D4.expand(hand['strokes'] if hand else G[name])
    ys=[float(v) for st in D4.expand(G[name]) for v in re.findall(r'-?\d+(?:\.\d+)?', st[0])[1::2]]
    hang=min(ys)>=190; bottom=HANG_BOT if hang else 0
    straight_glyph = not hand and all('C' not in st[0].split() for st in strokes)
    inks=[]; adds=[]
    for d,t0,t1,opt in strokes:
        pieces=D4.parse(d,hang)
        straight = len(pieces)==1 and pieces[0][0]=='L'
        pts,kinds=dense(pieces)
        n=len(pts)
        if straight:
            th=ang_of(pts[0],pts[-1]); w0=D4.target_for(th,opt); ws=[w0]*n; bias=[0]*n
        else:
            ws=[]
            for i in range(n):
                a=pts[max(0,i-1)]; b=pts[min(n-1,i+1)]; th=ang_of(a,b)
                ws.append(wcurve(th) if kinds[max(0,i-1)]=='C' or kinds[min(len(kinds)-1,i)]=='C' else (HAIR if abs(math.sin(math.radians(th)))<0.26 else STEM))
            # smooth the widths a little along the stroke so the L/C hand-overs don't step
            BL=P_.get('blend',120)   # a bar meeting a curve: the width changes over this length, not at once
            arc=[0]
            for i in range(1,n): arc.append(arc[-1]+math.dist(pts[i-1],pts[i]))
            bounds=[arc[i] for i in range(1,n-1) if kinds[i-1]!=kinds[i]]
            bias=[0]*n
            if bounds:
                # a bar running into a curve: the outside edge carries on from the bar's edge, the weight grows inward
                wbar0=min(ws[i] for i in range(n) if kinds[min(i,len(kinds)-1)]=='L')
                for i in range(n):
                    k=6; a=pts[max(0,i-k)]; c=pts[min(n-1,i+k)]; b_=pts[i]
                    cr=(b_[0]-a[0])*(c[1]-b_[1])-(b_[1]-a[1])*(c[0]-b_[0])
                    sg=math.tanh(cr/P_.get('sgk',8.0))
                    near=min(abs(arc[i]-b) for b in bounds)
                    fade=max(0.0,1-near/(P_.get('fadeL',1.0)*P_.get('blend',120)))          # inward near the bar, even further on
                    fade=fade*fade*(3-2*fade)
                    bias[i]=sg*fade*max(0,ws[i]-wbar0)/2
                for _ in range(60):
                    bias=[bias[0]]+[(bias[i-1]+2*bias[i]+bias[i+1])/4 for i in range(1,n-1)]+[bias[-1]]
                src=ws[:]
                for bi,b in enumerate(bounds):
                    j=min(range(n),key=lambda q:abs(arc[q]-b))       # the hand-over point
                    wbar=src[j-1] if kinds[j-1]=='L' else src[j+1]    # the bar keeps its width
                    side=1 if kinds[min(j,len(kinds)-1)]=='C' else -1 # the curve's side of it
                    for i in range(n):
                        dd=(arc[i]-b)*side
                        if 0<=dd<BL:
                            t=dd/BL; t=t*t*(3-2*t)
                            ws[i]=wbar*(1-t)+src[i]*t
            # a curve running into another stroke thins as it gets there
            for which,term in ((0,t0),(1,t1)):
                if term!='N': continue
                span=max(3,int(n*0.12))
                for k in range(span):
                    i=k if which==0 else n-1-k; f=(1-k/span)**2
                    ws[i]=ws[i]*(1-f)+min(ws[i],max(HAIR*1.1,ws[i]*0.6))*f
        if not straight:
            # weight changes slowly along the stroke, never at a point: the widths are smoothed by length
            closed=math.dist(pts[0],pts[-1])<1
            for _ in range(int(P_.get('wsig',18)**2*2)):
                if closed:
                    ws=[(ws[i-1]+2*ws[i]+ws[(i+1)%n])/4 for i in range(n)]
                else:
                    ws=[(ws[0]*3+ws[1])/4]+[(ws[i-1]+2*ws[i]+ws[i+1])/4 for i in range(1,n-1)]+[(ws[-1]*3+ws[-2])/4]
            # the outside of a curve is kept smooth and full; the weight is taken from (or given to) the inside,
            # the way a counter is drawn inside an outer shape. A bowl hanging off a bar keeps the bar's edge.
            sgs=[]
            for i in range(n):
                k=6
                if closed: a=pts[(i-k)%(n-1)]; c_=pts[(i+k)%(n-1)]
                else: a=pts[max(0,i-k)]; c_=pts[min(n-1,i+k)]
                b_=pts[i]
                cr=(b_[0]-a[0])*(c_[1]-b_[1])-(b_[1]-a[1])*(c_[0]-b_[0])
                sgs.append(math.tanh(cr/P_.get('sgk',6.0)))
            for _ in range(40):
                if closed: sgs=[(sgs[i-1]+2*sgs[i]+sgs[(i+1)%n])/4 for i in range(n)]
                else: sgs=[sgs[0]]+[(sgs[i-1]+2*sgs[i]+sgs[i+1])/4 for i in range(1,n-1)]+[sgs[-1]]
            OV=P_.get('ov',10)
            if bounds:
                wb=min(ws[i] for i in range(n) if kinds[min(i,len(kinds)-1)]=='L')
                wout=[]
                for i in range(n):
                    near=min(abs(arc[i]-b) for b in bounds); t=min(1,near/(2*BL)); t=t*t*(3-2*t)
                    wout.append(wb+2*OV*t)
            else:
                wout=[W_MAX]*n
            bias=[-P_.get('bscale',0.0)*sgs[i]*(wout[i]-ws[i])/2 for i in range(n)]
            kk=[]
            for i in range(n):
                a=pts[max(0,i-1)]; b=pts[min(n-1,i+1)]; th=ang_of(a,b)
                isC=kinds[max(0,i-1)]=='C' or kinds[min(len(kinds)-1,i)]=='C'
                kk.append(1.0 if isC or abs(math.sin(math.radians(th)))>=0.26 else 0.0)
            if bounds:
                src=kk[:]
                for b in bounds:
                    j=min(range(n),key=lambda q:abs(arc[q]-b)); side=1 if kinds[min(j,len(kinds)-1)]=='C' else -1
                    kb=src[j-1] if side==1 else src[min(n-1,j+1)]
                    for i in range(n):
                        dd=(arc[i]-b)*side
                        if 0<=dd<BL:
                            t=dd/BL; t=t*t*(3-2*t); kk[i]=kb*(1-t)+src[i]*t
            for which,term in ((0,t0),(1,t1)):
                if term!='N': continue
                span=max(3,int(n*0.12))
                for k in range(span):
                    i=k if which==0 else n-1-k; f=(1-k/span)**2
                    kk[i]=kk[i]*(1-0.55*f)
            rd=[HAIR/2]*n
        else:
            kk=[0]*n; rd=[0]*n
        cuts=[]; extra=[]
        for which,term in ((0,t0),(1,t1)):
            e=pts[0] if which==0 else pts[-1]; q=pts[1] if which==0 else pts[-2]; u=unit(e,q)
            we=ws[0] if which==0 else ws[-1]
            if term=='N':
                if straight and opt.get('x',1):            # carry the end on past the join so corners and points close up
                    e2=(e[0]+u[0]*we*0.6, e[1]+u[1]*we*0.6)
                    if which==0: pts.insert(0,e2); ws.insert(0,we); bias.insert(0,bias[0]); kk.insert(0,kk[0]); rd.insert(0,rd[0])
                    else: pts.append(e2); ws.append(we); bias.append(bias[-1]); kk.append(kk[-1]); rd.append(rd[-1])
                own=[q for i,q in enumerate(pts) if (i>40 if which==0 else i<len(pts)-41)]
                lands_on_self=any(math.dist(q,e)<we for q in own)       # j's bar ends on its own bowl: no cut there
                if not straight and math.dist(pts[0],pts[-1])>1 and not lands_on_self: cuts.append(endcut(e,u,we))     # no round cap poking out of the join
                continue
            if term=='F' and not straight:
                cuts.append(endcut(e,u,we))
                continue
            if term in ('S','sL','sR','H'):
                g=bottom if u[1]<0 else TOP
                k=(g-e[1])/u[1] if u[1] else 0
                e2=(e[0]+u[0]*(k+30), e[1]+u[1]*(k+30))
                if which==0: pts.insert(0,e2); ws.insert(0,we); bias.insert(0,bias[0]); kk.insert(0,kk[0]); rd.insert(0,rd[0])
                else: pts.append(e2); ws.append(we); bias.append(bias[-1]); kk.append(kk[-1]); rd.append(rd[-1])
                cx=e[0]+u[0]*k
                cuts.append(box(cx-200, g, cx+200, g+200) if u[1]>0 else box(cx-200, g-200, cx+200, g))
                if term!='H': adds.append(('serif',term,cx,g,(u[1]>0,u[0])))
            elif term in ('bd','bu','Bd','Bu','bb'):
                adds.append(('fang',term,e[0],e[1],(u[0],we)))
                if not straight: cuts.append(endcut(e,u,we))
            elif term in ('ball','cleft'):
                # the pen carries on, curling toward the letter, and swells into a round drop
                seq=pts if which==1 else pts[::-1]; sw=ws if which==1 else ws[::-1]
                far=seq[max(0,len(seq)-1-int(len(seq)*0.35))]
                fx,fy=far[0]-e[0],far[1]-e[1]
                turn=1 if (u[0]*fy-u[1]*fx)>0 else -1
                r=BALL_R; a0=math.atan2(u[1],u[0]); p=e; curl=[]
                for k in range(1,11):
                    a=a0+turn*math.radians(80)*k/10; p=(p[0]+math.cos(a)*r*0.11, p[1]+math.sin(a)*r*0.11); curl.append(p)
                if term=='cleft':
                    # a heart: the stroke runs into its point, the cleft between its lobes at the free end
                    ang=a0+turn*math.radians(P_.get('heart_turn',15)); tx,ty=math.cos(ang),math.sin(ang)
                    we=sw[-1]; hs=max(we,STEM*0.95)/20*P_.get('heart',1.0)   # 20 = the heart's width where the stroke meets it
                    c=(e[0]+tx*3*hs, e[1]+ty*3*hs); hp=[]
                    for k in range(200):
                        t=2*math.pi*k/200
                        hx=16*math.sin(t)**3; hy=13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
                        hp.append((c[0]+(hy*tx - hx*ty)*hs, c[1]+(hy*ty + hx*tx)*hs))
                    extra.append(Polygon(hp).buffer(0))
                    adds.append(('hfillet',(e[0]-tx*2*hs, e[1]-ty*2*hs),hs*9))
                    continue
                m=max(4,int(len(seq)*0.2)); tot=m+len(curl)
                seq=seq+curl; sw=sw+[sw[-1]]*len(curl)
                sk=(kk if which==1 else kk[::-1])+[kk[-1] if which==1 else kk[0]]*len(curl)
                sr=(rd if which==1 else rd[::-1])+[HAIR/2]*len(curl)
                for k in range(tot):
                    i=len(seq)-tot+k; t=(k+1)/tot; w=t**2.4
                    sw[i]=sw[i]+(2*r*0.92-sw[i])*w
                    sr[i]=HAIR/2+(r*0.92-HAIR/2)*w; sk[i]=sk[i]*(1-w)
                extra.append(Point(curl[-1]).buffer(r*0.92, quad_segs=24)); adds.append(('fillet',curl[-1],r))
                if which==1: pts,ws=seq,sw; bias=bias+[bias[-1]]*len(curl); kk,rd=sk,sr
                else: pts,ws=seq[::-1],sw[::-1]; bias=[bias[0]]*len(curl)+bias; kk,rd=sk[::-1],sr[::-1]
        one=unary_union([(ribbon(pts,ws) if straight else sweep(pts,ws,bias if len(bias)==len(pts) else None))]+extra)
        if not straight:
            # a pen's sweep leaves corners where its two edges cross (the tips of a counter, the inside of a
            # tight turn); rounding the stroke's inside corners, stroke by stroke, takes them out
            one=fair(one, P_.get('fair',30))
        for c in cuts: one=one.difference(c)
        if straight: one=one.intersection(box(-500,bottom,2000,TOP))
        if 'under' in opt: one=one.intersection(box(-500,-500,2000,pts[0][1]+HAIR/2))   # a leg that hangs from a bar stays under it
        inks.append(one)
    if hand: inks.append(hand['geom']())
    ink=unary_union(inks)
    if straight_glyph: ink=ink.intersection(box(-500,bottom,2000,TOP))   # points of V, A… sit on the line
    parts=[ink]; hearts=[]
    for item in adds:
        kind=item[0]
        if kind=='serif':
            _,term,x,y,(up,slant)=item
            probe=ink.intersection(box(x-80, y-(SERIF_H+3 if up else -SERIF_H), x+80, y-(SERIF_H if up else -SERIF_H-3)))
            if probe.is_empty: continue
            gs=[probe] if probe.geom_type=='Polygon' else list(probe.geoms)
            near=min(gs,key=lambda g:abs((g.bounds[0]+g.bounds[2])/2-x)); x0,_,x1,_=near.bounds
            l=0 if term=='sR' else SERIF_OUT; r=0 if term=='sL' else SERIF_OUT; sg=-1 if up else 1
            slab=box(x0-l, y if not up else y-SERIF_H, x1+r, y+SERIF_H if not up else y)
            yy=y+sg*SERIF_H; pc=[slab]
            for side,edge,reach in ((-1,x0,l),(1,x1,r)):
                if not reach or abs(slant)>0.2: continue
                rr=min(BR,reach)
                corner=box(min(edge-side*14,edge+side*rr),min(yy,yy+sg*rr*1.6),max(edge-side*14,edge+side*rr),max(yy,yy+sg*rr*1.6))
                circ=affinity.scale(Point(edge+side*rr, yy+sg*rr*1.6).buffer(rr,quad_segs=16),1,1.6)
                pc.append(corner.difference(circ).intersection(ink.buffer(rr*1.7)))
            parts.append(unary_union(pc))
        elif kind=='fang':
            _,term,x,y,(ux,w)=item
            dirs={'bd':[-1],'bu':[1],'Bd':[-1],'Bu':[1],'bb':[-1,1]}[term]
            big=term[0]=='B'; mid=term=='bb'
            h=FANG*(1.45 if big else (0.62 if mid else 1)); base=FANG*(0.8 if big else (0.45 if mid else 0.6))
            for sg in dirs:
                yb=y-sg*w/2; inner=[(x-ux*base,yb)]
                for k in range(1,9):
                    t=k/8; inner.append((x-ux*(base*(1-t)**0.75+8*t), yb+sg*(h+w)*t))
                parts.append(Polygon([(x+ux*2,yb),(x+ux*6,yb+sg*(h+w))]+inner[::-1]))
        elif kind=='heart':
            hearts.append(item)
    g=unary_union(parts).buffer(0)
    for item in adds:
        if item[0]=='hfillet':
            _,c,rad=item; zone=Point(c).buffer(rad); k=rad*0.35
            g=g.union(g.intersection(Point(c).buffer(rad*1.6)).buffer(k,quad_segs=16).buffer(-k,quad_segs=16).intersection(zone))
            continue
        if item[0]!='fillet': continue
        _,c,r=item; zone=Point(c).buffer(r*2.6)
        # fill the sharp inside corner where the stroke meets its ball, as a pen would
        k=r*0.45
        local=g.intersection(zone).buffer(k,quad_segs=16).buffer(-k,quad_segs=16)
        g=g.union(local.intersection(Point(c).buffer(r*2.2)))
    for _,c,(gx,gy),R in hearts:
        # the stroke is the heart's point; at the far side of the drop a V notch, its two lobes rounded
        px,py=-gy,gx; depth=R*P_.get('notch',0.6); half=math.radians(P_.get('notch_angle',40))
        apex=(c[0]+gx*(R-depth), c[1]+gy*(R-depth)); L=R*2
        notch=Polygon([apex,(apex[0]+gx*L+px*L*math.tan(half), apex[1]+gy*L+py*L*math.tan(half)),
                             (apex[0]+gx*L-px*L*math.tan(half), apex[1]+gy*L-py*L*math.tan(half))])
        g=g.difference(notch.intersection(Point(c).buffer(R*1.3)))
        disc=Point(c).buffer(R*1.15); k=R*0.28
        local=g.intersection(disc).buffer(-k,quad_segs=16).buffer(k,quad_segs=16)
        g=g.difference(disc).union(local).union(g.intersection(disc).difference(Point(c).buffer(R*0.98))).buffer(0)
    if hand:   # slivers trapped where a hand-drawn curve meets a stroke are filled
        polys=[g] if g.geom_type=='Polygon' else [q for q in g.geoms if q.geom_type=='Polygon']
        g=unary_union([Polygon(q.exterior,[r for r in q.interiors if Polygon(r).area>1500]) for q in polys])
    g=g.buffer(1.5,join_style=2).buffer(-1.5,join_style=2)
    g=g.buffer(-1.2,join_style=2).buffer(1.2,join_style=2)
    return g.simplify(0.3)
