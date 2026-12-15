"""The Cleft Cantor — Vasto Lorde. Local front is -Y; sole plane is Z=0.

The eye sockets and the passage through the breast are built as loops, not
painted disks or unapplied cutters. Everything is left in sculptable parts.
"""
from math import sin, cos, pi, tau, sqrt, floor, exp
from sculpt import mesh, plate, sweep, M


def add(a, b): return tuple(x+y for x, y in zip(a, b))
def sub(a, b): return tuple(x-y for x, y in zip(a, b))
def mul(a, k): return tuple(x*k for x in a)
def dot(a, b): return sum(x*y for x, y in zip(a, b))
def unit(a): return mul(a, 1/max(sqrt(dot(a, a)), 1.e-10))
def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def mix(a, b, t): return add(mul(a, 1-t), mul(b, t))
def yaw(p, r):
    x,y,z = p
    return (x*cos(r)-y*sin(r), x*sin(r)+y*cos(r), z)


def curve(knots, t, closed=False):
    """Interpolating spline; useful for both outlines and section dimensions."""
    n = len(knots)
    f = (t % 1)*n if closed else max(0., min(1., t))*(n-1)
    i = floor(f); k = f-i
    def at(j): return knots[j % n if closed else max(0, min(n-1, j))]
    return tuple(.5*(2*b+(-a+c)*k+(2*a-5*b+4*c-d)*k*k+
                     (-a+3*b-3*c+d)*k*k*k)
                 for a,b,c,d in zip(at(i-1), at(i), at(i+1), at(i+2)))


class Part:
    def __init__(self, name, place=lambda p:p, hand=1):
        self.name, self.place, self.hand = name, place, hand

    def child(self, name, fn, hand=1):
        return Part(self.name+' / '+name, lambda p:self.place(fn(p)), self.hand*hand)

    def side(self, s):
        return self.child('R' if s>0 else 'L', lambda p:(p[0]*s,p[1],p[2]),s)

    def surface(self, name, v, f, mats, ids=(), smooth=True):
        if isinstance(mats, str): mats = [mats]
        f = f if self.hand>0 else [tuple(reversed(q)) for q in f]
        o = mesh(self.name+' / '+name, [self.place(p) for p in v], f, mats[0], smooth)
        for m in mats[1:]: o.data.materials.append(M[m])
        for poly, slot in zip(o.data.polygons, ids): poly.material_index = slot
        return o

    def sweep(self, name, p, r, mat, aspect=1., sides=16):
        return sweep(self.name+' / '+name,[self.place(q) for q in p],r,mat,
                     aspect=aspect,sides=sides,steps=5)

    def plate(self, name, p, bulge, mat, thickness=.035):
        # Local bulge is a direction, not a position.
        delta = sub(self.place(add(p[0], bulge)),self.place(p[0]))
        return plate(self.name+' / '+name,[self.place(q) for q in p],delta,mat,thickness)


def barrel(part, name, rings, mats, shade=None, closed=False, reverse=False):
    """Skin a stack of equal-valence sections. 'closed' returns to first ring."""
    h=len(rings); n=len(rings[0]); f=[]; ids=[]
    for j in range(h if closed else h-1):
        a=j*n; b=((j+1)%h)*n
        for k in range(n):
            q=(k+1)%n
            f.append((a+k,a+q,b+q,b+k)); ids.append(shade(j,k) if shade else 0)
    if not closed:
        f.extend([tuple(range(n-1,-1,-1)),tuple(range((h-1)*n,h*n))]); ids.extend([0,0])
    if reverse: f=[p[::-1] for p in f]
    return part.surface(name,[p for line in rings for p in line],f,mats,ids)


def frame(path, t, front):
    d=unit(sub(curve(path,t+.0001)[:3],curve(path,t-.0001)[:3]))
    axis=unit(cross(front,d)); return axis,unit(cross(d,axis))


# Broken-ogive section. The wide cutting planes, arris and turned-under back
# are in the mesh itself. The same section recurs in hair, blades and claws.
SECTION=[(1,0),(.84,.30),(.39,.58),(.16,.54),(.025,1),(-.10,.77),
         (-.64,.39),(-.91,.24),(-1,0),(-.66,-.35),(-.07,-.59),(.59,-.41)]


