"""Apply materials to the original Barok mesh. Run with Blender 4.3."""
import bpy
import os
import sys
import math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
maps=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(root.parent/'guardian_preview'/'Guardians.blend'))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
boss=bpy.data.objects['Barok']
boss.rotation_euler.z=0
for obj in list(bpy.data.collections['Starlight'].objects):
    bpy.data.objects.remove(obj,do_unlink=True)
bpy.data.collections.remove(bpy.data.collections['Starlight'])
scene.render.resolution_percentage=int(os.getenv('SIZE',100))
scene.cycles.samples=int(os.getenv('SAMPLES',12))
scene.cycles.use_denoising=False
bpy.context.view_layer.update()

def camera(center,axis,scale,w,h):
    cam=scene.camera
    cam.location=(Vector(center)+Vector(axis))*boss.scale.x
    cam.rotation_euler=(-Vector(axis)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale*boss.scale.x
    scene.render.resolution_x=w
    scene.render.resolution_y=h

def render_filtered(oidn,name):
    """Run the same Intel RT filter on systems with no built-in Cycles denoiser."""
    import subprocess, tempfile
    import numpy as np
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp)
        scene.render.image_settings.file_format='OPEN_EXR'
        scene.render.filepath=str(work/'pass.exr')
        bpy.ops.render.render(write_still=True)
        image=bpy.data.images.load(scene.render.filepath)
        w,h=image.size
        rgba=np.empty((h,w,4),dtype=np.float32)
        image.pixels.foreach_get(rgba.ravel())
        with (work/'pass.pfm').open('wb') as out:
            print_header='PF'+chr(10)+f'{w} {h}'+chr(10)+'-1.0'+chr(10)
            out.write(print_header.encode())
            rgba[:,:,:3].copy().tofile(out)
        subprocess.run([oidn,'-d','cpu','--threads','4','--hdr','pass.pfm','-o','clean.pfm'],cwd=work,check=True)
        with (work/'clean.pfm').open('rb') as data:
            assert data.readline().strip()==b'PF'
            assert list(map(int,data.readline().split()))==[w,h]
            assert float(data.readline())<0
            rgba[:,:,:3]=np.fromfile(data,dtype=np.float32).reshape(h,w,3)
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_depth='8'
        scene.render.filepath=str(root/(name+'.png'))
        image.save_render(scene.render.filepath,scene=scene)
        bpy.data.images.remove(image)


def render(name):
    if os.getenv('OIDN'):
        return render_filtered(os.getenv('OIDN'),name)
    scene.render.filepath=str(root/(name+'.png'))
    scene.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)

def full():
    camera((0,0,2.99),(8.3,-19,4.37),9.65,1440,1120)

def close():
    camera((.11,-1.35,3.86),(2.9,-19,3.4),5.69,1600,1000)

# Every original surface is a sequence of rings. The UV seam runs along
# its first edge. Read topology directly, without splitting any mesh vertices.
def surfaces(mesh):
    polygons=mesh.polygons
    first=0
    while first<len(polygons):
        face=polygons[first]
        source=mesh.materials[face.material_index].name
        width=face.vertices[3]-face.vertices[0]
        closed=source!='Wine'
        count=width if closed else width-1
        last=first
        while last<len(polygons) and len(polygons[last].vertices)==4:
            last+=count
            if not closed and last-first==16*count:break
        rows=(last-first)//count
        assert rows>0 and last<=len(polygons)
        yield source,first,count,rows,closed
        first=last+2 if closed else last

