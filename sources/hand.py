"""Serif Graflect: curved letters drawn by hand, outline by outline (final units: stems 76, hairlines 28,
bowls 84 at their thickest, tall letters 0-560, short ones hang 160-560, rounds overshoot 8)."""
from dsl import shape, union
HAND={}
def hand(name, strokes=()):
    def deco(f): HAND[name]=dict(geom=f, strokes=list(strokes)); return f
    return deco

# t: the o. Thin at top-left and bottom-right (stress leaning left), 84 at the sides.
@hand('t')
def t():
    outer=[(200,568,'h'),(408,360,'v'),(200,152,'h'),(-8,360,'v')]
    inner=[(186,540,'h',dict(t=0.44)),(326,374,'v',dict(t=0.44)),(214,180,'h',dict(t=0.44)),(76,346,'v',dict(t=0.44))]
    return shape(outer,inner)

# c: hairline top running out into a ball, full left side, thin bottom, flat-cut lower terminal.
@hand('c')
def c():
    return shape([
        (392,146,61),
        (200,-8,'h'),
        (-10,205,'v',dict(tout=0.50)),
        (385,568,'h',dict(tin=0.30)),
        (444,516,'v'), (404,474,'h'), (364,510,'v',dict(tout=0.3)),
        (326,540,'h',dict(tin=0.3,tout=0.20)),
        (74,212,'v',dict(tin=0.40)),
        (214,22,'h'),
        (360,162,61,dict(line=True)),
    ])

# j: an e whose lower terminal ends in a ball; hairline crossbar.
@hand('j')
def j():
    outer=[(370,234,'h',dict(t=0.39)),(412,192,'v',dict(t=0.39)),(398,134,64,dict(t=0.3)),(200,-8,'h'),(-10,215,'v',dict(tout=0.46)),
           (236,568,'h',dict(tin=0.36)),(410,420,'v',dict(tout=0.34)),(96,242,'h',dict(tin=0.55,tout=0.45)),(74,200,'v'),(214,22,'h'),
           (352,144,64,dict(t=0.3)),(328,196,'v',dict(t=0.39))]
    eye=[(104,270,'h',dict(tout=0.55)),(330,412,'v',dict(tin=0.30)),(232,540,'h'),(74,330,'v',dict(tout=0.5))]
    return shape(outer,eye)

# kh: a c whose top is a slanting stroke cut flat at the cap line, with a hairline arm from its belly.
@hand('kh')
def kh():
    body=[(146,560,58,dict(tout=0.30)),(-10,205,'v',dict(tin=0.42)),(200,-8,'h'),(392,146,61,dict(line=True)),(360,162,61),
          (214,22,'h'),(74,212,'v',dict(tout=0.42)),(196,560,58,dict(tin=0.30,line=True))]
    arm=[(60,258,'h',dict(tout=0.45)),(316,370,40,dict(tin=0.4,line=True)),(294,398,40,dict(tout=0.4)),(60,290,'h',dict(tin=0.45,line=True))]
    return union(shape(body),shape(arm))

# rr: a stem with a bowl hanging off its top bar; the bowl's tail rises into the stem and thins there.
@hand('rr', strokes=[("M 450 672 L 450 200", 'N','S')])
def rr():
    return shape([(360,560,None,dict(line=True)),(196,560,'h',dict(tout=0.5)),(-10,362,'v'),(156,152,'h',dict(tout=0.45)),
                  (342,330,50,dict(line=True,tin=0.30)),(342,376,44,dict(tout=0.30)),(168,182,'h',dict(tin=0.45)),(74,362,'v'),
                  (196,532,'h',dict(tin=0.5,line=True)),(360,532,None,dict(line=True))])