def feather(part,name,knots,mats,front=(0,-1,0),kind='plain',notch=False):
    # A knot is (x,y,z, half-width, keel height).
    if isinstance(mats,str): mats=[mats]
    h=(len(knots)-1)*7+1; rings=[]
    for j in range(h):
        t=j/(h-1); p=curve(knots,t); u,v=frame(knots,t,front)
        w=max(.001,p[3]); d=max(.001,p[4]); ring=[]
        for x,y in SECTION:
            chip = 1-.32*exp(-((t-.68)/.029)**2)*max(0,-x)**2 if notch else 1
            ring.append(add(p[:3],add(mul(u,w*x*chip),mul(v,d*y))))
        rings.append(ring)
    def shade(j,k):
        if kind=='blade': return 1 if k in (0,7,8,11) else (2 if k in (4,5) else 0)
        if kind=='lock': return 1 if k in (2,3,4) else 0
        if kind=='nail': return int(j/(h-1)>.65)
        return 0
    return barrel(part,name,rings,mats,shade)


def height_row(rows,z):
    # Hermite radius interpolation on non-uniformly spaced latitudes.
    if z<=rows[0][0]: return rows[0][1:]
    if z>=rows[-1][0]: return rows[-1][1:]
    i=next(i for i in range(len(rows)-1) if z<=rows[i+1][0])
    a,b,c,d=[rows[min(len(rows)-1,max(0,j))] for j in (i-1,i,i+1,i+2)]
    dz=c[0]-b[0]; t=(z-b[0])/dz
    return tuple((2*t**3-3*t*t+1)*b[k]+(t**3-2*t*t+t)*dz*(c[k]-a[k])/(c[0]-a[0])+
                 (-2*t**3+3*t*t)*c[k]+(t**3-t*t)*dz*(d[k]-b[k])/(d[0]-b[0])
                 for k in range(1,len(b)))


def skin_at(rows,z,a,offset=0):
    x,y,w,d=height_row(rows,z)
    return (x+(w+offset)*sin(a),y-(d+offset)*cos(a),z)


def flesh(part,name,rows,mat):
    zs=[a[0]+(b[0]-a[0])*i/4 for a,b in zip(rows,rows[1:]) for i in range(4)]+[rows[-1][0]]
    return barrel(part,name,[[skin_at(rows,z,tau*i/40) for i in range(40)] for z in zs],mat)


def scute(part,name,rows,trace,mat,keel=.07):
    """A pointed, domed skin following the changing girth/twist of a limb.
    Trace: height, azimuth, angular half-span. Return along an embedded sole.
    """
    rings=[]; n=25
    for j in range((len(trace)-1)*6+1):
        t=j/((len(trace)-1)*6); z,a,arc=curve(trace,t); q=[]
        for k in range(n):
            h=tau*k/n; side=cos(h); crown=sin(h)
            lift=(.013+keel*(.26+.74*sin(pi*t)**.65)*crown*(1-.47*abs(side))
                  if crown>=0 else -.018+.008*crown)
            q.append(skin_at(rows,z,a+side*max(.008,arc),lift))
        rings.append(q)
    # x=cos(h) follows increasing azimuth, y=sin(h) points away
    # from the limb; azimuth cross outward points DOWN.
    return barrel(part,name,rings,mat,reverse=trace[-1][0]>trace[0][0])


