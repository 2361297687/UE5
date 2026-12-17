"""Run with Blender 4.3. Build a skinned V3 and three baked animation clips."""
import bpy
import math
from pathlib import Path
from math import pi, sin, cos, radians, tau
from mathutils import Vector as V, Matrix as M

root = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(root.parent/'barok_reactor'/'Barok.blend'))
scene = bpy.context.scene
scene.render.fps = 30
bpy.context.preferences.filepaths.save_version = 0
boss = bpy.data.objects['Barok']
scale = boss.scale.x
meshes = list(boss.children)
for name in ['Dock • inspection stage']:
    bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
bpy.data.objects['Slate'].location.z = -.01
bpy.ops.object.select_all(action='DESELECT')
for obj in meshes:
    obj.data.transform(M.Diagonal((scale,scale,scale,1)) @ obj.matrix_basis)
    obj.parent = None
    obj.matrix_world = M.Identity(4)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
bpy.data.objects.remove(boss,do_unlink=True)
rig = bpy.data.objects.new('Barok',bpy.data.armatures.new('Barok skeleton'))
scene.collection.objects.link(rig)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
sides = [(-1,'.L'),(1,'.R')]
joints = {}
parents = {}
def bone(name,parent,xyz,length=.32):
    joints[name] = V(xyz)
    parents[name] = parent
    edit = rig.data.edit_bones.new(name)
    edit.head = V(xyz)*scale
    edit.tail = (V(xyz)+V((0,length,0)))*scale
    if parent:
        edit.parent = rig.data.edit_bones[parent]

bone('Hips',None,(0,0,1.48))
bone('Spine','Hips',(0,0,1.7))
bone('Chest','Spine',(0,0,2.71))
bone('Head','Chest',(0,-1.09,3.9))
bone('Jaw','Head',(0,-1.86,3.18))
for s,k in sides:
    bone('Wing'+k,'Chest',(s*.68,.79,3.66))
    bone('Spar'+k,'Wing'+k,(s*1.38,1.13,5.83))
    bone('Shoulder'+k,'Chest',(s*1.72,0,3.46))
    bone('Arm'+k,'Shoulder'+k,(s*2.14,-.08,3.45))
    bone('Elbow'+k,'Arm'+k,(s*2.53,-.33,2.43))
    bone('Hand'+k,'Elbow'+k,(s*2.67,-1.24,1.8))
    bone('Thigh'+k,'Hips',(s*.84,.08,1.45))
    bone('Knee'+k,'Thigh'+k,(s*1.2,-.43,.9))
    bone('Foot'+k,'Knee'+k,(s*1.11,-.15,.32))
bpy.ops.object.mode_set(mode='OBJECT')
def clamp(t):
    return min(1,max(0,t))
def smooth(t):
    t = clamp(t)
    return t*t*(3-2*t)
def between(a,b,t):
    return smooth((t-a)/(b-a))

def weights(name,p):
    x,y,z = p
    side = '.'+name[-1]
    def mix(a,b,w):
        return [(a,1-w),(b,w)]
    if name=='Torso':
        if z<2.35:
            return mix('Hips','Spine',between(1.42,2.29,z))
        return mix('Spine','Chest',between(2.35,3.43,z))
    if name=='Muzzle':
        return mix('Head','Jaw',1-between(2.94,3.38,z))
    if name.startswith('Arm.'):
        wrist = between(.88,1.49,-y+.23*(1.82-z))
        bend = between(2.78,2.13,z-.43*(-y-.33))
        return [('Arm'+side,(1-bend)*(1-wrist)), ('Elbow'+side,bend*(1-wrist)),('Hand'+side,wrist)]
    if name.startswith('Gauntlet'):
        if y < -1.6:
            return [('Hand'+side,1)]
        return mix('Arm'+side,'Elbow'+side,between(3.07,2.57,z))
    if name.startswith('Leg.'):
        if z < .65:
            return mix('Foot'+side,'Knee'+side,between(.32,.62,z))
        return mix('Knee'+side,'Thigh'+side,between(.65,1.08,z))
    if name.startswith('Wing'):
        return mix('Wing'+side,'Spar'+side,between(1.29,2.12,abs(x)))
    if name.startswith('Mantle'):
        return [('Shoulder'+side,1)]
    if name.startswith('Knee lock'):
        return [('Knee'+side,1)]
    if name.startswith('Furnace'):
        return [('Spine',1)]
    if name=='Heat exchanger':
        return [('Chest',1)]
    return [('Head',1)]

for obj in meshes:
    obj.parent = rig
    groups = {}
    for v in obj.data.vertices:
        for name,w in weights(obj.name,v.co/scale):
            if w<=0:
                continue
            if name not in groups:
                groups[name] = obj.vertex_groups.new(name=name)
            groups[name].add([v.index],w,'REPLACE')
    obj.modifiers.new('Skin','ARMATURE').object = rig

def rotation(x=0,y=0,z=0):
    return M.Rotation(radians(z),3,'Z') @ M.Rotation(radians(y),3,'Y') @ M.Rotation(radians(x),3,'X')