def finish_type(part,original,width):
    if original in ('Ember','Fire','Flash','Garnet','Throat','Gum'):return None
    if original=='Wine':return 'membrane'
    if original=='Ivory':return 'enamel'
    if original in ('Antler','Dark keratin'):return 'growth'
    if original in ('Grey tips','Silver mane','Snow'):return 'mane'
    if original in ('Umber','Claw'):return 'onyx'
    if original=='Suede':return 'nose'
    if original=='Tongue':return 'tongue'
    if original=='Rim':return 'trim'
    if original in ('Iron','Pauldron','Burnished pewter'):
        if part.startswith('Pauldron'):
            if width==16 and original in ('Pauldron','Iron'):return 'etch'
            if original=='Burnished pewter' or width==10:return 'trim'
        if width==10 and part.startswith('Leg'):return 'trim'
        return 'iron'
    if original in ('Lip','Wing bone','Crease') or part=='Muzzle':return 'hide'
    if part.startswith('Arm') and original=='Sienna' and width==28:return 'hide'
    return 'coat'

library={}
def new_node(nodes,kind,x,y):
    node=nodes.new(kind)
    node.location=(x,y)
    return node

def material(style):
    if style in library:return library[style]
    m=bpy.data.materials.new('Barok • '+style)
    m.use_nodes=True
    graph=m.node_tree
    graph.nodes.clear()
    wire=graph.links.new
    shader=new_node(graph.nodes,'ShaderNodeBsdfPrincipled',360,340)
    out=new_node(graph.nodes,'ShaderNodeOutputMaterial',700,340)
    wire(shader.outputs[0],out.inputs[0])
    def tex(channel,y):
        image=bpy.data.images.load(str(maps/(style+'_'+channel+'.png')))
        if channel!='base':image.colorspace_settings.name='Non-Color'
        image.pack()
        node=new_node(graph.nodes,'ShaderNodeTexImage',-670,y)
        node.image=image
        node.label=channel
        return node.outputs['Color']
    base=tex('base',650)
    attr=new_node(graph.nodes,'ShaderNodeVertexColor',-660,350)
    attr.layer_name='Patina'
    mix=new_node(graph.nodes,'ShaderNodeMixRGB',-147,549)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    wire(attr.outputs['Color'],mix.inputs[1])
    wire(base,mix.inputs[2])
    wire(mix.outputs[0],shader.inputs['Base Color'])
    split=new_node(graph.nodes,'ShaderNodeSeparateColor',-129,187)
    wire(tex('mr',155),split.inputs[0])
    wire(split.outputs[1],shader.inputs['Roughness'])
    wire(split.outputs[2],shader.inputs['Metallic'])
    bump=new_node(graph.nodes,'ShaderNodeNormalMap',-132,-108)
    bump.inputs['Strength'].default_value={'coat':.77,'hide':.67,'mane':.62,'membrane':.65,'enamel':.38,'nose':.49}.get(style,.8)
    wire(tex('normal',-191),bump.inputs['Color'])
    wire(bump.outputs['Normal'],shader.inputs['Normal'])
    library[style]=m
    return m

def occlusion_tree():
    world=[]
    faces=[]
    for obj in boss.children:
        base=len(world)
        world.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(base+j for j in f.vertices) for f in obj.data.polygons)
    return BVHTree.FromPolygons(world,faces)

def shade(obj,tree):
    mesh=obj.data
    layer=mesh.color_attributes.new(name='Patina',type='FLOAT_COLOR',domain='POINT')
    mesh.color_attributes.active_color=layer
    # The pose is static. Bake short-range contact into linear vertex colors.
    for vertex in mesh.vertices:
        p=obj.matrix_world@vertex.co
        n=vertex.normal
        side=n.orthogonal().normalized()
        up=n.cross(side)
        dark=0
        for ray in (n,side,-side,up,-up):
            distance=tree.ray_cast(p+.008*n,.66*n+ray,.66)[3]
            if distance!=None:dark+=.128*(1-distance/.66)
        layer.data[vertex.index].color=(1-dark,1-dark,1-dark,1)
    return layer

