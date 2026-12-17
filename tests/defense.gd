extends SceneTree
var g
var failed = false
func _initialize():
	run.call_deferred()
func check(ok,message):
	if not ok:
		failed = true
		push_error(message)
func frames(n):
	for i in n:
		if g.state==1: g.tick(1./60.)
func ready_attack(kind,lead):
	g.hero.position = Vector3.BACK*6.
	g.velocity = Vector3.ZERO
	g.boss.position = Vector3.ZERO
	g.boss.rotation.y = 0.
	g.wind_up(kind)
	frames(roundi(g.CONTACT[kind]*60)-lead)
func run():
	change_scene_to_file("res://arena.tscn")
	await scene_changed
	g = current_scene
	g.set_process(false)
	g.begin()
	var start = g.hero.position.z
	g.taps[KEY_W] = true
	frames(1)
	check(g.hero.position.z>start,"eye-camera W moves away from boss")
	g.second_person = false
	g.velocity = Vector3.ZERO
	g.taps[KEY_W] = true
	start = g.hero.position.z
	frames(1)
	check(g.hero.position.z<start,"rear W moves toward boss")
	ready_attack(0,5)
	g.taps[KEY_SHIFT] = true
	g.taps[KEY_A] = true
	frames(6)
	check(g.life==100 and g.dash>0,"dodge through slam")
	frames(70)
	ready_attack(1,18)
	g.taps[KEY_SPACE] = true
	frames(19)
	check(g.life==100 and g.hero.position.y>1.06,"jump over stomp")
	frames(55)
	ready_attack(1,6)
	g.taps[KEY_T] = true
	frames(7)
	check(g.life==86 and g.stun>0 and g.cd[3]<=0,"stomp stun and refund")
	g.taps[KEY_J] = true
	g.taps[KEY_SPACE] = true
	frames(2)
	check(g.jump==0 and g.cast==-1,"stagger must suppress immediate actions")
	frames(6)
	g.taps[KEY_SPACE] = true
	frames(1)
	check(g.stun<=0 and g.jump>0,"control returns")
	frames(60)
	ready_attack(0,1)
	g.hero.position = Vector3.BACK*19
	frames(2)
	check(g.life==86,"outside slam circle")
	g.hero.position = Vector3.BACK*32
	g.boss.position = Vector3.FORWARD*25
	g.second_person = true
	g.taps[KEY_W] = true
	g.taps[KEY_T] = true
	frames(144)
	check(g.ground(g.hero.position).length()<=32. and g.boss.position.length()<=25.,"bounds")
	check(g.hp==6000 and g.skills[3].count==1 and not g.skills[3].direct,"max range explosion")
	frames(2800)
	check(g.state==3 and g.life==0,"defeat")
	print("Defense complete, state ",g.state,", life ",g.life)
	quit(1 if failed else 0)