def chest(body):
    # Right silhouette: waist, floating rib, axilla, acromion, clavicular notch.
    # The loop starts at 3 o'clock and winds CCW as seen from the front.
    outer=[(.69,3.84),(.81,4.15),(.86,4.39),(.73,4.51),(.38,4.56),(.0,4.54),
           (-.38,4.56),(-.73,4.51),(-.86,4.39),(-.81,4.15),(-.69,3.84),
           (-.57,3.58),(-.47,3.36),(-.39,3.23),(-.20,3.18),(0,3.16),
           (.20,3.18),(.39,3.23),(.47,3.36),(.57,3.58)]
    def outline(t): return curve(outer,t,True)
    def hollow(t):
        a=tau*t
        return (.393*cos(a)*(1+.15*sin(a)),3.88+.427*sin(a))
    # x/z blend from aperture to outline, depth, extra lateral rounding.
    # Front lip -> chest -> back -> return through the black cut wall.
    sections=[(.00,-.342,.03),(.048,-.374,.035),(.135,-.378,.05),(.39,-.390,.095),
              (.66,-.347,.13),(.90,-.260,.12),(1.,-.095,.055),(.99,.075,.03),
              (.88,.22,-.04),(.48,.285,-.045),(.12,.259,-.026),(.006,.209,-.018),
              (-.018,.153,0),(-.022,.07,0),(-.020,-.17,0),(-.012,-.294,0)]
    n=100; rings=[]
    for f,y,side in sections:
        ring=[]
        for k in range(n):
            t=k/n; x,z=mix(hollow(t),outline(t),f)
            ring.append((x,y+side*(abs(x)/.85)**1.5,z))
        rings.append(ring)
    def surface_id(j,k):
        if j==0:return 1
        if j==1:return 3
        if j==11:return 1
        if j>=12:return 2
        return 0
    barrel(body,'perforate thorax',rings,['hide','bone','void','horn'],surface_id,True,True)
    # Collarbones and ribs frame rather than cross the lumen. Each rib wraps
    # all the way around the flank; there is NO spine behind the breast hole.
    for s in (-1,1):
        p=body.side(s)
        p.plate('collar fan',[(.018,-.335,4.43),(.24,-.32,4.50),(.69,-.18,4.53),
                (.89,-.095,4.40),(.72,-.275,4.33),(.47,-.330,4.24),
                (.34,-.357,4.18),(.22,-.37,4.29),(.055,-.36,4.33)],(0,-.095,.018),'ivory')
        for j,(x,z,lo,hi) in enumerate([(.342,4.085,.71,4.30),(.407,3.91,.71,4.14),
                                          (.383,3.733,.66,3.97),(.29,3.555,.57,3.77)]):
            feather(p,'costal arch %d'%(j+1),[(x,-.351,z,.012,.013),
                    ((x+lo)/2,-.357,z+.041,.057,.048),(lo,-.209,hi-.08,.090,.067),
                    (lo+.065,-.014,hi,.091,.06),(lo-.012,.166,hi+.043,.071,.048),
                    (lo-.188,.255,hi+.026,.022,.025)], 'bone',(1,-.68,.13))
        # Scapulae are short lateral sails on the back, not a rear bib.
        p.plate('scapular vane',[(.31,.24,4.49),(.71,.183,4.48),(.87,.070,4.34),
                (.72,.20,4.06),(.50,.245,3.84),(.44,.262,4.10)],(.04,.095,.012),'bone')
        p.sweep('costal root',[(.16,-.32,3.44),(.27,-.322,3.38),(.38,-.216,3.27),
                (.39,-.14,3.12),(.34,-.12,3.04)],[.011,.044,.052,.045,.012],'muscle',.7)
    body.plate('manubrial seal',[(0,-.374,4.282),(.074,-.373,4.354),(.056,-.366,4.451),
               (0,-.367,4.483),(-.058,-.366,4.448),(-.072,-.373,4.354)],(0,-.033,0),'gold',.017)


def abdomen(body):
    rows=[(2.39,.025,.08,.14,.14),(2.51,.035,.065,.36,.265),(2.69,.04,.065,.49,.328),
          (2.82,.026,.049,.47,.31),(3.0,-.005,.021,.36,.254),(3.19,-.021,.006,.40,.27),
          (3.36,-.012,.012,.435,.282),(3.43,0,.01,.31,.24)]
    flesh(body,'pelvic girdle & waist',rows,'hide')
    for s in (-1,1):
        p=body.side(s)
        for j,(z,w) in enumerate([(3.255,.24),(3.085,.222),(2.929,.201)]):
            p.plate('rectus leaf %d'%j,[(.018,-.255,z+.078),(w*.73,-.238,z+.10),
                    (w,-.19,z+.045),(w*.91,-.222,z-.015),(.060,-.270,z-.085),
                    (.014,-.267,z-.055)],(s*.006,-.046,0),'muscle',.028)
        p.plate('iliac blade',[(.07,-.273,2.77),(.25,-.286,2.86),(.42,-.164,2.98),
                (.52,.02,2.96),(.53,.09,2.75),(.42,-.073,2.60),(.19,-.244,2.52)],
                (.058,-.088,.018),'bone')
        p.sweep('inguinal tendon',[(.405,-.125,2.69),(.31,-.241,2.61),(.18,-.257,2.50),
                (.087,-.19,2.46)],[.04,.055,.045,.01],'horn',.7)
        p.plate('sacral wing',[(.045,.318,2.93),(.38,.225,2.87),(.46,.19,2.64),
                (.23,.296,2.51),(.084,.319,2.63)],(.02,.055,-.015),'hide')
    body.plate('pubic keel',[(-.21,-.242,2.68),(0,-.275,2.77),(.21,-.242,2.68),
               (.139,-.255,2.52),(.015,-.209,2.385),(-.14,-.24,2.51)],(0,-.085,-.01),'horn')


