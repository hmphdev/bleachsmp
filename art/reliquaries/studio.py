"""Headless CI studio. Build editable meshes, export the un-staged creature, then photograph it."""
from pathlib import Path
import importlib
import json
import math
import os
import sys

if os.getenv('GITHUB_ACTIONS') != 'true' or os.getenv('GITHUB_REPOSITORY') != 'hmphdev/bleachsmp' or os.getenv('HOLLOW_RUNNER_ENV') != 'github-hosted':
    raise SystemExit('This studio is reserved for GitHub-hosted CI on hmphdev/bleachsmp.')

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sculpt import M, material, mesh, palette, sweep

SUBJECTS = {
    'gillian': ('Gillian', 'The Bell Mourner', 'FD4740', (.46,-1,.17)),
    'adjuchas': ('Adjuchas', 'The Dune Strider', 'FFAA36', (.74,-1,.415)),
    'vasto': ('Vasto Lorde', 'The Broken Crown', '39F3D8', (.39,-1,.20)),
}

def collect(name, objects):
    col=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(col)
    for o in objects:
        for old in list(o.users_collection):old.objects.unlink(o)
        col.objects.link(o)
    return col

def disk(name,r,depth,z,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=144,radius=r,depth=depth,location=(0,0,z));o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    bevel=o.modifiers.new('Turned edge','BEVEL');bevel.width=.035;bevel.segments=3
    return o

def lighting(scene):
    def soft(name,loc,target,color,power,size):
        l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.size=size;l.color=color;o=bpy.data.objects.new(name,l);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    soft('01 | warm porcelain key',(-4.8,-6.4,10),(0,0,3),(1,.84,.67),1540,6.2)
    soft('02 | cool open fill',(5,-5,6),(0,0,2.8),(.63,.78,1),1120,6.0)
    soft('03 | silver edge',(2.5,4.4,8.1),(0,0,3.2),(.67,.81,1),2350,4)
    soft('04 | amber kicker',(-4.6,2.8,5),(0,0,3.2),(1,.52,.27),1220,3.2)
    soft('05 | mask catchlight',(-.8,-7,4.2),(0,0,4.5),(1,.91,.80),230,2.1)
    scene.world=bpy.data.worlds.new('Cyclorama | slate air');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.23,.28,.37,1);bg.inputs[1].default_value=.36

def stage(scene,slug,objects,lowest):
    bpy.context.view_layer.update()
    # Size each turntable to the footprint, not the widest point of a crown or a tail tip.
    support=[]
    for a in objects:
        coords=[a.matrix_world @ v.co for v in a.data.vertices];support.extend(math.hypot(p.x,p.y) for p in coords if p.z<lowest+.35)
    r=max(1.65,max(support,default=2)+.30);r=min(4.8,r);base=lowest-.008
    basalt=material('Plinth | turned basalt','343B47',.45,.28,45); brass=material('Plinth | brass hairline','AD8755',.31,.75)
    a=disk('Exhibit | basalt top',r,.22,base-.11,basalt); b=disk('Exhibit | gilt seam',r-.028,.035,base-.232,brass);c=disk('Exhibit | bevelled foot',r-.05,.13,base-.30,basalt)
    # Graduated marks on the top rim, like an instrument dial; one mesh keeps the studio light.
    v=[];f=[]
    for i in range(120):
        t=i/120*math.tau;rad=Vector((math.cos(t), math.sin(t),0));lat=Vector((-math.sin(t),math.cos(t),0));start=len(v)
        for rr,ww in [(r-.085,-.008),(r-.085,.008),(r-(.24 if i%10==0 else .16 if i%5==0 else .125),.008),(r-(.24 if i%10==0 else .16 if i%5==0 else .125),-.008)]:v.append(rad*rr+lat*ww+Vector((0,0,base+.002)))
        f.append(tuple(range(start,start+4)))
    ticks=mesh('Exhibit | survey graduations',v,f,brass,False)
    floor=material('Atlas studio | blue slate','454E5D',.78,.04,0)
    bpy.ops.mesh.primitive_plane_add(size=180,location=(0,0,base-.367));ground=bpy.context.object;ground.name='Studio | seamless floor';ground.data.materials.append(floor)
    return [a,b,c,ticks],ground

def set_camera(scene,points,vec,w,h,pad=1.11,target=None,scale=None):
    cam=scene.camera; direction=Vector(vec).normalized();rot=(-direction).to_track_quat('-Z','Y');right=rot @ Vector((1,0,0));up=rot @ Vector((0,1,0));xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points]
    center=right*((max(xs)+min(xs))/2)+up*((max(ys)+min(ys))/2) if target is None else Vector(target)
    dim=max((max(ys)-min(ys)),(max(xs)-min(xs))*h/w)*pad
    cam.location=center+direction*22;cam.rotation_euler=rot.to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=(scale or dim)*max(1,w/h);cam.data.clip_end=180;scene.render.resolution_x=w;scene.render.resolution_y=h
    return center