# f: a stem whose top arches over to the left and ends in a ball, with a small hook inside.
@hand('f', strokes=[("M 450 0 L 450 410", 'S','N')])
def f():
    arch=[(398,300,'v',dict(line=True)),(398,368,'v'),(200,568,'h',dict(tout=0.45)),(2,404,'v',dict(tin=0.42,tout=0.39)),(44,362,'h',dict(t=0.39)),
          (86,404,'v',dict(tin=0.39,tout=0.5)),(200,540,'h',dict(tin=0.45)),(322,368,'v',dict(line=True)),(322,300,'v',dict(line=True))]
    hook=[(84,168,None,dict(line=True)),(156,168,'v'),(240,276,'h'),(338,214,-62,dict(line=True)),(350,250,-62),(240,304,'h'),(84,182,'v',dict(line=True))]
    return union(shape(arch),shape(hook))

# s: the reversed S; balls at both ends, thin '/' spine.
@hand('s')
def s_():
    return shape([(44,362,'h',dict(t=0.39)),(2,404,'v',dict(tin=0.39,tout=0.42)),(200,568,'h'),(412,404,'v',dict(tout=0.42)),
                  (206,254,194,dict(t=0.30)),(76,156,'v',dict(tin=0.45)),(214,22,'h'),(316,166,'v',dict(t=0.39)),(358,206,'h',dict(t=0.39)),
                  (400,164,'v',dict(t=0.39,tout=0.42)),(200,-8,'h'),(-10,156,'v',dict(tout=0.42)),(194,306,194,dict(t=0.30)),(330,404,'v',dict(tin=0.45)),
                  (200,540,'h'),(86,404,'v',dict(t=0.39))])

# b: the 3; balls at both ends, a waist dug in on the right, the middle bar cut flat.
@hand('b')
def b():
    return shape([(44,362,'h',dict(t=0.39)),(2,404,'v',dict(tin=0.39,tout=0.42)),(200,568,'h'),(404,416,'v',dict(tout=0.5)),
                  (316,284,None),(416,150,'v',dict(tin=0.5)),(200,-8,'h'),(4,160,'v',dict(t=0.39)),(46,202,'h',dict(t=0.39)),
                  (88,160,'v',dict(t=0.39,tout=0.42)),(214,22,'h'),(332,152,'v',dict(t=0.44)),(220,268,'h',dict(t=0.44,line=True)),
                  (128,268,None,dict(line=True)),(128,294,None,dict(line=True)),(220,294,'h',dict(t=0.44)),(320,414,'v',dict(t=0.44)),
                  (200,540,'h'),(86,404,'v',dict(t=0.39))])

# š: a stem with an arm arching right into a ball.
@hand('š', strokes=[("M 50 0 L 50 700", 'S','sL')])
def sh():
    return shape([(60,396,50,dict(tout=0.35)),(236,540,'h',dict(tout=0.35)),(328,470,-80,dict(t=0.3)),(330,420,'v',dict(t=0.39)),
                  (372,378,'h',dict(t=0.39)),(414,420,'v',dict(t=0.39,tout=0.45)),(236,568,'h',dict(tout=0.42)),(60,456,50,dict(tin=0.42,line=True))])

# ž: an n.
@hand('ž', strokes=[("M 50 0 L 50 700", 'S','sL'), ("M 450 420 L 450 0", 'N','S')])
def zh():
    return shape([(60,396,50,dict(tout=0.35)),(236,540,'h',dict(tin=0.4)),(322,380,'v',dict(line=True)),(322,340,None,dict(line=True)),
                  (398,340,None,dict(line=True)),(398,380,'v'),(236,568,'h',dict(tout=0.45)),(60,456,50,dict(line=True))])

# th: a right stem whose foot sweeps down and left into a ball.
@hand('th', strokes=[("M 450 0 L 450 700", 'S','S')])
def th():
    return shape([(346,150,57,dict(tout=0.35)),(160,-8,'h'),(2,150,'v',dict(t=0.39)),(44,192,'h',dict(t=0.39)),(86,150,'v',dict(t=0.39,tout=0.4)),
                  (166,22,'h'),(346,214,57,dict(line=True))])