def legs(root):
    for near in (False,True):
        s=1 if near else -1
        ankle=(.57,-.30,0) if near else (-.69,.52,0)
        rot=.23 if near else -.51
        def place(p): return add(ankle,yaw((s*p[0],p[1],p[2]),rot))
        leg=root.child('Leg '+('R • bearing' if near else 'L • trailing'),place,s)
        # p is in ankle coordinates; z, mediolateral offset, fore/aft offset,
        # half breadth, half depth. Knee is advanced, calf belly sits behind it.
        ctl=[(.23,0,0,.123,.14),(.42,-.01,.016,.129,.15),(.67,.018,.040,.134,.153),
             (.89,.035,.067,.173,.187),(1.15,.017,.046,.209,.216),
             (1.36,-.004,-.068,.162,.163),(1.53,.024,-.157,.182,.188),
             (1.68,.015,-.127,.198,.209),(1.95,-.065,-.067,.242,.262),
             (2.22,-.133,.01,.284,.284),(2.48,-.190,.084,.264,.277),
             (2.66,-.20,.125,.218,.212),(2.74,-.20,.116,.140,.16)]
        if not near:
            ctl=[(z+.105*(1-z/2.74),x-.33*(z/2.74)**1.5,
                  y-.32*(z/2.74)**1.6-.30*exp(-((z-1.49)/.53)**2),w,d) for z,x,y,w,d in ctl]
        else:
            ctl=[(z,x,y+.15*(z/2.74)**2,w,d) for z,x,y,w,d in ctl]
        flesh(leg,'continuous flexor mass',ctl,'hide')
        # Follow the actual flexed leg, including the change in knee height.
        def tr(rows):
            return [(z+(.105*(1-z/2.74) if not near else 0),a,w) for z,a,w in rows]
        scute(leg,'vastus lateralis',ctl,tr([(1.66,.40,.04),(1.83,.60,.53),(2.15,.65,.72),
              (2.40,.76,.68),(2.55,.99,.37),(2.65,1.28,.025)]),'muscle',.066)
        scute(leg,'femoral crest',ctl,tr([(1.84,.99,.015),(2.045,1.32,.35),(2.29,1.42,.49),
              (2.50,1.54,.55),(2.62,1.82,.09)]),'bone',.058)
        scute(leg,'medial teardrop',ctl,tr([(1.57,-.57,.04),(1.73,-.68,.43),(1.91,-.61,.49),
              (2.12,-.52,.34),(2.36,-.41,.022)]),'muscle',.045)
        scute(leg,'gastrocnemius',ctl,tr([(.59,2.4,.03),(.93,2.55,.47),(1.16,2.62,.71),
              (1.31,2.72,.44),(1.39,2.84,.02)]),'muscle',.05)
        scute(leg,'sabre greave',ctl,tr([(.34,.06,.02),(.52,.03,.55),(.88,.09,.77),
              (1.14,.22,.91),(1.29,.17,.73),(1.39,-.04,.43),(1.43,-.32,.02)]),'bone',.095)
        scute(leg,'tibial arris',ctl,tr([(.42,.04,.015),(.67,.032,.08),(.99,.07,.115),
              (1.22,.17,.14),(1.34,.10,.015)]),'ivory',.114)
        scute(leg,'floating kneecap',ctl,tr([(1.335,-.025,.02),(1.46,-.03,.73),
              (1.56,-.06,1.02),(1.65,.04,.82),(1.73,.24,.15),(1.77,.33,.025)]),'ivory',.09)
        def sole(p):
            x,y,z=p
            return (x,y,z+(0 if near else .255*max(0.,y+.445)))
        foot=leg.child('Foot',sole)
        instep=[(.015,0,-.045,.139,.255),(.042,0,-.06,.171,.272),(.105,0,-.074,.182,.298),
                (.176,0,-.089,.179,.285),(.243,-.006,-.048,.150,.235),(.329,-.004,.0,.136,.151),
                (.385,0,.01,.12,.12)]
        flesh(foot,'arched instep',instep,'hide')
        scute(foot,'cupped heel',instep,[(.048,pi,.63),(.095,pi,1.38),(.173,pi,1.59),
              (.232,pi,1.22),(.287,pi,.58)],'horn',.044)
        scute(foot,'metatarsal shield',instep,[(.112,.03,.82),(.17,.01,1.31),(.22,.01,1.13),
              (.28,.04,.77),(.342,.11,.27)],'bone',.056)
        # Three independently grounded ceramic unguals. No plinth under them.
        for j,(dx,length,w) in enumerate([(-.121,.52,.083),(-.003,.615,.092),(.124,.512,.079)]):
            def toe(p): return add((dx,-.18,0),yaw(p,(j-1)*.13))
            toe_part=foot.child('Digit '+str(j+1),toe); length-=.18
            rr=[(.0,0,-length*.52,w*.77,length*.49),(.023,0,-length*.54,w*.96,length*.50),
                (.077,0,-length*.49,w,length*.5),(.116,0,-length*.39,w*.85,length*.43),
                (.147,0,-length*.27,w*.59,length*.33),(.158,0,-length*.23,w*.35,length*.20)]
            flesh(toe_part,'ungual',rr,'bone' if j==2 else 'ivory')