def render(scene,path,samples):
    scene.cycles.samples=samples;scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size>2000, path

def run(slug,out):
    out.mkdir(parents=True,exist_ok=True);name,title,accent,view=SUBJECTS[slug];scene=bpy.context.scene
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);palette(accent);importlib.import_module(slug).build();bpy.context.view_layer.update()
    models=[o for o in scene.objects if o.type=='MESH'];assert len(models)>=20;specimen=collect('01 · '+name+' | specimen',models)
    pts=[o.matrix_world @ v.co for o in models for v in o.data.vertices];assert all(math.isfinite(k) for p in pts for k in p);low=min(p.z for p in pts)
    for o in models:o.select_set(True)
    bpy.context.view_layer.objects.active=models[0]
    bpy.ops.export_scene.gltf(filepath=str(out/(slug+'.glb')),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_apply=True)
    bpy.ops.object.select_all(action='DESELECT'); plinth,ground=stage(scene,slug,models,low);collect('02 · Instrument plinth',plinth);lighting(scene)
    cam=bpy.data.objects.new('Lens | orthographic specimen portrait',bpy.data.cameras.new('Exhibition lens'));scene.collection.objects.link(cam);scene.camera=cam
    collect('03 · Studio and lens',[o for o in scene.objects if o.type in ('CAMERA','LIGHT')]+[ground]);bpy.context.view_layer.update()
    points=pts+[o.matrix_world @ v.co for o in plinth for v in o.data.vertices];w,h=(1400,1120) if slug=='adjuchas' else (1120,1400)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.use_denoising=True;scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2
    scene.render.resolution_percentage=100;scene.render.film_transparent=False;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX' if bpy.app.version>=(4,0,0) else 'Filmic';scene.render.threads_mode='AUTO';scene.display.shading.color_type='MATERIAL';scene.render.filepath='//'+slug+'.png';scene.cycles.samples=40
    center=set_camera(scene,points,view,w,h,1.11);scene['Specimen']=name;scene['Study']=title;scene['Edition']='Hollow Reliquaries / I';scene['Source']='Original Blender concept sculpture for BleachSMP; not an in-game replacement.'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False;area.spaces.active.shading.color_type='MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(slug+'.blend')),compress=True);render(scene,out/(slug+'.png'),40)
    head={'gillian':(0,-.23,5.50),'vasto':(.10,-.20,5.24),'adjuchas':(.10,-1.99,2.38)}[slug]
    # Pick up facial centre from artist-marked anatomy, when the sculpt publishes its own detail target.
    detail=getattr(importlib.import_module(slug),'PORTRAIT',None)
    if detail is not None:head,portrait_scale=detail
    else:portrait_scale={'gillian':3.52,'vasto':3.42,'adjuchas':3.20}[slug]
    set_camera(scene,points,view,1120,900,target=head,scale=portrait_scale);render(scene,out/(slug+'-detail.png'),36)
    # Equal framing across a full revolution; circular envelope prevents long tails clipping at side views.
    mid=Vector((0,0,(low+max(p.z for p in pts))/2-.11));elev={'gillian':.16,'vasto':.18,'adjuchas':.35}[slug];v=Vector((0,-1,elev)).normalized();circle=max(math.hypot(p.x-mid.x,p.y-mid.y) for p in points)
    tall=max(abs((p.z-mid.z)*abs(v.y))+math.hypot(p.x-mid.x,p.y-mid.y)*v.z for p in points)*2
    scale=max(tall,circle*2)*1.08;scene.render.resolution_x=scene.render.resolution_y=512;scene.cycles.samples=6;scene.render.image_settings.compression=15
    (out/'frames').mkdir(exist_ok=True)
    for j in range(48):
        a=math.atan2(view[0],-view[1])+j*math.tau/48;direction=Vector((math.sin(a),-math.cos(a),elev)).normalized();cam.location=mid+direction*22;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;render(scene,out/'frames'/f'{j:03d}.png',6)
    (out/'model.json').write_text(json.dumps({'subject':name,'edition':title,'objects':len(models),'vertices':len(pts),'blender':bpy.app.version_string,'bounds':[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)],'ci_run':os.getenv('GITHUB_RUN_ID')},indent=2))

if __name__=='__main__':
    slug,output=sys.argv[sys.argv.index('--')+1:];run(slug, Path(output).resolve())
