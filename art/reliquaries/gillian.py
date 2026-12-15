"""The Bell Mourner. Pleated velvet, a hollow sternum and a glazed, long-beaked death mask."""
import math
import bpy
from mathutils import Vector
from sculpt import mesh, orb, sweep, plate, M

TAU=math.tau

def perforate(obj, cutter):
    bpy.context.view_layer.update(); mod=obj.modifiers.new('Pierced through','BOOLEAN'); mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.context.view_layer.objects.active=obj; bpy.ops.object.modifier_apply(modifier=mod.name); bpy.data.objects.remove(cutter,do_unlink=True)

def build():
    # Bell profile with twist and a scalloped irregular hem; the material breaks over the folds.
    prof=[(0,1.71,1.13),(.18,1.70,1.12),(.6,1.61,1.00),(1.2,1.42,.86),(2.15,1.19,.69),(3.02,.96,.59),(3.65,.91,.55),(4.14,1.14,.64),(4.42,1.29,.67),(4.65,1.17,.61),(4.86,.79,.49),(5.03,.32,.35)]
    def radius(z):
        for (a,w,d),(b,v,e) in zip(prof,prof[1:]):
            if z<=b:
                t=(z-a)/(b-a);return w+(v-w)*t,d+(e-d)*t
        return prof[-1][1:]
    def cloth(a,z,offset=0):
        w,d=radius(z);t=z/5.03;wave=(.09+.055*(1-t))*(math.cos(13*a+1.7*t+.25*math.sin(3*a))+.42*math.sin(7*a-t)+.16*math.cos(26*a+3*t));wave*=.7+ .3*(1-t)
        hem=(.095+.14*(1+math.sin(9*a+.5*math.cos(3*a)))+.09*(1+math.sin(16*a)))*max(0,(1-z/.71))**2
        return ((w+wave+offset)*math.sin(a)-.10*(1-t)**2, -(d+wave*.65+offset)*math.cos(a)+.1*(1-t),z+hem)
    n=192;h=86;v=[cloth(i/n*TAU,j/h*5.03) for j in range(h+1) for i in range(n)];faces=[]
    for j in range(h):
        for i in range(n):
            k=n*j+i;q=n*j+(i+1)%n;faces.append((k,q,q+n,k+n))
    faces+= [tuple(range(n-1,-1,-1)),tuple(range(h*n,(h+1)*n))];robe=mesh('01 · Nave | continuous thirteen-fold shroud',v,faces,'cloth')
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=1,depth=3.8,location=(0,0,3.58),rotation=(math.pi/2,0,0));c=bpy.context.object;c.scale=(.405,.522,1);perforate(robe,c)
    def ring_path(a,rx,rz):
        x=rx*math.cos(a);z=3.58+rz*math.sin(a);w,d=radius(z);ang=math.asin((x+.10*(1-z/5.03)**2)/w);y=cloth(ang,z)[1];return (x,y-.045,z)
    pp=[ring_path(i/64*TAU,.434,.552) for i in range(65)];sweep('02 · Witness aperture | burnished lip',pp,[.038]*len(pp),'trim',steps=1,sides=10)
    for i in range(12):
        x,y,z=ring_path(TAU*i/12,.47,.59);orb('Aperture | twelve stitches',(x,y-.01,z),(.018,.025,.044),'gold' if i%3==0 else 'ridge')
    # Raised woven gores, split where the open sternum interrupts the fabric.
    for i in range(13):
        a=i*TAU/13;zz=[.13,.36,.83,1.5,2.24,2.94,3.35,4.0,4.45,4.72];zz=zz[:6] if min(i,13-i)<2 else zz
        p=[cloth(a-.13*(z/5),z,.009) for z in zz];sweep('Hem | woven piping',p,[.014 if j not in (0,len(zz)-1) else .004 for j in range(len(zz))],'ridge',sides=7,steps=3)
    # Dark cascade at the rear, tapering into 3 independent swallowtails.
    for i in range(-1,2):
        a=math.pi+i*.49;vv=[];ff=[]
        for j in range(25):
            t=j/24;z=4.54*(1-t)+.055*t;wide=.17*math.sin(math.pi*(t*.86+.08))+.025
            for k in range(7):
                b=(k-3)/3;pt=Vector(cloth(a+b*wide+.16*t,z,.06+.24*t));pt.y+=.45*t**2;pt.z+=abs(b)*.39*t**4;vv.append(pt)
            if j:
                for k in range(6):u=(j-1)*7+k;ff.append((u,u+1,u+8,u+7))
        o=mesh('Train | broken pennant',vv,ff,'hide');sol=o.modifiers.new('Lined velvet','SOLIDIFY');sol.thickness=.024
    # Long arms and pendent phalanges read from the silhouette, not painted onto the robe.
    for s in (-1,1):
        f=.20 if s==1 else -.13
        p=[(s*.91,-.02,4.52),(s*1.27,-.13,4.22),(s*1.34,-.25,3.74),(s*1.48,-.38+f,3.21),(s*1.52,-.57+f,2.67),(s*1.64,-.66+f,2.31)]
        sweep('Sleeve | hanging bell',p,[.31,.405,.30,.25,.28,.34],'cloth',sides=38,flutes=7)
        for j in range(4):
            dx=(j-1.5)*.105;xx=s*1.64+dx;yy=-.68+f+.036*abs(j-1.5);ll=.36+.14*(1-abs(j-1.6)/2)
            sweep('Hand | articulated taper',[(xx,yy,2.34),(xx+.025*s,yy-.08,2.17),(xx+.078*s,yy-.16,2.09),(xx+.085*s,yy-.16,2.02),(xx+.02*s,yy-.19,2.34-ll)], [.069,.074,.053,.042,.002],'bone',sides=12)
        sweep('Opposed talon',[(s*1.43,-.63+f,2.4),(s*1.37,-.77+f,2.24),(s*1.32,-.83+f,2.22),(s*1.33,-.88+f,2.14)],[.09,.077,.042,.003],'ivory')
    # Cervical ruff: radial blades are cupped at the root and split into two alternating ranks.
    orb('Atlantal seal',(0,.04,4.82),(.69,.54,.28),'void')
    for i in range(24):
        a=TAU*i/24+.07;u=Vector((math.sin(a),-math.cos(a),0));b=Vector((math.cos(a),math.sin(a),0));k=.24*math.cos(a);L=1.16+.29*(i%2)+.14*(1-math.cos(a));root=Vector((0,0,4.69))+u*.40
        path=[root,root+u*.29+Vector((0,0,.006)),root+u*(L*.58)+b*.045+Vector((0,0,.11)),root+u*L+b*.11+Vector((0,0,.49-k+.09*(i%2)))]
        sweep('Ruff | fluted porcelain quill',path,[.11,.17 if i%2 else .13,.098 if i%2 else .075,.002],'bone' if i%3==0 else 'ivory',aspect=.77,sides=20,flutes=4)
        if i%2: sweep('Ruff | median inlay',[path[0]+Vector((0,0,.11)),path[1]+Vector((0,0,.13)),path[2]+Vector((0,0,.09)),path[3]],[.013,.024,.015,.001],'gold',sides=8)
    # Hood tapers to a reticulated finial. One-piece ceramic skull with real socket recesses.
    sweep('Hood | twisted finial',[(0,.04,4.79),(0,.12,5.14),(.01,.14,5.59),(.05,.17,6.03),(.15,.24,6.36),(.17,.26,6.70),(.08,.17,6.98)], [.37,.54,.65,.63,.42,.21,.005],'cloth',sides=64,flutes=7)
    rows=[(4.97,.15,-.47,.15),(5.05,.29,-.48,.25),(5.22,.39,-.44,.31),(5.43,.51,-.39,.40),(5.65,.57,-.345,.45),(5.9,.60,-.31,.42),(6.11,.54,-.24,.39),(6.28,.38,-.18,.33),(6.36,.19,-.12,.20),(6.37,.055,-.10,.11)]
    vs=[];ff=[];nn=84
    for j,(z,w,y,d) in enumerate(rows):
        for i in range(nn):
            a=i*TAU/nn;si=math.sin(a);co=math.cos(a);vs.append((w*math.copysign(abs(si)**.85,si),y-d*math.copysign(abs(co)**.64,co),z))
            if j: q=(j-1)*nn+i;k=(j-1)*nn+(i+1)%nn;ff.append((q,k,k+nn,q+nn))
    ff.extend([tuple(range(nn-1,-1,-1)),tuple(range((len(rows)-1)*nn,len(rows)*nn))]);mask=mesh('03 · Prosopon | pierced porcelain death mask',vs,ff,'ivory')
    for s in (-1,1):
        cut=orb('Socket cutter',(s*.305,-.76,5.78),(.236,.315,.148),'void',(0,-s*.22,0));perforate(mask,cut)
        orb('Orbit | black vitreous liner',(s*.305,-.653,5.784),(.207,.103,.131),'void',(0,-s*.22,0));orb('Ember | vertical ruby slit',(s*.30,-.749,5.787),(.037,.019,.077),'glow',(0,-s*.20,0));
        sweep('Supraorbital raking ridge',[(s*.07,-.798,5.80),(s*.26,-.775,5.935),(s*.48,-.637,5.984),(s*.55,-.48,6.04)],[.042,.087,.054,.004],'ivory',aspect=.66)
        sweep('Jugal arch',[(s*.51,-.55,5.72),(s*.47,-.69,5.53),(s*.36,-.74,5.42),(s*.28,-.72,5.26)],[.065,.084,.061,.01],'bone',aspect=.8)
        sweep('Temple | swept barb',[(s*.48,-.03,5.92),(s*.59,.06,6.15),(s*.61,.20,6.40),(s*.58,.26,6.53)],[.14,.10,.054,.003],'bone')
        for j in range(3):
            dx=s*(.22+j*.085);sweep('Glaze | incised tear',[(dx,-.755+.06*j,5.58+.012*j),(dx+.029*s,-.752+.06*j,5.48),(dx+.018*s,-.736+.058*j,5.39-.05*(j%2))],[.012,.018,.002],'horn',sides=8)
    sweep('Rostrum | long hooked nasal blade',[(0,-.65,5.91),(0,-.78,5.72),(0,-.99,5.55),(0,-1.39,5.37),(0,-1.76,5.19),(0,-1.99,5.00),(0,-2.03,4.92)],[.126,.168,.163,.114,.067,.024,.001],'ivory',aspect=.84,sides=32,flutes=3)
    orb('Maxillary recess',(0,-.716,5.206),(.291,.078,.107),'void')
    for j in range(-3,4):
        x=j*.076;y=-.779+.119*abs(x);z=5.243+.035*(j/3)**2;sweep('Maxilla | fine interlocking teeth',[(x,y,z),(x*.97,y-.005,z-.035),(x*.94,y+.009,z-.07-.019*(j%2))],[.031,.027,.003],'ivory',sides=9)
    plate('Frontal | lancet escutcheon',[(0,-.566,6.26),(.084,-.66,6.12),(0,-.757,5.945),(-.084,-.66,6.12)],(0,-.038,0),'gold',.014)
    # A visibly mended fissure across the left brow.
    sweep('Mask | crazed glaze',[(-.08,-.65,6.17),(-.151,-.694,6.10),(-.142,-.719,6.046),(-.224,-.726,5.994),(-.228,-.742,5.958)],[.007,.012,.009,.008,.002],'horn',sides=7,steps=1)
