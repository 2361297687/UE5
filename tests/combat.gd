extends SceneTree
var arena
var f=0
func _initialize():
	arena=load("res://arena.tscn").instantiate()
	root.add_child.call_deferred(arena)
func tap(k):
	var e=InputEventKey.new()
	e.keycode=k
	e.pressed=true
	arena._input(e)
func _process(dt):
	f+=1
	match f:
		2:tap(KEY_ENTER)
		4:tap(KEY_E)
		32:
			assert(arena.hp==1700)
			tap(KEY_R)
		94:
			assert(arena.hp==1490)
			tap(KEY_T)
		163:
			assert(arena.hp==1130)
			assert(arena.life==80)
			tap(KEY_Q)
			tap(KEY_SPACE)
			tap(KEY_SHIFT)
			tap(KEY_A)
		169:
			assert(arena.hero.position.y>0 and arena.dash>0 and arena.buff>0)
			tap(KEY_ESCAPE)
			assert(paused)
			tap(KEY_ESCAPE)
		1250:
			print("FAIL timeout ",arena.state," ",arena.hp)
			quit(1)
	if f>180:
		if f%100==0:tap(KEY_E)
		if f%180==0:tap(KEY_R)
		tap(KEY_J)
		if arena.state==2:
			print("PASS victory ",f," hp ",arena.life)
			quit()
	return false