# dh: a u: the left stem bends round the bottom and rises into the right stem, thinning there.
@hand('dh', strokes=[("M 50 700 L 50 500", 'S','N'), ("M 450 700 L 450 200", 'S','S')])
def dh():
    return shape([(2,380,'v',dict(line=True)),(2,360,'v'),(160,152,'h',dict(tout=0.45)),(342,330,50,dict(line=True,tin=0.3)),(342,376,44,dict(tout=0.3)),
                  (168,182,'h',dict(tin=0.45)),(78,360,'v',dict(line=True)),(78,380,'v',dict(line=True))])

# rh: three stems, the first two bending round at the foot into the next.
@hand('rh', strokes=[("M 50 700 L 50 230", 'S','N'), ("M 287.5 500 L 287.5 230", 'F','N'), ("M 525 0 L 525 700", 'S','S')])
def rh():
    def bowl(x):
        return shape([(x+2,176,'v'),(x+118,-8,'h',dict(tout=0.45)),(x+214,150,70,dict(line=True)),(x+214,182,64),(x+124,22,'h',dict(tin=0.45)),(x+78,176,'v',dict(line=True))])
    return union(bowl(0),bowl(190))

@hand('v', strokes=[("M 50 0 L 50 700", 'S','sL'), ("M 287.5 480 L 287.5 0", 'N','S'), ("M 525 430 L 525 0", 'N','S')])
def v():
    def arch(x0,x1,yo,yi,dx=22,ti=54,to=40):
        m=(x0+x1)/2+8
        return shape([(x0+dx,yi,ti,dict(tout=0.38)),(m,540,'h',dict(tin=0.45,tout=0.42)),(x1-38,390,'v',dict(tin=0.5,line=True)),(x1-38,330,None,dict(line=True)),
                      (x1+38,330,None,dict(line=True)),(x1+38,390,'v',dict(tout=0.45)),(m-4,568,'h',dict(tin=0.45,tout=0.45)),(x0+dx,yo,to,dict(tin=0.38,line=True))])
    return union(arch(40,230,470,390),arch(230,420,450,385,dx=4,ti=58,to=50))

# d: the o with a stroke rising from its foot and curling right into its side.
@hand('d')
def d():
    ring=[(200,568,'h'),(408,360,'v'),(200,152,'h'),(-8,360,'v')]
    hole=[(186,540,'h',dict(t=0.44)),(326,374,'v',dict(t=0.44)),(214,180,'h',dict(t=0.44)),(76,346,'v',dict(t=0.44))]
    curl=[(136,170,None,dict(line=True)),(192,170,'v',dict(tout=0.45)),(232,368,58),(300,424,'h'),(352,408,-18,dict(line=True)),
          (352,436,-18),(300,452,'h'),(196,412,232),(136,250,'v',dict(line=True))]
    return union(shape(ring,hole),shape(curl).intersection(shape(ring)))

# n: P's bowl.
@hand('n', strokes=[("M 50 0 L 50 700", 'S','sL')])
def n():
    return shape([(60,560,None,dict(line=True)),(232,560,'h',dict(tout=0.5)),(418,412,'v',dict(tin=0.45,tout=0.45)),(232,266,'h',dict(tin=0.5,line=True)),
                  (60,266,None,dict(line=True)),(60,294,None,dict(line=True)),(232,294,'h',dict(tout=0.5)),(334,414,'v',dict(t=0.46)),
                  (232,532,'h',dict(tin=0.5,line=True)),(60,532,None,dict(line=True))])

# g: R's bowl (the leg is drawn as a stroke).
@hand('g', strokes=[("M 50 0 L 50 700", 'S','sL'), ("M 170 350 L 470 0", 'N','S', {'x':0,'under':1})])
def g():
    return shape([(60,560,None,dict(line=True)),(244,560,'h',dict(tout=0.5)),(412,413,'v',dict(tin=0.45,tout=0.45)),(244,266,'h',dict(tin=0.5,line=True)),
                  (60,266,None,dict(line=True)),(60,294,None,dict(line=True)),(244,294,'h',dict(tout=0.5)),(328,414,'v',dict(t=0.46)),
                  (244,532,'h',dict(tin=0.5,line=True)),(60,532,None,dict(line=True))])

