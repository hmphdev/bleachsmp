"""Mesh vocabulary for the three Hollow reliquaries. +Z up; faces look toward -Y."""
import math
import bpy
from mathutils import Vector

M = {}

def material(name, color, rough=.45, metal=0, emission=0, grain=0):
    def linear(c):
        c = int(c, 16) / 255
        return (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    rgba = tuple(linear(color[i:i+2]) for i in (0, 2, 4)) + (1,)
    m = bpy.data.materials.new(name); m.use_nodes = True; m.diffuse_color = rgba
    n = m.node_tree.nodes; link = m.node_tree.links.new
    p = n.get('Principled BSDF'); p.inputs['Base Color'].default_value = rgba
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emission:
        (p.inputs.get('Emission Color') or p.inputs.get('Emission')).default_value = rgba
        p.inputs['Emission Strength'].default_value = emission
    if grain:
        coord = n.new('ShaderNodeTexCoord'); noise = n.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = grain; noise.inputs['Detail'].default_value = 2.5
        link(coord.outputs['Object'], noise.inputs['Vector'])
        bump = n.new('ShaderNodeBump'); bump.inputs['Distance'].default_value = .014 if grain < 60 else .008
        bump.inputs['Strength'].default_value = .21; link(noise.outputs['Fac'], bump.inputs['Height']); link(bump.outputs['Normal'], p.inputs['Normal'])
    return m

def palette(accent):
    specs = {'bone': ('Fossil | unglazed bone', 'C7AF8C', .46, .05, 0, 37),
             'ivory': ('Mask | tin-glazed porcelain', 'F2E5C9', .3, .06, 0, 100),
             'horn': ('Horn | umber keratin', '72584C', .4, .16, 0, 30),
             'tip': ('Horn tips | flint', '252129', .27, .36, 0, 53),
             'hide': ('Hide | indigo chitin', '393643', .37, .19, 0, 34),
             'muscle': ('Sinew | oxblood', '662E38', .4, .03, 0, 72),
             'void': ('Hollow | carbon', '15131E', .63, .03, 0, 0),
             'gold': ('Clasp | aged electrum', 'BBA071', .3, .71, 0, 39),
             'glow': ('Reiatsu | light', accent, .25, .05, 3.8, 0),
             'trim': ('Inlay | smoked steel', '575460', .34, .68, 0, 45),
             'cloth': ('Shroud | midnight velvet', '292D40', .55, .12, 0, 93),
             'ridge': ('Shroud | raised weave', '414355', .47, .16, 0, 79)}
    for key,spec in specs.items(): M[key] = material(*spec)
    for key in ('cloth', 'ridge'):
        p = M[key].node_tree.nodes.get('Principled BSDF'); sock=p.inputs.get('Sheen Weight') or p.inputs.get('Sheen')
        if sock is not None: sock.default_value=.23

def assign(o, mat): o.data.materials.append(M[mat] if isinstance(mat, str) else mat)

def mesh(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); assign(o, mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def orb(name, center, scale, mat, rotation=None):
    # Lat-long surface built directly; avoids per-object scene evaluation during sculpt generation.
    n=32; h=20; v=[(0,0,1)]; faces=[]
    for j in range(1,h):
        phi=math.pi*j/h
        for i in range(n):
            a=2*math.pi*i/n; v.append((math.sin(phi)*math.cos(a),math.sin(phi)*math.sin(a),math.cos(phi)))
    v.append((0,0,-1)); last=len(v)-1
    for i in range(n):
        q=(i+1)%n;faces.append((0,1+i,1+q)); faces.append((last,1+(h-2)*n+q,1+(h-2)*n+i))
        for j in range(h-2):
            k=1+n*j;faces.append((k+i,k+n+i,k+n+q,k+q))
    o=mesh(name,v,faces,mat);o.location=center;o.scale=scale
    if rotation is not None:o.rotation_euler=rotation
    return o

def sweep(name, points, radii, mat, aspect=1.0, sides=16, steps=4, flutes=0):
    """Interpolated freeform tapered sweep using parallel-transported frames."""
    p=list(map(Vector,points)); centers=[]; widths=[]
    assert len(p)==len(radii) and len(p)>=2, name
    for j in range(len(p)-1):
        a=p[max(0,j-1)];b=p[j];c=p[j+1];d=p[min(len(p)-1,j+2)]
        for k in range(steps):
            t=k/steps; centers.append((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*(t*t)+(-a+3*b-3*c+d)*(t**3))*.5)
            widths.append(max(.0007,radii[j]*(1-t)+radii[j+1]*t))
    centers.append(p[-1]);widths.append(max(.0007,radii[-1])); v=[]; faces=[]; u=None
    for j,(c,r) in enumerate(zip(centers,widths)):
        t=(centers[min(len(centers)-1,j+1)]-centers[max(0,j-1)]).normalized()
        if u is None: u=t.cross(Vector((0,1,0) if abs(t.y)<.92 else (1,0,0))).normalized()
        else: u=(u-t*u.dot(t)).normalized()
        vv=t.cross(u).normalized()
        for i in range(sides):
            a=i*math.tau/sides; k=r*(1+.052*math.cos(flutes*a) if flutes else 1); v.append(c+k*(math.cos(a)*u+math.sin(a)*aspect*vv))
        if j:
            for i in range(sides):
                a=(j-1)*sides+i;b=(j-1)*sides+(i+1)%sides;faces.append((a,b,b+sides,a+sides))
    faces.extend([tuple(range(sides-1,-1,-1)),tuple(range(len(v)-sides,len(v)))])
    return mesh(name,v,faces,mat)

def plate(name, outline, bulge, mat, thickness=.04):
    pts=list(map(Vector,outline)); n=len(pts); mid=sum(pts,Vector())/n; bulge=Vector(bulge); normal=bulge.normalized()
    if (pts[1]-pts[0]).cross(pts[2]-pts[1]).dot(normal)<0: pts.reverse()
    v=pts+[p.lerp(mid,.23)+bulge*.65 for p in pts]+[mid+bulge]+[p-normal*thickness for p in pts]; f=[]
    for i in range(n):
        q=(i+1)%n; f.extend([(i,q,n+q,n+i),(n+i,n+q,2*n),(q,i,2*n+1+i,2*n+1+q)])
    f.append(tuple(range(3*n,2*n,-1)))
    return mesh(name,v,f,mat)