def local(p):
    return M.Translation(p)
def transform(p,r):
    return local(p) @ r.to_4x4()
def fk(name,angles=(0,0,0),offset=(0,0,0)):
    parent = parents[name]
    pose[name] = pose[parent] @ transform(joints[name]-joints[parent]+V(offset),rotation(*angles))
def absolute(name,angles,offset=(0,0,0)):
    parent = parents[name]
    pivot = pose[parent] @ (joints[name]-joints[parent]) + V(offset)
    pose[name] = transform(pivot,rotation(*angles))

def leg(s,k,advance,lift,roll):
    # Fixed stance target, forward pole vector and analytic two-link knee.
    thigh,knee,foot = [label+k for label in ('Thigh','Knee','Foot')]
    h,j,a = [joints[n] for n in (thigh,knee,foot)]
    hip = pose['Hips'] @ (h-joints['Hips'])
    ankle = a + V((0,-advance,lift))
    line = ankle-hip
    axis = line.normalized()
    pole = j-h
    pole -= (a-h).normalized()*pole.dot((a-h).normalized())
    pole = (pole-axis*pole.dot(axis)).normalized()
    upper,lower = (j-h).length,(a-j).length
    along = (upper**2-lower**2+line.length_squared)/(2*line.length)
    target = hip+axis*along+pole*math.sqrt(max(.0001,upper**2-along**2))
    pose[thigh] = transform(hip,(j-h).rotation_difference(target-hip).to_matrix())
    pose[knee] = transform(target,(a-j).rotation_difference(ankle-target).to_matrix())
    pose[foot] = transform(ankle,rotation(roll))

# Seconds, pelvis height, forward travel, spine bend, head pitch, upper arm,
# forearm, hand, spread, shoulder lift, wing flare, jaw opening.
keys = [
 (0,0,0,0,0,0,0,0,0,0,0,0),
 (.34,-.245,-.09,13,7,24,15,9,8,-.06,8,-3),
 (.54,-.21,-.14,9,4,10,-11,-2,19,.04,16,1),
 (.95,.065,-.09,-10,-14,-104,-115,-89,34,.17,26,10),
 (1.18,.085,-.04,-13,-11,-132,-122,-104,24,.23,32,12),
 (1.35,.043,.016,-9,-1,-128,-119,-106,21,.21,36,10),
 (1.47,-.114,.124,5,13,-94,-96,-87,16,.11,31,7),
 (1.567,-.29,.21,22,19,-37,-38,-34,5,-.08,16,3),
 (1.60,-.414,.246,32,23,-3,12,-7,1,-.16,8,0),
 (1.70,-.483,.272,35,28,-5,10,-7,1,-.21,-3,-3),
 (1.87,-.428,.27,32,23,-4,11,-7,1,-.169,-7,-1),
 (2.09,-.413,.244,31,16,-3,12,-7,1,-.14,-2,2),
 (2.42,-.274,.165,23,6,-11,2,-12,5,-.065,7,5),
 (2.86,-.057,.035,6,0,-4,-7,-11,3,.01,8,1),
 (3.19,.018,-.014,-2,-3,6,6,3,0,.014,2,0),
 (3.60,0,0,0,0,0,0,0,0,0,0,0)]
def smash(t):
    i = next((i for i in range(len(keys)-1) if keys[i+1][0]>=t),len(keys)-2)
    a,b = keys[i:i+2]
    prev,nxt = keys[max(0,i-1)],keys[min(len(keys)-1,i+2)]
    dt = b[0]-a[0]
    u = clamp((t-a[0])/dt)
    values = []
    for j in range(1,len(a)):
        def slope(l,m,r):
            if (m[j]-l[j])*(r[j]-m[j])<=0:
                return 0
            return (r[j]-l[j])/(r[0]-l[0])
        values.append(a[j]+(b[j]-a[j])*smooth(u)+dt*u*(1-u)*((1-u)*slope(prev,a,b)-u*slope(a,b,nxt)))
    return values

