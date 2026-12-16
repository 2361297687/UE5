extends SceneTree
var arena
var frame=0

func _initialize():
	arena=load("res://arena.tscn").instantiate()
	root.add_child.call_deferred(arena)

func _process(_dt):
	frame+=1
	match frame:
		3:
			arena.state=1
			arena.hero.position=Vector3.BACK*3
			arena.boss.position=Vector3.ZERO
			arena.facing=Vector3.BACK
			arena.attack=.825
			arena.taps[KEY_SHIFT]=true
			arena.taps[KEY_W]=true
		5:
			assert(arena.life==100)
			arena.hero.position=Vector3.FORWARD*3
		22:
			arena.attack=.825
		25:
			assert(arena.life==100)
			arena.hero.position=Vector3.BACK*3
			arena.taps[KEY_SPACE]=true
		45:
			arena.attack=.825
		48:
			assert(arena.life==100)
			arena.hero.position=Vector3.BACK*11.7
			arena.taps[KEY_S]=true
			arena.boss.position=Vector3.FORWARD*10
			arena.launch(3)
		107:
			assert(arena.shots.is_empty() and arena.hp==1440)
			assert(arena.hero.position.z<=11.75)
		1050:
			assert(arena.state==3)
			print("PASS dodge, rear, jump, arena, range, defeat")
			quit()
	return false