def arms(body):
    for s in (-1,1):
        near=s==1; arm=body.side(s)
        shoulder=(.81,.005,4.39)
        elbow=(1.18,.12,3.61) if near else (1.27,.13,3.86)
        wrist=(1.525,-.284,2.976) if near else (1.615,-.438,4.034)
        # Continuous elbow and radioulnar twist, with the biceps and long
        # head of the triceps pulling away on different arcs.
        b=mix(shoulder,elbow,.47); f=mix(elbow,wrist,.46)
        arm.sweep('arm / brachium',[shoulder,add(shoulder,(.12,.017,-.125)),b,
                  mix(shoulder,elbow,.78),elbow],[.196,.239,.203,.159,.148],'hide',1.03,28)
        arm.sweep('arm / biceps',[add(shoulder,(.02,-.10,-.07)),add(b,(-.018,-.10,.044)),
                  add(b,(.02,-.124,-.086)),add(elbow,(.01,-.088,.01))],
                  [.059,.15,.144,.051],'muscle',.86,24)
        arm.sweep('arm / triceps',[add(shoulder,(.09,.10,-.05)),add(b,(.051,.10,0)),
                  add(elbow,(.015,.075,.11)),elbow],[.104,.154,.10,.07],'hide',1.,20)
        arm.sweep('arm / supinator',[elbow,mix(elbow,wrist,.21),f,mix(elbow,wrist,.73),wrist],
                  [.16,.202,.183,.13,.093],'muscle',.92,28)
        feather(arm,'arm / ulnar splint',[(*add(elbow,(-.078,-.082,.047)),.06,.07),
                (*add(mix(elbow,wrist,.23),(-.055,-.135,.01)),.14,.081),
                (*add(f,(-.038,-.141,.016)),.136,.069),
                (*add(mix(elbow,wrist,.79),(-.014,-.089,.02)),.094,.056),
                (*add(wrist,(.008,-.061,-.014)),.057,.044)],'bone')
        # Deltoid: full rounded cap under a pair of directional shell petals.
        arm.sweep('arm / deltoid',[(.70,.008,4.40),(.82,-.005,4.40),(.922,.0,4.32),
                  mix(shoulder,elbow,.40)],[.148,.239,.227,.118],'hide',1.04,28)
        arm.plate('arm / acromial shell',[(.69,-.157,4.48),(.79,-.104,4.589),(.93,.02,4.58),
                  (1.045,.071,4.45),(1.08,.003,4.326),(1.046,-.124,4.217),
                  (.929,-.201,4.292),(.79,-.186,4.365)],(.044,-.078,.065),'bone')
        if near:
            blade=[(1.113,.138,3.84,.027,.047),(1.265,.164,3.70,.122,.115),
                   (1.421,.12,3.47,.181,.114),(1.586,.039,3.206,.187,.10),
                   (1.754,-.066,2.91,.157,.085),(1.866,-.216,2.58,.108,.066),
                   (1.893,-.362,2.29,.057,.037),(1.836,-.515,2.045,.003,.003)]
        else:
            blade=[(1.109,.20,3.93,.02,.028),(1.28,.169,3.824,.117,.095),
                   (1.505,.052,3.769,.15,.114),(1.75,-.09,3.753,.163,.09),
                   (1.997,-.245,3.787,.124,.071),(2.23,-.413,3.895,.07,.041),
                   (2.436,-.56,4.057,.024,.019),(2.522,-.642,4.173,.003,.003)]
        feather(arm,'arm / falcate radius',blade,['bone','ivory','horn'],(0,-1,.12),'blade',near)
        # Oblique notches ground the long blade in the elbow, like gill slits.
        for j in range(3):
            t=.19+.086*j; pos=curve(blade,t); u,v=frame(blade,t,(0,-1,.12))
            def relief(tu,tv):return add(pos[:3],add(mul(u,pos[3]*tu),mul(v,pos[4]*tv)))
            arm.sweep('arm / flute %d'%j,[relief(.78,.35),relief(.47,.57),relief(.17,.59),
                      relief(.04,.96)],[.002,.012,.012,.002],'horn',.66,9)
        hand(arm,wrist,near)