def animate(name,t):
    walk = name=='Walk'
    idle = name=='Idle'
    slam = name=='GroundSlam'
    phase = tau*t/(1.6 if walk else 4.8)
    weight = sin(phase)
    breath = sin(phase*2)
    drop,reach,bend,look,arm,fore,hand,spread,shrug,flare,jaw = smash(t if slam else 0)
    sway = yaw = tilt = 0
    if idle:
        sway = .075*weight
        drop = .026*breath
        bend = -1.92*breath
        look = 2.73*sin(2*phase-.45)
        yaw = 3*weight
        tilt = -1.7*weight
        shrug = .057*breath
        flare = 5.8*sin(2*phase-.61)
        jaw = 2.8*sin(2*phase-.51)
    if walk:
        sway = .18*sin(phase+.04)
        drop = -.079*cos(2*phase-.79)-.023
        reach = .047*sin(2*phase-.42)
        bend = 6+2.95*sin(2*phase+.53)
        look = 3.4+2.4*sin(2*phase-.38)
        yaw = -7.7*cos(phase-.29)
        tilt = -3.4*weight
        shrug = .051*sin(2*phase-.93)
        flare = 5.27*sin(2*phase-1.14)
        jaw = 1.92*sin(2*phase-.86)
    twist = 5.2*cos(phase) if walk else 0
    pose['Hips'] = transform(joints['Hips']+V((sway,-reach,drop)),rotation(0,-tilt*.44,twist))
    absolute('Spine',(bend*.6,tilt*.35,yaw*.38))
    absolute('Chest',(bend,tilt,yaw))
    absolute('Head',(look,tilt*.49,5.8*sin(phase-.39) if idle else yaw*.17))
    fk('Jaw',(jaw,0,0))
    for s,k in sides:
        u = (t/1.6+(0 if s==1 else .5))%1
        step = clamp((u-.56)/.44)
        swing = sin(pi*step)
        advance = 1.8*(.28-u+smooth(step))
        lift = .284*swing**1.4
        roll = -17*sin(tau*step)*swing
        leg(s,k,advance if walk else 0,lift if walk else 0,roll if walk else 0)
        fk('Wing'+k,(-bend*.53+flare*.22,-s*(flare*.58+weight*1.85*(not slam)),s*flare*.43))
        fk('Spar'+k,(0,s*flare*.31,-s*flare*.23))
        pump = s*cos(phase-.24)
        if walk:
            arm = 24*pump+3
            fore = 19*s*cos(phase-.53)-3
            hand = 17*s*cos(phase-.77)-4
            spread = 4+2*s*weight
        if idle:
            arm = 3*sin(2*phase-.6)+s*2.2*weight
            fore = 4*sin(2*phase-1.02)+s*2.5*weight
            hand = 4.6*sin(2*phase-1.21)+s*3*weight
        fk('Shoulder'+k,(-bend*.57,-s*spread*.45,s*spread*.35),(s*spread*.006,0,shrug))
        def arms():
            absolute('Arm'+k,(arm,-s*max(0,spread)*.36,s*spread+yaw*.32))
            absolute('Elbow'+k,(fore,-s*spread*.11,s*spread*.78+yaw*.45))
            absolute('Hand'+k,(hand,0,s*spread*.53+yaw*.47))
        arms()
        if slam:
            lock = between(1.567,1.6,t)*(1-between(2.09,2.46,t))
            if lock:
                palm = pose['Hand'+k]
                low = min((palm @ (p-joints['Hand'+k])).z for p in claws[k])
                pose['Shoulder'+k].translation.z -= low*lock
                arms()

claws = {k:[v.co/scale for v in bpy.data.objects['Arm'+k].data.vertices
              if v.co.z/scale<1.54 and v.co.y/scale<-1.65] for s,k in sides}
pose = {}
rig.animation_data_create()
actions = []
for name,count in [('Idle',144),('Walk',48),('GroundSlam',108)]:
    action = bpy.data.actions.new(name)
    actions.append(action)
    action.use_fake_user = True
    rig.animation_data.action = action
    for frame in range(count+1):
        animate(name,frame/30)
        for label,p in pose.items():
            parent = parents[label]
            delta = pose[parent].inverted() @ p if parent else p.copy()
            delta.translation = (delta.translation-joints[label]+(joints[parent] if parent else V()))*scale
            bone_pose = rig.pose.bones[label]
            q = delta.to_quaternion()
            if q.dot(bone_pose.rotation_quaternion)<0:
                q.negate()
            bone_pose.rotation_quaternion = q
            bone_pose.location = delta.translation
            for path in ('location','rotation_quaternion'):
                bone_pose.keyframe_insert(data_path=path,frame=frame,group=label)
    for curve in action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'
scene.frame_start = 0
scene.frame_end = 108
scene.frame_set(0)
bpy.context.view_layer.update()
for obj in meshes:
    obj.select_set(True)
    cap = obj.modifiers.new('Triangulate caps','TRIANGULATE')
    cap.min_vertices = 5
    cap.ngon_method = 'CLIP'
bpy.ops.export_scene.gltf(filepath=str(root/'review'/'Barok.glb'),export_format='GLB',
    use_selection=True,export_apply=True,export_vertex_color='ACTIVE',export_tangents=True,
    export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
    export_force_sampling=True,export_optimize_animation_size=True)
for obj in meshes:
    obj.modifiers.remove(obj.modifiers['Triangulate caps'])
    obj.select_set(False)
for frame in [0,36,44,46,47,48,50,55,62,69,85,108]:
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    print(frame,[(key,round(min(v.co.z for v in bpy.data.objects[key].evaluated_get(graph).data.vertices),3)) for key in ['Arm.R','Leg.R','Muzzle','Wing.R','Gauntlet • R']])
scene.frame_set(0)
scene.timeline_markers.new('Impact',frame=48)
scene.camera.data.ortho_scale = 25.7
scene.camera.location.z += 1.5
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'BarokMotion.blend'),compress=True)