def wrap(obj,tree):
    mesh=obj.data
    patina=shade(obj,tree)
    tex=mesh.uv_layers.new(name='Grain')
    replacements={}
    # V runs from strand root to tip. Other surfaces use integer repeats in U.
    for source,start,count,rows,closed in list(surfaces(mesh)):
        style=finish_type(obj.name,source,count)
        if not style:continue
        if style not in replacements:
            replacements[style]=len(mesh.materials)
            mesh.materials.append(material(style))
        slot=replacements[style]
        repeat=1
        if style in ('hide','coat','iron','onyx','trim'):
            repeat=3 if count>24 else 2
        if source=='Ivory' and obj.name=='Torso':repeat=1
        index0=mesh.polygons[start].vertices[0]
        stride=count if closed else count+1
        tint={'Umber':(.49,.36,.34),'Crease':(.28,.22,.18),'Lip':(.84,.68,.64),
              'Wing bone':(.55,.40,.44),'Dark keratin':(.52,.44,.37),
              'Grey tips':(.72,.7,.7),'Sienna':(1.12,1.05,1.0),
              'Chestnut':(.84,.77,.71),'Silver mane':(.92,.92,.95),
              'Iron':(.73,.76,.86)}.get(source,(1.,1.,1.))
        for j in range(rows+1):
            t=j/rows
            weight=1.
            if style=='mane':weight=.63+.54*min(1,t*2.5)
            if style=='enamel' and obj.name=='Torso':weight=.75+.22*math.sin(math.pi*t)
            if style=='growth' and rows==4:weight=.61
            if style=='coat':weight=.79+.25*math.sin(t*math.pi)
            for k in range(stride):
                vc=patina.data[index0+j*stride+k]
                vc.color=tuple(min(1,vc.color[i]*tint[i]*weight) for i in range(3))+(1.,)
        def uv(x,y):
            t=y/rows
            if style=='enamel' and obj.name!='Muzzle':t=.32+.66*t
            if style=='etch' and source=='Iron':t=t+.043
            if style in ('trim','iron') and count==10:return (x/count,y/rows*5.)
            return (x/count*repeat,t)
        for j in range(rows):
            for k in range(count):
                f=mesh.polygons[start+j*count+k]
                f.material_index=slot
                for loop,coord in zip(f.loop_indices,[(k,j),(k+1,j),(k+1,j+1),(k,j+1)]):
                    tex.data[loop].uv=uv(*coord)
        if closed:
            for k in range(2):
                cap=mesh.polygons[start+rows*count+k]
                cap.material_index=slot
                for idx,loop in enumerate(cap.loop_indices):
                    angle=math.tau*idx/count
                    tex.data[loop].uv=(.5+.28*math.cos(angle),.5+.28*math.sin(angle))
    used={face.material_index for face in mesh.polygons}
    for slot in reversed(range(len(mesh.materials))):
        if slot not in used:mesh.materials.pop(index=slot)
    mesh.update()

if os.getenv('ORIGINAL'):
    close()
    render('ReferenceDetail')
tree=occlusion_tree()
for obj in boss.children:
    wrap(obj,tree)
bpy.ops.object.select_all(action='DESELECT')
for ob in [boss,*boss.children]:ob.select_set(True)
bpy.context.view_layer.objects.active=boss
# MikkTSpace needs triangles or quads. Tessellate caps only on the export copy.
for ob in boss.children:
    cap=ob.modifiers.new('CapTriangles','TRIANGULATE')
    cap.min_vertices=5
    cap.ngon_method='CLIP'
bpy.ops.export_scene.gltf(export_apply=True,filepath=str(root/'Barok.glb'),export_format='GLB',
    use_selection=True,export_vertex_color='ACTIVE',export_tangents=True)
for ob in boss.children:
    ob.modifiers.remove(ob.modifiers['CapTriangles'])
bpy.ops.object.select_all(action='DESELECT')
full()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=0
        space.overlay.show_overlays=False
        space.shading.type='MATERIAL'
scene.render.filepath='//Barok.png'
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Barok.blend'),compress=True)
if os.getenv('PROOF'):
    render('Barok')
    close()
    render('Detail')
