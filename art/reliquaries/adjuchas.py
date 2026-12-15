"""ADJUCHAS  /  The Dune Strider

A dune hunter that tests the crust with its long first pair of feet. The
second pair carry the thorax; the folded third pair supply the spring.
Suggested view: offset (8, -10.8, 4.5) from (0, .15, 1.9), Z up.
All dimensions are in stage units. No scene setup is performed here.
"""

from math import ceil, cos, pi, sin, sqrt

from sculpt import mesh, plate, sweep

# Optional focus for a collector's detail view: eye, jaw hinge and withers.
PORTRAIT = ((.11, -1.89, 2.36), 2.85)


# Small surface-building tools. Axial sections are in the animal's frame,
# not calculated from the camera. Each closed shell is a separate edit mesh.
def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _mul(a, k):
    return tuple(x * k for x in a)


def _mix(a, b, t):
    return _add(_mul(a, 1 - t), _mul(b, t))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2],
            a[0]*b[1] - a[1]*b[0])


def _unit(a):
    return _mul(a, 1 / max(1e-10, sqrt(_dot(a, a))))


def _avg(a):
    return tuple(sum(q) / len(a) for q in zip(*a))


def _frame(t, ref):
    t = _unit(t)
    u = _unit(_sub(ref, _mul(t, _dot(ref, t))))
    return u, _cross(t, u)


def _offset(o, u, x, v, y):
    return _add(o, _add(_mul(u, x), _mul(v, y)))


def _curve(rows, t):
    """Interpolating sections, with duplicated end tangents."""
    t = min(len(rows)-1, max(0, t))
    i = min(int(t), len(rows)-2)
    s = t - i
    p, a, b, q = (rows[max(0, i-1)], rows[i], rows[i+1],
                  rows[min(len(rows)-1, i+2)])
    return tuple(a0 + .5*s*((b0-p0) + s*((2*p0-5*a0+4*b0-q0) +
                 s*(3*a0-p0-3*b0+q0))) for p0,a0,b0,q0 in zip(p,a,b,q))


def _sealed(name, verts, faces, mat, smooth=True):
    # Mirrored profiles keep matching topology but must reverse winding.
    o = verts[0]
    vol = 0.0
    for face in faces:
        a = _sub(verts[face[0]], o)
        for j in range(1, len(face)-1):
            vol += _dot(a, _cross(_sub(verts[face[j]], o), _sub(verts[face[j+1]], o)))
    if vol < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return mesh(name, verts, faces, mat, smooth=smooth)


def _stack(name, rings, mat, smooth=True):
    n, k = len(rings[0]), len(rings)
    faces = [tuple(reversed(range(n)))]
    for j in range(k-1):
        for i in range(n):
            p, q = j*n+i, j*n+(i+1)%n
            faces.append((p,q,q+n,p+n))
    faces.append(tuple(range((k-1)*n, k*n)))
    return _sealed(name, [v for ring in rings for v in ring], faces, mat, smooth)


def _band(name, rings, mat):
    """Closed annulus. Unlike a filled plaque this admits a real opening."""
    n = len(rings[0]); faces = []
    for j in range(len(rings)):
        k = (j+1) % len(rings)
        for i in range(n):
            l = (i+1) % n
            faces.append((j*n+i, j*n+l, k*n+l, k*n+i))
    return _sealed(name, [p for r in rings for p in r], faces, mat)


def _shell(name, perimeter, bulge, mat, thick=.045):
    # Consistent outward rim order even on the far side.
    norm = (0, 0, 0)
    for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):
        norm = _add(norm, _cross(a,b))
    if _dot(norm, bulge) < 0:
        perimeter = list(reversed(perimeter))
    # Begin on a convex corner, not the re-entrant notch of a jaw or scute.
    k = max(range(len(perimeter)), key=lambda i: _dot(_cross(
        _sub(perimeter[(i+1)%len(perimeter)],perimeter[i]),
        _sub(perimeter[(i+2)%len(perimeter)],perimeter[(i+1)%len(perimeter)])), bulge))
    perimeter = perimeter[k:] + perimeter[:k]
    return plate(name, perimeter, bulge, mat, thickness=thick)


def _line(name, pts, radii, mat, aspect=1, sides=12):
    return sweep(name, pts, radii, mat, aspect=aspect, sides=sides, steps=4)


def _side(s, pts):
    return [(s*x,y,z) for x,y,z in pts]


