"""CI post: validate the self-contained models and assemble the photographic catalogue."""
import hashlib
import json
import struct
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROWS=[('gillian','Gillian','THE BELL MOURNER','#d97265'),('adjuchas','Adjuchas','THE DUNE STRIDER','#e7ad59'),('vasto','Vasto Lorde','THE BROKEN CROWN','#7fcdc0')]
root=Path(sys.argv[1]); board=Image.new('RGB',(1680,1020),'#121820');d=ImageDraw.Draw(board);font='/usr/share/fonts/truetype/dejavu/DejaVu'
def letter(x,y,caption,size=15,face='SansMono',color='#e7e1d5',anchor='ls'):
    d.text((x,y),caption,font=ImageFont.truetype(font+face+'.ttf',size),fill=color,anchor=anchor)
letter(36,66,'Hollow Reliquaries',54,'Serif');letter(1644,57,'BLEACHSMP     /     SCULPTURE STUDIES     /     VOL. I',17,anchor='rs');d.line((36,91,1644,91),fill='#61636a')
for i,(slug,name,sub,accent) in enumerate(ROWS):
    p=root/('specimen-'+slug); info=json.loads((p/'model.json').read_text());assert info['ci_run'] and info['vertices']>5000
    glb=(p/(slug+'.glb')).read_bytes();assert glb[:4]==b'glTF' and struct.unpack_from('<II',glb,4)==(2,len(glb));size,typ=struct.unpack_from('<II',glb,12);doc=json.loads(glb[20:20+size]);assert typ==0x4e4f534a and len(doc['meshes'])>=20 and not doc.get('cameras') and not any('uri' in b for b in doc['buffers'])
    assert (p/(slug+'.blend')).stat().st_size>50000 and (p/(slug+'-orbit.mp4')).stat().st_size>5000
    x=36+i*544;w=520
    with Image.open(p/(slug+'.png')) as main, Image.open(p/(slug+'-detail.png')) as detail:
        # Consistent aperture for three radically different silhouettes; do not crop the hunter's tail.
        pic=Image.new('RGB',(w,565),'#20242c');a=ImageOps.contain(main.convert('RGB'),(w,565),Image.Resampling.LANCZOS);pic.paste(a,((w-a.width)//2,(565-a.height)//2));board.paste(pic,(x,114));b=ImageOps.fit(detail.convert('RGB'),(w,175),Image.Resampling.LANCZOS,centering=(.50,.40));board.paste(b,(x,690))
    d.rectangle((x,888,x+9,897),fill=accent);letter(x+20,899,f'0{i+1}    /    {sub}',17);letter(x,965,name,48,'Serif');
letter(1644,994,'BLENDER  /  CYCLES',12,color='#9fabb4',anchor='rs');board.save(root/'contact-sheet.jpg',quality=92,subsampling=0,optimize=True)
(root/'OPEN-ME.txt').write_text('HOLLOW RELIQUARIES / BLEACHSMP\n\nEach specimen folder contains an editable .blend (including studio), a creature-only GLB, two Cycles photographs and a seamless MP4 turntable. These are display sculpts, not replacements for in-game models. The .blend files open on their hero camera. Switch to Material Preview or Rendered mode to inspect shaders. Use the GLB for an interactive mobile viewer.\n\nEverything was modelled, exported and rendered by GitHub Actions. For the exact build, see the ci_run field in each model.json.\n')
files=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS');(root/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n' for p in files))