# ng: D's bowl.
@hand('ng', strokes=[("M 50 0 L 50 700", 'sL','sL')])
def ng():
    return shape([(60,560,None,dict(line=True)),(120,560,'h',dict(tout=0.55)),(414,280,'v',dict(t=0.5)),(120,0,'h',dict(tin=0.55,line=True)),
                  (60,0,None,dict(line=True)),(60,28,None,dict(line=True)),(120,28,'h',dict(tout=0.55)),(330,280,'v',dict(t=0.52)),
                  (120,532,'h',dict(tin=0.55,line=True)),(60,532,None,dict(line=True))])

# l: the lower bowl.
@hand('l', strokes=[("M 50 700 L 50 0", 'S','sL')])
def l():
    return shape([(60,294,None,dict(line=True)),(244,294,'h',dict(tout=0.5)),(414,147,'v',dict(t=0.45)),(244,0,'h',dict(tin=0.5,line=True)),
                  (60,0,None,dict(line=True)),(60,28,None,dict(line=True)),(244,28,'h',dict(tout=0.5)),(330,148,'v',dict(t=0.46)),
                  (244,266,'h',dict(tin=0.5,line=True)),(60,266,None,dict(line=True))])

# m: B, the upper bowl a little smaller, the waist dug in.
@hand('m', strokes=[("M 50 0 L 50 700", 'sL','sL')])
def m():
    return shape([(60,560,None,dict(line=True)),(236,560,'h',dict(tout=0.5)),(398,418,'v',dict(tin=0.45,tout=0.5)),(300,282,None),
                  (418,148,'v',dict(tin=0.5,tout=0.45)),(244,0,'h',dict(tin=0.5,line=True)),(60,0,None,dict(line=True)),(60,28,None,dict(line=True)),
                  (244,28,'h',dict(tout=0.5)),(334,148,'v',dict(t=0.46)),(244,268,'h',dict(tin=0.5,line=True)),(60,268,None,dict(line=True)),
                  (60,294,None,dict(line=True)),(236,294,'h',dict(tout=0.5)),(316,418,'v',dict(t=0.46)),(236,532,'h',dict(tin=0.5,line=True)),
                  (60,532,None,dict(line=True))])

# p: the thick diagonal (a stroke) with a bowl swinging out of it; the foot runs left into a fang.
@hand('p', strokes=[("M 495 700 L 30 235", 'S','F', {'w':'thick'}), ("M 250 28 L 0 28", 'N','bu')])
def p():
    return shape([(88,262,32,dict(tout=0.4)),(206,302,'h',dict(tin=0.4,tout=0.5)),(412,158,'v',dict(t=0.45)),(200,0,'h',dict(tin=0.5,line=True)),
                  (170,0,None,dict(line=True)),(170,28,None,dict(line=True)),(200,28,'h',dict(tout=0.5)),(328,158,'v',dict(t=0.46)),
                  (206,274,'h',dict(tout=0.4)),(106,232,32,dict(tin=0.4,line=True))])

# x: the second stroke rises, hooks over to the left and ends in a ball.
@hand('x', strokes=[("M 450 700 L 50 0", 'S','S'), ("M 450 0 L 290 330", 'S','N', {'w':'thick'})])
def x():
    return shape([(265,280,116),(199,416,116,dict(tout=0.35)),(96,568,'h',dict(tin=0.5)),(6,460,'v'),(2,340,'v',dict(t=0.39)),
                  (46,294,'h',dict(t=0.39)),(90,338,'v',dict(t=0.39,tout=0.3)),(70,400,'v',dict(tin=0.3)),(70,470,'v'),(100,538,'h',dict(tout=0.45)),
                  (133,384,116,dict(tin=0.35,line=True)),(199,248,116,dict(line=True))])