def hand(arm,wrist,near):
    d=unit((.225,-.25,-1) if near else (.86,-.37,.49))
    across=unit(cross((0,-1,.12),d)); back=unit(cross(d,across))
    def axes(p): return add(wrist,add(mul(across,p[0]),add(mul(back,p[1]),mul(d,p[2]))))
    palm=arm.child('Hand',axes)
    flesh(palm,'palm',[(0,0,0,.092,.080),(.09,-.007,.006,.128,.094),
          (.197,-.006,.001,.156,.089),(.257,.006,-.008,.141,.077),(.28,.01,-.01,.096,.056)],'hide')
    # In this basis +Y is the surface facing the viewer.
    palm.plate('knuckle fan',[(-.098,.062,.05),(.087,.075,.063),(.128,.052,.213),
               (.073,.063,.267),(-.121,.052,.226)],(0,.039,0),'bone',.018)
    for j in range(4):
        x=(j-1.5)*.074; k=(1-abs(j-1.15)*.155); end=(.63 if near else .67)*k
        spread=(j-1.5)*(.028 if near else .055)
        p=[(x,-.004,.224),(x+spread*.28,.008,.322),
           (x+spread*.74,-.011 if near else .037,end-.169),
           (x+spread,-.061 if near else .032,end-.084)]
        palm.sweep('finger %d • flexor'%j,p,[.048,.050,.039,.030],'hide',.88,14)
        x1,y1,z1=p[-1]
        feather(palm,'finger %d • hook'%j,[(*p[-2],.038,.031),(*p[-1],.037,.036),
                (x1+spread*.10,y1-.048,z1+.066,.025,.026),
                (x1+spread*.08,y1-.112,z1+.091,.002,.002)],['bone','tip'],(0,1,0),'nail')
    palm.sweep('thumb / saddle',[(-.093,-.006,.094),(-.169,-.015,.15),
               (-.218,-.045,.216),(-.224,-.094,.272)],[.074,.071,.056,.041],'hide',1,16)
    feather(palm,'thumb / hook',[(-.209,-.047,.207,.046,.042),(-.226,-.092,.273,.045,.043),
            (-.209,-.146,.313,.025,.028),(-.159,-.176,.325,.002,.002)],['ivory','tip'],(0,1,0),'nail')


def mane(head):
    # The nape streams back and to the left. Short coverts lie on long locks;
    # their carved medial flutes catch the light without a mass of wire hairs.
    for row,count in [(0,15),(1,13)]:
        for j in range(count):
            a=-1.64+3.29*j/(count-1)+(.059 if row else 0)
            sx=sin(a); cy=cos(a); left=max(0,-sx); right=max(0,sx)
            seed=sin(j*71.3+row*2.8); w=.130+.028*(.5+.5*seed)
            root=(.30*sx,.095+.235*cy,.17+.14*cy+.105*row)
            # Tips directly behind the sternum stop above the aperture.
            tip=(1.08*sx-.32*cy-.19*left, .43+.49*cy+.20*left,
                 -.66-.56*left+.035*right+.114*seed)
            if row:
                tip=(tip[0]*.84-.06,tip[1]+.025,tip[2]*.65+.065+.055*seed)
            shoulder=(.51*sx-.082*cy,.244+.343*cy,.18+.216*cy+.145*row)
            bow=(.78*sx-.194*cy,.348+.48*cy,.009+.118*cy+.139*row)
            hock=mix(bow,tip,.60)
            hock=(hock[0]+.125*sx,hock[1]+.065,hock[2]+.044)
            knots=[(*root,w*.60,.055),(*shoulder,w*1.08,.102),(*bow,w*1.18,.093),
                   (*hock,w*.76,.067),(*tip,.002,.002)]
            dark=('hide','horn') if j%5==2 and not row else ('muscle','horn')
            feather(head,'mane / %s %02d'%('covert' if row else 'sickle',j+1),knots,dark,
                    unit((sx*.76,cy-.22,.84)),'lock')


