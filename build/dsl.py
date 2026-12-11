"""Hand-drawn outlines. A contour is a list of nodes; each node is (x, y, tangent) where tangent is
'h' (horizontal), 'v' (vertical), a number (degrees), or None for a corner. Between two nodes the
segment is a cubic whose handles run along the nodes' tangents, each t·chord long (t per node, default T).
A node may carry a 4th item: dict(t=..., tin=..., tout=..., line=True) where line makes the segment
leaving it straight."""
import math
from shapely.geometry import Polygon
from shapely.ops import unary_union
T=0.40

def _dir(tan):
    if tan is None: return None
    if tan=='h': return (1.0,0.0)
    if tan=='v': return (0.0,1.0)
    a=math.radians(tan); return (math.cos(a),math.sin(a))

def segments(nodes):
    n=len(nodes); segs=[]
    for i in range(n):
        a=nodes[i]; b=nodes[(i+1)%n]
        oa=a[3] if len(a)>3 else {}; ob=b[3] if len(b)>3 else {}
        p0=(a[0],a[1]); p1=(b[0],b[1])
        if oa.get('line') or (a[2] is None and b[2] is None):
            segs.append(('L',p0,p1)); continue
        d=math.dist(p0,p1); cx,cy=p1[0]-p0[0],p1[1]-p0[1]
        u0=_dir(a[2]); u1=_dir(b[2])
        t0=oa.get('tout',oa.get('t',T)); t1=ob.get('tin',ob.get('t',T))
        if u0 is None: c1=p0
        else:
            s=1 if u0[0]*cx+u0[1]*cy>=0 else -1; c1=(p0[0]+s*u0[0]*t0*d, p0[1]+s*u0[1]*t0*d)
        if u1 is None: c2=p1
        else:
            s=1 if u1[0]*cx+u1[1]*cy>=0 else -1; c2=(p1[0]-s*u1[0]*t1*d, p1[1]-s*u1[1]*t1*d)
        segs.append(('C',p0,c1,c2,p1))
    return segs

def flatten(nodes, step=40):
    pts=[]
    for s in segments(nodes):
        if s[0]=='L': pts.append(s[1])
        else:
            _,p0,c1,c2,p1=s
            for k in range(step):
                t=k/step; u=1-t
                pts.append((u**3*p0[0]+3*u*u*t*c1[0]+3*u*t*t*c2[0]+t**3*p1[0], u**3*p0[1]+3*u*u*t*c1[1]+3*u*t*t*c2[1]+t**3*p1[1]))
    return pts

def shape(*contours):
    """Contours combine even-odd: a contour inside another makes a hole."""
    g=None
    for c in contours:
        p=Polygon(flatten(c)).buffer(0)
        g=p if g is None else g.symmetric_difference(p)
    return g

def union(*gs): return unary_union(gs)
