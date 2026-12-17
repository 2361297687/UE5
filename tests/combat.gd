extends SceneTree
var g
var failed = false

func _initialize():
	run.call_deferred()

func check(ok,message):
	if not ok:
		failed = true
		push_error(message)

func tap(code):
	var event = InputEventKey.new()
	event.keycode = code
	event.pressed = true
	g._input(event)

func frames(n):
	for i in n:
		if g.state==1: g.tick(1./60.)

func run():
	change_scene_to_file("res://arena.tscn")
	await scene_changed
	g = current_scene
	g.set_process(false)
	check(g.hp>=5400 and g.second_person,"initial HP or camera")
	for clip in ["Stomp","GroundSlam","Walk","Idle"]:
		check(g.monster.has_animation(clip),"missing boss clip "+clip)
	check(g.legs.Run.size()==6,"missing lower body motion")
	tap(KEY_ENTER)
	tap(KEY_ESCAPE)
	check(paused and g.state==4,"pause")
	tap(KEY_ESCAPE)
	tap(KEY_TAB)
	check(not g.second_person and not paused,"resume and switch")
	tap(KEY_TAB)
	tap(KEY_F2)
	check(g.lightweight and not g.stage.sun.shadow_enabled,"low detail")
	tap(KEY_F2)
	tap(KEY_Q)
	frames(25)
	check(g.buff>5 and g.skills[0].active,"Q")
	tap(KEY_E)
	frames(58)
	check(g.hp==5900 and g.skills[1].count==1,"E hit "+str(g.hp))
	tap(KEY_R)
	var hits = []
	for i in 90:
		var last = g.hp
		frames(1)
		if g.hp<last: hits.append(i)
		if i%5==0: g.render(5./60.)
	check(g.hp==5690 and hits.size()==3 and hits[2]-hits[0]==48,"R pulses "+str(hits))
	frames(40) # Let the first slam land before starting Nova.
	tap(KEY_T)
	frames(91)
	check(g.hp==5330 and g.skills[3].count==1,"T hit "+str(g.hp))
	check(g.life==78,"slam damage "+str(g.life))
	var attacks = {}
	for i in 3600:
		if g.state!=1: break
		if g.attack>=0:
			attacks[g.attack]=true
			if absf(g.CONTACT[g.attack]-g.attack_time-.27)<.009: tap(KEY_SPACE)
		for key in [KEY_T,KEY_R,KEY_E,KEY_Q]:
			if g.cd[g.SKILLS.find(key)]<=0:
				tap(key)
				break
		tap(KEY_J)
		frames(1)
		if i%32==0 and g.state==1: g.render(1./60.)
	check(attacks.size()==2 and g.state==2 and g.hp==0,"victory and both attack types")
	print("R hits ",hits," victory state ",g.state," life ",g.life," elapsed ",g.clock)
	quit(1 if failed else 0)