def crown(part,near):
    # Twisted rather than rotationally symmetric: six broad flutes, fine growth
    # steps at the root, and oblique boundaries between the three horn layers.
    if near:
        path=[(.272,.105,.209,.166,.155),(.385,.138,.379,.173,.164),
              (.604,.196,.552,.14,.139),(.87,.222,.73,.116,.124),
              (1.048,.191,.989,.090,.104),(1.075,.087,1.22,.063,.08),
              (.992,-.082,1.414,.038,.047),(.877,-.292,1.547,.002,.002)]
    else:
        path=[(.266,.121,.213,.16,.164),(.424,.169,.405,.171,.164),
              (.704,.238,.525,.145,.142),(.995,.306,.671,.114,.12),
              (1.212,.299,.901,.094,.095),(1.278,.229,1.112,.071,.072),
              (1.256,.08,1.278,.048,.053),(1.167,-.105,1.395,.003,.003)]
    n=42; h=99; rings=[]
    for j in range(h):
        t=j/(h-1); q=curve(path,t); u,v=frame(path,t,(0,-1,.03)); ring=[]
        for i in range(n):
            a=tau*i/n; phase=6*a-3.8*t+.48*sin(5*t)
            growth=max(0,sin(t*(77 if near else 71)+1.3*cos(a)))**4
            r=1+.068*cos(phase)+.018*cos(phase*2)+.048*growth*(1-t)**2
            ring.append(add(q[:3],add(mul(u,max(.001,q[3])*cos(a)*r),mul(v,max(.001,q[4])*sin(a)*r))))
        rings.append(ring)
    def glaze(j,k):
        t=j/(h-1); a=tau*k/n
        if t>.804+.024*cos(a-.6)+.012*cos(3*a):return 2
        if t>.46+.05*cos(a+1)+.027*sin(5*a-2*t):return 1
        return 0
    barrel(part,'crown / full antler',rings,['bone','horn','tip'],glaze)
    # One recurved front tine; the corresponding tine on the other horn
    # healed short. Its flat, pale fracture face is modelled, not duplicated.
    if near:
        feather(part,'crown / echo tine',[(.396,.115,.37,.097,.080),(.48,.042,.506,.094,.085),
                (.541,-.066,.680,.066,.065),(.525,-.161,.833,.037,.04),
                (.458,-.221,.931,.002,.003)],['bone','ivory','horn'],(0,-1,.15),'blade')
    else:
        k=[(.411,.12,.38,.102,.094),(.47,.041,.486,.090,.082),(.50,-.047,.576,.065,.067)]
        feather(part,'crown / broken tine',k,'bone')
        q=k[-1]; u,v=frame(k,1.,(0,-1,0)); d=unit(sub(q[:3],k[-2][:3]))
        part.plate('crown / exposed dentine',[add(q[:3],add(mul(u,q[3]*x*.83),mul(v,q[4]*y*.81)))
                   for x,y in SECTION],mul(d,.011),'ivory',.014)