def _vertical_sections(name, rows, mat, transform=lambda p:p, n=32, sharp=.93):
    # rows = y, centre x, centre z, breadth, dorsal height, ventral depth
    def power(x):
        return (-1 if x < 0 else 1) * abs(x)**sharp
    rings = []
    for j in range(3*len(rows)-2):
        y,x,z,w,h,d = _curve(rows, j/3)
        rim = []
        for i in range(n):
            a = 2*pi*i/n
            rim.append(transform((x+w*power(cos(a)),y,
                                  z+(h if sin(a)>=0 else d)*power(sin(a)))))
        rings.append(rim)
    return _stack(name, rings, mat)


# y, x, z, half width, top, bottom. High withers, deep sternum, tucked
# flank, followed by a second expansion to receive the jumping muscles.
_TRUNK = [(-1.45,-.02,1.96,.28,.29,.27), (-1.20,-.04,2.05,.52,.43,.47),
          (-.83,-.06,2.06,.73,.61,.68), (-.45,-.06,2.04,.79,.63,.77),
          (.04,-.03,1.99,.76,.59,.72), (.49,.02,1.95,.64,.50,.56),
          (.87,.07,1.96,.44,.37,.38), (1.15,.10,1.99,.47,.38,.42),
          (1.46,.15,2.02,.60,.43,.53), (1.78,.20,2.05,.48,.40,.39),
          (2.04,.27,2.12,.28,.26,.24)]


def _trunk_at(y):
    for i in range(len(_TRUNK)-1):
        if y <= _TRUNK[i+1][0]:
            return _curve(_TRUNK, i+(y-_TRUNK[i][0])/(_TRUNK[i+1][0]-_TRUNK[i][0]))
    return _TRUNK[-1]


def _skin(s, y, angle, lift=0):
    _,x,z,w,h,d = _trunk_at(y)
    c,b = cos(angle),sin(angle)
    return (x+s*(w+lift)*abs(c)**.93, y,
            z+(1 if b>0 else -1)*((h if b>0 else d)+lift)*abs(b)**.93)


