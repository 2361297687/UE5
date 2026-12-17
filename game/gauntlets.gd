extends Skeleton3D
## Eye-camera viewmodel. Reuse the original meshes, skin and live pose but
## compensate for the variable tracking lens to keep the claws at the edges.
var source: Skeleton3D

func bind_arms(body: Skeleton3D):
	source = body
	for i in source.get_bone_count():
		add_bone(source.get_bone_name(i))
		set_bone_parent(i,source.get_bone_parent(i))
		set_bone_rest(i,source.get_bone_rest(i))
	for part in source.get_children():
		if not part is MeshInstance3D: continue
		if not str(part.name).begins_with("Arm_") and not str(part.name).begins_with("Gauntlet"): continue
		var proxy = MeshInstance3D.new()
		add_child(proxy)
		proxy.mesh = part.mesh
		proxy.skin = part.skin
		proxy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		proxy.extra_cull_margin = 4.

func sync(lens: float):
	for i in source.get_bone_count():
		set_bone_pose(i,source.get_bone_pose(i))
	var half_height = 2.4*tan(deg_to_rad(lens*.5))
	var frame = Basis(Vector3.UP,PI)*Basis(Vector3.RIGHT,-1.02)
	basis = frame.scaled(Vector3.ONE*half_height*.295)
	position = Vector3(0,-.71*half_height,-2.4)-basis*Vector3(0,4.05,2.79)