def mask(head):
    skull=[(-.416,0,.008,.114,.116),(-.342,0,.013,.193,.171),(-.206,0,.021,.279,.232),
           (-.032,0,.042,.332,.278),(.161,0,.062,.349,.289),(.302,0,.066,.301,.249),
           (.396,0,.067,.214,.190),(.43,0,.058,.084,.089)]
    flesh(head,'cranial shadow',skull,'void')
    def face(x,z):return -.410+.228*(abs(x)/.423)**1.79+.091*((z-.013)/.51)**2
    # Each mask half is an orbital vault. Outer landmarks: temple, vault,
    # sagittal fracture, piriform notch, canine root and zygomatic process.
    boundary=[(.429,.096),(.418,.212),(.352,.323),(.251,.397),(.122,.424),(.027,.411),
              (.016,.291),(.048,.205),(.019,.133),(.033,.04),(.018,-.054),
              (.062,-.096),(.087,-.183),(.176,-.19),(.25,-.132),(.364,-.105),(.411,-.01)]
    orbit=[(.365,.078),(.335,.102),(.301,.103),(.257,.086),(.211,.067),(.156,.048),
           (.110,.027),(.087,.009),(.093,-.017),(.114,-.043),(.144,-.059),
           (.182,-.066),(.220,-.058),(.256,-.040),(.298,-.003),(.335,.028),(.361,.053)]
    for s in (-1,1):
        p=head.side(s); shift=.014 if s<0 else -.007; n=85
        def shell_xz(t,h):
            x,z=mix(curve(orbit,t,True),curve(boundary,t,True),h)
            if h>.58:
                # Fault meanders right and left of the median; not a straight stripe.
                x+=s*.033*sin(26*z+.25)*max(0,1-abs(x)/.119)*(h-.58)/.42
            return x,z
        def bowl(x,z):return face(x,z)+shift
        rings=[]
        for h,y in [(0,-.016),(.085,-.034),(.23,-.041),(.56,-.039),(.90,-.02),(1,0),
                    (1,.042),(.55,.066),(0,.065)]:
            ring=[]
            for k in range(n):
                x,z=shell_xz(k/n,h); ring.append((x,bowl(x,z)+y,z))
            rings.append(ring)
        barrel(p,'mask / orbital vault',rings,['ivory','bone'],lambda j,k:int(j>=5),True,True)
        # Recess floor is behind the turned socket wall; eye sits inside it.
        rim=[curve(orbit,k/n,True) for k in range(n)]; center=(.222,.023)
        sock=[]
        for scale,off in [(1.11,.118),(1.11,.072),(.66,.089),(.035,.101)]:
            xzs=[mix(center,r,scale) for r in rim]; sock.append([(x,bowl(x,z)+off,z) for x,z in xzs])
        barrel(p,'orbit / ink well',sock,'void')
        eye=[(.105,-.014,.002),(.155,-.017,.016),(.213,-.002,.020),(.267,.029,.012),(.319,.058,.001)]
        feather(p,'orbit / witchlight',[(x,bowl(x,z)+.070,z,w,.009) for x,z,w in eye],'glow')
        # Raised superciliary ridge sweeps back into the horn. Singular incisor
        # bridge drops in front of the black nasal cavity on either side.
        pts=[(.039,.105),(.118,.102),(.231,.135),(.332,.165),(.412,.14)]
        feather(p,'mask / brow knife',[(x,bowl(x,z)-.04,z,w,d) for (x,z),w,d in
                zip(pts,[.018,.043,.054,.047,.006],[.016,.036,.05,.037,.009])],'ivory')
        nose=[(.061,.134,.034,.028,-.026),(.037,.061,.026,.032,-.044),
              (.045,-.019,.021,.031,-.055),(.069,-.087,.019,.022,-.043),
              (.086,-.15,.023,.017,-.022),(.109,-.168,.019,.013,-.016)]
        feather(p,'mask / piriform buttress',[(x,bowl(x,z)+y,z,w,d) for x,z,w,d,y in nose],'ivory')
        p.sweep('mask / jugal arch',[(.33,bowl(.33,-.081),-.081),(.389,-.157,-.108),
                (.38,-.058,-.174),(.31,-.018,-.189)],[.039,.059,.05,.032],'bone',.84,18)
        feather(p,'mask / ascending jaw',[(.342,-.036,-.129,.061,.051),(.346,-.099,-.216,.079,.07),
                (.255,-.195,-.305,.063,.057),(.144,-.283,-.360,.069,.056),
                (.015,-.294,-.387,.052,.052)],'bone')
        # Interlocking dental arcade. Long canines break the lower silhouette.
        for j,(x,z,l) in enumerate([(.084,-.17,.087),(.141,-.179,.112),(.208,-.157,.177),(.272,-.124,.089)]):
            y=bowl(x,z)+.008
            feather(p,'mask / tooth %d'%j,[(x,y,z+.023,.041,.036),(x+.006,y-.004,z-.017,.040,.033),
                    (x+.012,y+.002,z-.55*l,.027,.026),(x+.007,y+.016,z-l,.002,.003)],'ivory')
        for j,(x,y,z) in enumerate([(.113,-.285,-.332),(.251,-.214,-.279)]):
            feather(p,'jaw / cusp %d'%j,[(x,y,z,.035,.030),(x+.004,y-.015,z+.045,.028,.024),
                    (x-.004,y-.024,z+.104,.002,.002)],'bone')
        # Tiny maxillary foramina (inlaid dark bevels) and a single temple seam.
        for j in range(3):
            x=.211+.038*j; z=-.104+.014*j
            feather(p,'mask / lacuna %d'%j,[(x-.011,bowl(x-.011,z)-.041,z+.008,.002,.002),
                    (x,bowl(x,z)-.044,z,.009,.004),(x+.007,bowl(x+.007,z)-.042,z-.012,.002,.002)],'horn')
        crown(p,s>0)
    # Two electrum sutures bridge the displaced porcelain, high on the brow.
    for j,(x,z) in enumerate([(-.017,.338),(.016,.254)]):
        head.sweep('mask / repair staple %d'%j,[(x-.049,face(x-.049,z)+.005,z-.015),
                   (x-.047,face(x-.047,z)-.031,z-.019),(x+.048,face(x+.048,z)-.042,z+.014),
                   (x+.052,face(x+.052,z)-.011,z+.019)],[.010,.012,.012,.01],'gold',.85,12)


def build():
    root=Part('Cantor')
    def poise(p):
        x,y,z=p
        return add(yaw((x,y,0),.175),(.072*(z-3.58)-.012,-.076*(z-3.36),z-.067*x))
    body=root.child('Trunk',poise)
    legs(root); abdomen(body); chest(body); arms(body)
    flesh(body,'throat',[(4.425,0,.006,.244,.199),(4.52,0,.018,.235,.203),
          (4.65,.003,-.007,.172,.165),(4.78,.004,-.059,.186,.167),
          (4.90,0,-.087,.202,.163)],'hide')
    for s in (-1,1):
        p=body.side(s)
        p.sweep('sternomastoid',[(.074,-.166,4.505),(.141,-.138,4.604),
                (.164,-.129,4.738),(.205,-.142,4.845)],[.034,.048,.043,.025],'muscle',.84)
    # Cant the mask independently of the shoulders. The aperture remains
    # aimed slightly to the right of front, on the studio three-quarter line.
    def look(p):
        x,y,z=p; r=-.056
        return add((.003,-.114,5.152),yaw((x*cos(r)+z*sin(r),y,-x*sin(r)+z*cos(r)),.145))
    head=body.child('Crown',look)
    mane(head); mask(head)