def _perforated_trunk():
    """Flank quads flow into the two lips of one transverse Hollow well."""
    y0,y1=.68,1.38
    yc,zc=(y0+y1)*.5,1.995
    stops=sorted([r[0] for r in _TRUNK]+[y0,y1]); ys=[]
    for a,b in zip(stops,stops[1:]):
        steps=ceil((b-a)/.095)
        ys.extend(a+(b-a)*k/steps for k in range(steps))
    ys.append(stops[-1]); j0,j1=ys.index(y0),ys.index(y1)
    n,an=40,7
    verts=[]; faces=[]; grid={}
    for j,y in enumerate(ys):
        for i in range(n):
            if j0<j<j1 and min(i,n-i,abs(i-n//2))<an:
                continue  # no hidden faces or loose vertices across the hole
            a=2*pi*i/n
            grid[j,i]=len(verts)
            verts.append(_skin(1 if cos(a)>=0 else -1,y,a))
    for j in range(len(ys)-1):
        for i in range(n):
            k=(i+1)%n
            if j0<=j<j1 and min(i+.5,n-i-.5,abs(i+.5-n//2))<an:
                continue
            faces.append((grid[j,i],grid[j+1,i],grid[j+1,k],grid[j,k]))
    faces.extend([tuple(grid[0,i] for i in range(n)),
                  tuple(grid[len(ys)-1,i] for i in reversed(range(n)))])
    walk=([(j,-an) for j in range(j0,j1)]+[(j1,i) for i in range(-an,an)]+
          [(j,an) for j in range(j1,j0,-1)]+[(j0,i) for i in range(an,-an,-1)])
    polar=[_unit(((ys[j]-yc)/(y1-yc),i/an)) for j,i in walk]

    def rim(s,u,v,ry,rz,lift):
        y,z=yc+ry*u,zc+rz*v
        _,cx,cz,w,h,d=_trunk_at(y)
        q=min(.999,abs((z-cz)/(h if z>cz else d))**(1/.93))
        return (cx+s*(w*(1-q*q)**(.93/2)+lift),y,z)

    tunnel=[]
    for s,side in [(1,'R'),(-1,'L')]:
        edge=[grid[j,(i if s==1 else n//2-i)%n] for j,i in walk]
        for ry,rz,dx in [(.250,.243,.004),(.216,.205,-.006),(.195,.186,-.077)]:
            ring=[]
            for u,v in polar:
                ring.append(len(verts)); verts.append(rim(s,u,v,ry,rz,dx))
            for i in range(len(edge)):
                k=(i+1)%len(edge); f=(edge[i],edge[k],ring[k],ring[i])
                faces.append(f if s==1 else f[::-1])
            edge=ring
        tunnel.append(edge)
        _band(side+' | rolled margin of the Hollow well',
              [[rim(s,u,v,ry,rz,dx) for u,v in polar] for ry,rz,dx in
               [(.258,.249,-.018),(.255,.246,.016),(.239,.231,.041),
                (.211,.203,.036),(.201,.192,.001),(.198,.189,-.049)]],'bone')
        # A fine brass repair crosses the anterior edge of the rolled lip.
        for k,a in enumerate([2.52,2.84]):
            _line(f'{side} | pore mending {k+1}',
                  [rim(s,cos(a),sin(a),ry,rz,lift) for ry,rz,lift in
                   [(.258,.249,.005),(.247,.240,.035),(.222,.215,.041),(.207,.199,.021)]],
                  [.009,.013,.013,.007],'gold',.72)
    right,left=tunnel
    for i in range(len(right)):
        k=(i+1)%len(right)
        faces.append((right[i],right[k],left[k],left[i]))
    _sealed('Thorax | perforated flank and sternal keel',verts,faces,'hide')


def _body():
    _perforated_trunk()
    _line('Sternum | sword cartilage', [(-.04,-1.31,1.75),(-.06,-.83,1.41),
          (-.06,-.40,1.27),(-.02,.10,1.29),(.02,.53,1.46)],
          [.13,.15,.145,.12,.025], 'bone', .70)
    for s,side in [(1,'R'),(-1,'L')]:
        for j,y0 in enumerate([-.99,-.73,-.47,-.21,.04,.28,.51]):
            # Flattened costae sweep aft on the flank then return to the keel.
            # Their width changes independently of their stand-off from skin.
            rings=[]
            for k in range(19):
                t=k/18
                a=1.40-2.86*t
                y=y0+.28*sin(pi*t)**1.15+.035*t
                w=(.053+.069*sin(pi*t)**.8)*(1-.04*j)
                d=.035+.030*sin(pi*t)
                ring=[]
                for m in range(12):
                    h=2*pi*m/12
                    ring.append(_skin(s,y+w*cos(h),a,.033+d*sin(h)))
                rings.append(ring)
            _stack(f'{side} | costa {j+1:02}',rings,'bone')
        # Separate obliques run in the opposite direction to the ribs.
        for j in range(3):
            _line(f'{side} | abdominal slip {j+1}',
                  [_skin(s,y,a,.012) for y,a in [(.62+j*.09,-1.23),
                   (.87+j*.09,-1.03),(1.16+j*.09,-.79),(1.37+j*.07,-.45)]],
                  [.024,.052,.058,.014],'muscle',.73)
        # Iliac wings: the posterior girdle flares out and then hooks in.
        pts=[_skin(s,1.00,.88,.03),_skin(s,1.34,1.25,.06),
             _skin(s,1.74,1.08,.08),_skin(s,1.96,.58,.07),
             _skin(s,1.80,-.08,.08),_skin(s,1.51,-.41,.09),
             _skin(s,1.38,.05,.06)]
        _shell(side+' | iliac shield',pts,(s*.10,.01,.07),'bone',.08)
        _line(side+' | iliac keel',[_skin(s,y,a,lift) for y,a,lift in
              [(1.12,.85,.045),(1.40,.84,.17),(1.68,.69,.18),(1.89,.57,.10)]],
              [.012,.055,.063,.009],'ivory',.70)
    # Nuchal thorns run into a low, articulated midline. The largest belong
    # to the shoulders rather than forming a uniform saw blade.
    for j,(y,l,h) in enumerate([(-1.02,.38,.36),(-.79,.46,.54),(-.50,.46,.45),
             (-.18,.41,.34),(.15,.37,.25),(.45,.33,.19),(.72,.28,.12),
             (.99,.28,.10),(1.23,.31,.15),(1.50,.31,.18),(1.76,.28,.14)]):
        _,x,z,w,dh,d = _trunk_at(y)
        z += dh; bw=.13 if j<5 else .09
        pts=[(x,y-.16,z-.026),(x+bw,y-.03,z-.030),(x+bw*.77,y+.15,z-.04),
             (x,y+l*.75,z+h*.38),(x-bw*.77,y+.15,z-.04),(x-bw,y-.03,z-.03)]
        _shell(f'Spine | neural saddle {j+1:02}',pts,(0,.03,.10),'ridge',.055)
        _line(f'Spine | swept process {j+1:02}',[(x,y-.05,z+.01),(x,y+.06,z+.09),
              (x+.016,y+.22,z+h*.72),(x+.023,y+l,z+h)],
              [bw*.80,bw,bw*.64,.009],'horn',.70)


# Local skull frame: raised nape, slight bank, head turned to examine the
# near forefoot. Local -Y is the nose. All dental and orbital work follows.
_YAW, _ROLL, _PITCH = .24, -.105, .065


def _head_vec(p):
    x,y,z=p
    x,z=x*cos(_ROLL)+z*sin(_ROLL), -x*sin(_ROLL)+z*cos(_ROLL)
    y,z=y*cos(_PITCH)-z*sin(_PITCH), y*sin(_PITCH)+z*cos(_PITCH)
    return (x*cos(_YAW)-y*sin(_YAW),x*sin(_YAW)+y*cos(_YAW),z)


def _hp(p):
    return _add((.04,-1.93,2.29),_head_vec(p))


def _jaw(p):
    x,y,z=p
    return (x,y,z+.32*(y-.28))


def _mask():
    _vertical_sections('Nape | atlantal bridge', [(-1.91,.05,2.28,.29,.24,.28),
          (-1.69,.01,2.26,.37,.30,.32),(-1.43,-.02,2.19,.39,.34,.37),
          (-1.16,-.04,2.10,.43,.37,.35),(-.99,-.05,2.04,.45,.32,.35)],'hide')
    _vertical_sections('Mask | sculpted cranial vault', [(-1.02,0,-.025,.10,.085,.075),
          (-.88,0,.018,.22,.141,.13),(-.63,0,.05,.26,.21,.15),
          (-.35,0,.14,.23,.24,.19),(-.02,0,.15,.25,.31,.23),
          (.30,0,.12,.32,.33,.28),(.55,0,.12,.407,.26,.24),
          (.67,0,.09,.22,.19,.19)],'bone',_hp,32,.85)
    # A relatively narrow neurocranium leaves room behind the bone arches.
    # Orbits are oval keyholes with inward-turning walls, not black decals.
    outer=[(.34,-.67,.04),(.31,-.49,.24),(.32,-.11,.44),(.40,.28,.45),
           (.47,.57,.31),(.55,.55,.02),(.53,.30,-.23),(.48,-.02,-.22),
           (.42,-.39,-.14)]
    inner=[(.382,-.45,.044),(.392,-.345,.121),(.425,-.06,.231),
           (.463,.244,.282),(.495,.354,.221),(.512,.302,.061),
           (.495,.156,-.067),(.458,-.062,-.086),(.402,-.306,-.019)]
    for s,side in [(1,'R'),(-1,'L')]:
        def P(seq):
            return [_hp(p) for p in _side(s,seq)]
        def bevel(seq,dx):
            return P([(x+dx,y,z) for x,y,z in seq])
        def H(name,seq,rs,mat,asp=1):
            return _line(side+' | '+name,P(seq),rs,mat,asp)
        def plaque(name,seq,b,mat,th=.04):
            return _shell(side+' | '+name,P(seq),_head_vec((s*b[0],b[1],b[2])),mat,th)
        middle=[_mix(a,b,.43) for a,b in zip(outer,inner)]
        _band(side+' | hewn orbit and zygoma',[bevel(outer,-.105),P(outer),
              bevel(middle,.044),P(inner),bevel(inner,-.087)],'bone')
        # Dark inner return and convex eye sit behind the ivory edge.
        c=_avg(inner)
        def eye_rim(k,dx):
            return P([(x+dx,y,z) for x,y,z in [_mix(c,p,k) for p in inner]])
        _stack(side+' | socket bed',[eye_rim(1.07,-.105),eye_rim(1.03,-.060),
               eye_rim(.66,-.044)],'void')
        eye=[(.418,-.343,.054),(.436,-.19,.109),(.478,.175,.206),
             (.469,.115,.110),(.449,-.045,.041),(.425,-.226,.021)]
        plaque('amber tapetum',eye,(.029,0,.003),'glow',.026)
        plaque('vertical pupil',[(.459,-.129,.125),(.471,-.108,.102),
               (.462,-.113,.052),(.455,-.132,.086)],(.007,-.002,0),'void',.018)
        H('supraorbital knife',[(.316,-.64,.10),(.367,-.39,.19),(.401,-.04,.33),
           (.451,.26,.379),(.526,.55,.38),(.574,.71,.446)],
          [.031,.075,.091,.085,.071,.007],'ivory',.69)
        H('malar buttress',[(.31,-.68,-.067),(.423,-.38,-.095),(.475,.02,-.167),
           (.528,.30,-.14),(.55,.52,.014)], [.047,.060,.052,.077,.067],'ivory',.71)
        # Fluted temporal horn arcs out from the vault and turns backward.
        hl=.13 if s==1 else 0
        horn=[(.31,.29,.355),(.423,.42,.466),(.512,.59,.64),
              (.553,.81,.79+hl),(.56,1.075,.90+hl),(.52,1.28,.98+hl)]
        sweep(side+' | listening horn',P(horn),[.154,.16,.132,.094,.049,.006],
              'horn',aspect=.81,sides=24,steps=5,flutes=7)
        H('horn basal lip',[(.20,.17,.40),(.326,.28,.443),(.414,.397,.487),(.465,.48,.547)],
          [.021,.091,.095,.032],'bone',.64)
        plaque('lacrimal spur',[(.301,-.62,.12),(.337,-.52,.275),(.355,-.39,.292),
               (.379,-.421,.111),(.37,-.522,-.05)],(.045,-.018,.006),'ivory')
        # Side maxilla; its alveolar edge traces the tooth roots.
        plaque('maxillary arcade',[(.122,-1.007,.021),(.212,-.874,.118),
               (.257,-.68,.152),(.33,-.505,.135),(.392,-.291,-.065),
               (.339,-.38,-.149),(.292,-.62,-.15),(.229,-.85,-.117),
               (.141,-1.012,-.077)],(.052,-.009,.004),'bone',.067)
        # An actual dark naris with a chamfered bony return on the snout.
        nar=[(.153,-.965,.050),(.184,-.902,.119),(.217,-.765,.149),
             (.239,-.716,.120),(.237,-.781,.071),(.183,-.935,.031)]
        nc=_avg(nar)
        nr=[_mix(nc,p,.62) for p in nar]
        _band(side+' | nasal fenestra',[bevel(nar,-.009),bevel(nar,.026),
              bevel(nr,.030),bevel(nr,.009)],'ivory')
        _stack(side+' | nasal well',[bevel(nr,.005),bevel(nr,.014)],'void')
        # The vault splits into a chevron, continued by paired chisel tracks.
        H('frontal rail',[(.042,-.825,.153),(.106,-.55,.278),(.16,-.21,.383),
           (.194,.09,.426),(.274,.299,.447)], [.013,.041,.048,.050,.025],'ivory',.68)
        H('parietal incision',[(.259,-.28,.303),(.284,-.13,.355),
           (.306,.015,.378),(.329,.092,.379)], [.006,.014,.015,.005],'ridge',.66)
        # Lower rami are distinct all the way to the small symphyseal bridge.
        mand=[(.153,-.985,-.107),(.240,-.82,-.102),(.318,-.46,-.104),
              (.419,-.12,-.102),(.438,.125,-.079),(.440,.277,.016),
              (.408,.379,-.11),(.416,.269,-.292),(.386,.03,-.32),
              (.316,-.44,-.244),(.220,-.80,-.217),(.151,-.99,-.177)]
        plaque('mandibular ramus',[_jaw(p) for p in mand],(.065,-.006,-.016),'bone',.115)
        H('mandibular canal',[_jaw(p) for p in [(.194,-.88,-.185),(.277,-.61,-.193),
           (.356,-.31,-.218),(.412,-.006,-.253),(.456,.169,-.211)]],
           [.009,.024,.030,.032,.011],'ridge',.56)
        H('masseter',[(.411,.41,-.053),(.419,.34,-.166),(.40,.20,-.284),
           (.372,.072,-.329)], [.091,.125,.092,.042],'muscle',.73)
        for i,(y,x,length) in enumerate([(-.939,.163,.121),(-.805,.225,.305),
                (-.633,.264,.162),(-.484,.299,.117),(-.361,.33,.133)]):
            z=-.094 if i<2 else -.119
            H(f'upper tooth {i+1}',[(x,y,z),(x+.014,y+.006,z-length*.31),
              (x+.019,y+.028,z-length*.71),(x+.003,y+.064,z-length)],
              [.043 if i!=1 else .069,.045 if i!=1 else .062,.026,.004],'ivory',.72)
        for i,(y,x,h) in enumerate([(-.888,.195,.146),(-.709,.247,.161),
                                      (-.554,.279,.131),(-.412,.32,.10)]):
            H(f'lower tooth {i+1}',[_jaw(p) for p in [(x,y,-.126),(x+.009,y,-.084),
               (x+.012,y+.014,-.12+h*.78),(x+.005,y+.032,-.12+h)]],
               [.042,.035,.019,.004],'ivory',.69)
        # Three scored chevrons run down the external side of the hinge.
        # Each stroke has its own dropped tip like a chipped stone graver.
        for j in range(3):
            y=.178+j*.060
            H(f'jugal cut {j+1}',[(.536+.003*j,y,-.130+.018*j),
              (.553+.002*j,y+.037,-.093+.020*j),(.545+.004*j,y+.070,-.089+.021*j)],
              [.006,.013,.006],'horn',.65)
        # Neck cords connect the actual occiput to the foremost costae.
        _line(side+' | neck extensor',[_hp((s*.33,.48,.14)),(s*.387,-1.32,2.39),
              (s*.414,-1.09,2.40),_skin(s,-.88,.64,.025)],
              [.105,.133,.111,.046],'muscle',.73)
    _vertical_sections('Jaw | symphysis', [(-1.015,0,-.151,.088,.055,.04),
          (-.944,0,-.163,.193,.046,.067),(-.774,0,-.177,.209,.046,.048),
          (-.679,0,-.195,.09,.023,.038)],'bone',lambda p:_hp(_jaw(p)))
    _line('Jaw | folded tongue',[_hp(_jaw(p)) for p in [(0,.23,-.16),(.01,-.07,-.171),
          (.034,-.39,-.165),(.020,-.67,-.148),(-.005,-.817,-.147)]],
          [.158,.179,.151,.087,.018],'muscle',.34)
    # Narrow median lozenge is the only gilding on the face.
    _shell('Mask | split sagittal key',[_hp(p) for p in [(0,-.42,.35),(.069,-.11,.438),
           (0,.185,.469),(-.069,-.11,.438)]],_head_vec((0,0,.034)),'gold',.035)


# Leg stations, individually posed rather than reflected. Each lists socket,
# elbow/stifle, wrist/hock, pad, and direction of the terminal phalanges.
_LEGS=[('R / feeler',(.48,-.99,2.15),(1.22,-1.22,1.92),(1.59,-1.95,.80),
        (1.64,-2.30,.64),(.21,-.98,-.28),1.03),
       ('L / feeler',(-.51,-.96,2.12),(-1.25,-.95,1.54),(-1.61,-1.89,.33),
        (-1.54,-2.24,.095),(-.16,-.99,0),.99),
       ('R / bearer',(.66,.20,1.98),(1.49,.52,1.42),(1.90,-.17,.32),
        (1.93,-.45,.090),(.19,-.98,0),.90),
       ('L / bearer',(-.64,.20,1.97),(-1.58,.51,1.53),(-2.02,.76,.34),
        (-2.08,.51,.092),(-.42,-.91,0),.92),
       ('R / jumper',(.54,1.47,2.08),(1.19,1.08,1.39),(1.54,2.19,.71),
        (1.73,1.96,.101),(.54,-.84,0),1.10),
       ('L / jumper',(-.45,1.53,2.08),(-1.11,1.35,1.43),(-1.29,2.61,.60),
        (-1.37,2.74,.097),(-.41,-.91,0),1.05)]


def _fusiform(name,a,b,bow,sections,ref,mat):
    """Oval muscle with a different breadth and depth at every insertion."""
    rings=[]
    for i in range((len(sections)-1)*3+1):
        t,x,y=_curve(sections,i/3)
        p=_add(_mix(a,b,t),_mul(bow,sin(pi*t)))
        u,v=_frame(_add(_sub(b,a),_mul(bow,pi*cos(pi*t))),ref)
        rings.append([_offset(p,u,x*cos(2*pi*j/20),v,y*sin(2*pi*j/20)) for j in range(20)])
    return _stack(name,rings,mat)


def _limb(name,a,b,c,d,heading,scale):
    s=1 if a[0]>0 else -1
    rear='jumper' in name; first='feeler' in name
    lat=(s,0,0)
    def n(x): return name+' | '+x
    def pt(o,x,y,z): return _add(o,(s*x,y,z))
    def sec(items): return [(t,x*scale,y*scale) for t,x,y in items]
    def line(title,pts,rs,mat,asp=1):
        _line(n(title),pts,[r*scale for r in rs],mat,asp)
    # Scapular/coxal flange covers the buried end of the long proximal mass.
    # Plane is pitched down the limb instead of being stuck flat to its side.
    attach=_mix(a,b,.37)
    _shell(n('girdle flange'),[pt(a,-.28,-.12,.24),pt(a,-.19,.24,.31),
           pt(a,.12,.31,.16),pt(attach,.10,.13,.05),pt(attach,.11,-.08,-.14),
           pt(a,.10,-.24,-.10)],(s*.12,-.008,.075),'bone',.09)
    bow=(s*.072,-.058 if rear else .035,.13 if rear else .09)
    wide=1.22 if rear else 1
    _fusiform(n('haunch' if rear else 'brachium'),pt(a,-.13,0,.02),pt(b,.011,0,-.012),
              bow,sec([(0,.153,.14),(.20,.236*wide,.246*wide),(.45,.237*wide,.205*wide),
              (.72,.179,.153),(.90,.116,.120),(1,.132,.115)]),lat,'hide')
    mid=_add(_mix(a,b,.47),bow)
    line('extensor belly',[pt(a,0,-.096,.095),pt(mid,-.016,-.127,.133),
         pt(_mix(a,b,.74),.01,-.088,.122),pt(b,-.007,-.067,.076)],
         [.10,.135*wide,.089,.026],'muscle',.66)
    # Independent acromial spur, pronounced only on the two front limbs.
    if first:
        line('acromial hook',[pt(a,-.04,.11,.17),pt(a,.09,.19,.25),
             pt(a,.234,.36,.35),pt(a,.278,.53,.397)], [.103,.11,.067,.008],'horn',.76)
    # The heel is sprung on a second, much thinner tendon behind the shin.
    # Distinct insertions leave a slit of daylight between the two.
    _fusiform(n('tibial shaft'),pt(b,-.018,0,.045),pt(c,0,0,-.025),(s*.033,.019,.018),
              sec([(0,.142,.151),(.12,.158,.155),(.32,.115,.129),(.61,.076,.095),
                   (.86,.060,.074),(1,.083,.085)]),lat,'hide')
    along=_unit(_sub(c,b)); out,edge=_frame(along,lat)
    if _dot(edge,(0,1,0))<0: edge=_mul(edge,-1)
    def sh(t,x,y):return _offset(_mix(b,c,t),out,x*scale,edge,y*scale)
    line('Achilles cord',[sh(.01,-.018,.102),sh(.23,-.006,.180),sh(.55,0,.157),
         sh(.81,.002,.109),sh(.99,0,.043)],[.075,.066,.031,.025,.047],'muscle',.75)
    outline=[sh(-.095,.045,.018),sh(.025,.098,-.122),sh(.20,.094,-.114),
             sh(.63,.058,-.066),sh(.91,.051,-.015),sh(.75,.052,.032),
             sh(.29,.101,.106),sh(.086,.114,.119)]
    _shell(n('greave | flint face'),outline,_add(_mul(out,.073),_mul(edge,-.012)),
           'bone',.06)
    line('greave midrib',[sh(.035,.159,-.005),sh(.21,.162,-.007),sh(.45,.125,-.016),
         sh(.74,.081,-.026)],[.038,.041,.029,.006],'ivory',.59)
    # Lunate patella cups the elbow; it is not a detached ball joint.
    line('olecranon',[sh(.11,-.012,.003),pt(b,.008,.015,.064),
         pt(b,.102,.091,.142),pt(b,.177,.208,.206)], [.142,.16,.109,.013],'horn',.78)
    line('metapodium',[pt(c,0,0,.049),_add(_mix(c,d,.22),(s*.015,.023,0)),
         _mix(c,d,.72),d],[.098,.092,.074,.126],'hide',.78)
    line('metapodial ridge',[pt(c,.045,-.028,.034),pt(_mix(c,d,.30),.063,-.033,.016),
         pt(_mix(c,d,.71),.039,-.029,.019),pt(d,.014,-.029,.023)],
         [.034,.055,.034,.015],'bone',.67)
    # Three spreading toes each have a pad, knuckle and hooked unguis. In
    # stance the rear rim of the sole is flat at z=0; the lifted hand flexes.
    f=_unit((heading[0],heading[1],0)); right=(-f[1],f[0],0)
    lifted=heading[2]!=0
    def foot(x,y,z): return _add(_offset(d,right,x,f,y),(0,0,z+heading[2]*y))
    sole=[(-.11,-.108),(.11,-.108),(.154,.027),(.14,.122),(.072,.169),
          (-.081,.166),(-.149,.105),(-.151,.018)]
    floor=-.071 if lifted else -d[2]
    _stack(n('plantar cushion'),[[foot(x*k,y*k,z) for x,y in sole] for k,z in
           [(.86,floor),(1,floor+.031),(.97,.008),(.67,.080)]],'hide')
    for j in [-1,0,1]:
        le=(.53 if not j else .43)*scale
        if first: le*=1.12
        q=[foot(.084*j,.071,.003),foot(.135*j,le*.40,.034),
           foot(.190*j,le*.73,.016),foot(.219*j,le*.84,.010)]
        line('digit '+str(j+2),q,[.072,.075,.059,.043],'ridge',.74)
        ctip=foot(.253*j,le+.069,-d[2]+.011 if not lifted else -.12)
        line('sand claw '+str(j+2),[q[2],foot(.211*j,le*.86,.035),
             foot(.236*j,le*.99,.011 if not lifted else -.035),ctip],
             [.049,.055,.030,.004],'horn',.73)
    # Small rear-facing dewclaw, distinct from the three ground toes.
    line('heel spur',[foot(.045*s,-.015,.086),foot(.080*s,-.102,.128),
         foot(.111*s,-.195,.137)], [.053,.045,.006],'ivory',.64)


# The curve reverses towards the observer above the sacrum. Its end is a
# recurved, laterally compressed lancet, not another spherical tail joint.
_TAIL=[(.19,1.78,2.06,.32),(.35,2.13,2.12,.289),(.63,2.58,2.24,.264),
       (1.02,2.99,2.43,.243),(1.39,3.24,2.77,.218),(1.67,3.31,3.17,.194),
       (1.86,3.24,3.57,.164),(1.96,3.01,3.89,.145),(1.98,2.63,4.04,.119),
       (1.90,2.29,4.03,.097),(1.79,2.05,3.95,.079)]


def _tail():
    def axle(t):
        row=_curve(_TAIL,t); origin=row[:3]
        tang=_sub(_curve(_TAIL,t+.008)[:3],_curve(_TAIL,t-.008)[:3])
        u,v=_frame(tang,(1,0,0))
        return origin,row[3],u,v
    def at(t,x,z):
        o,r,u,v=axle(t)
        # Cross(t,+X) points ventrally at the root; -v stays dorsal
        # continuously, including around the recurve.
        return _offset(o,u,x*r,v,-z*r)
    core=[]
    for k in range(81):
        t=10*k/80
        core.append([at(t,.84*cos(2*pi*i/20),.76*sin(2*pi*i/20)) for i in range(20)])
    _stack('Tail | uninterrupted flexor',core,'muscle')
    for k in range(14):
        t0=.14+.695*k; dt=.61
        # Sections close down sharply at the front of each scute; the aft
        # ridge forks into overlapping lobes on either side of the flexor.
        rings=[]
        for t,rad in [(0,.84),(.14,.98),(.39,1.085),(.73,1.07),(.91,.987),(1,.84)]:
            rim=[]
            for i in range(28):
                a=2*pi*i/28; c,z=cos(a),sin(a)
                lobe=(.21*abs(c)**4+.065*max(0,z))*t**2
                rim.append(at(t0+dt*(t+lobe),rad*c*(1+.038*cos(4*a)),rad*.92*z))
            rings.append(rim)
        _stack(f'Tail | cupped vertebra {k+1:02}',rings,'bone')
        if k<10:
            _line(f'Tail | neural hook {k+1:02}',[at(t0+dt*t,0,z) for t,z in
                  [(.22,.77),(.52,1.05),(.77,1.44),(1.02,1.51)]],
                  [axle(t0)[1]*q for q in [.24,.26,.14,.018]],'horn',.76)
    # Lobed, diamond-section telson with twin cutting edges. Main and tip
    # share a station so the material change follows the bevel exactly.
    pts=[(1.88,2.28,4.03),(1.80,2.07,3.96),(1.76,1.88,3.91),
         (1.74,1.69,3.75),(1.77,1.57,3.53),(1.81,1.49,3.32)]
    wh=[(.076,.078),(.109,.136),(.132,.235),(.095,.203),(.045,.101),(.005,.005)]
    rings=[]; spine=[]
    for j in range(21):
        t=j/4;p=_curve(pts,t);w,h=_curve(wh,t)
        u,v=_frame(_sub(_curve(pts,t+.01),_curve(pts,t-.01)),(1,0,0))
        rings.append([_offset(p,u,w*x,v,h*z) for x,z in [(0,1),(.68,.42),(1,0),
                     (.50,-.45),(0,-1),(-.50,-.45),(-1,0),(-.68,.42)]])
        spine.append(_offset(p,u,w,v,0))
    _stack('Telson | jasper blade',rings[:14],'horn',False)
    _stack('Telson | polished distal edge',rings[13:],'tip',False)
    _line('Telson | assay line',spine[2:16:3],[.010,.018,.022,.016,.005],'gold',.62)


def build():
    """Build one posed animal using the caller's shared material library."""
    _body()
    for leg in _LEGS:
        _limb(*leg)
    _tail()
    _mask()
