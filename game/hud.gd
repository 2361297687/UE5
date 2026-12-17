extends Control

var font = preload("res://rift.otf")
var g
const PAPER = Color("fff5dd")
const AQUA = Color("87e4e8")
const DARK = Color("090f13d9")
const GOLD = Color("ffd691")
const ROSE = Color("e05447")
const COLORS = [AQUA, Color("efa6ff"),Color("bc95ff"),Color("729fff")]

func label(x,y,s,size=18,c=PAPER,w=0):
	draw_string(font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_CENTER if w else HORIZONTAL_ALIGNMENT_LEFT,w if w else -1,size,c)

func slab(x,y,w,h,c):
	var p=Vector2(x,y)
	draw_colored_polygon([p+Vector2(5,0),p+Vector2(w,0),p+Vector2(w-5,h),p+Vector2(0,h)],c)

func icon(p,k,c):
	for j in range(4):
		var a=j*PI/2.0
		if k==0:
			var v=p+Vector2(-12+j*7,5-j*3)
			draw_polyline([v+Vector2(-5,7),v+Vector2(5,-7),v+Vector2(2,3)],c,2,true)
		elif k==2:
			draw_arc(p+Vector2.from_angle(a)*6,10,a-1.2,a+1.65,18,c,2.5,true)
		else:
			var r=Vector2.from_angle(a+(.45 if k==1 else 0.0))
			draw_colored_polygon([p+r*4,p+r*19,p+r*7+r.orthogonal()*6],c)
	if k==3:draw_arc(p,13,0,TAU,40,c,1.5,true)

func diamond(x,y,r,c):
	var p = Vector2(x,y)
	draw_colored_polygon([p+Vector2.UP*r,p+Vector2.RIGHT*r,p+Vector2.DOWN*r,p+Vector2.LEFT*r],c)

func numbers():
	for n in g.damage_numbers:
		var u = n.age/.64
		var p = Vector2(640+88*n.side,418)
		if not g.second_person and not g.cam.is_position_behind(n.at):
			p = g.cam.unproject_position(n.at)+Vector2(n.side*43,0)
		p += Vector2(37*n.side*u,-77*sqrt(u))
		var col = PAPER.lerp(Color("ffb552"),n.power)
		col.a = 1.-smoothstep(.52,1.,u)
		var h = int((21+n.power*21)*(1.+.26*exp(-16.*u)))
		draw_string_outline(font,p-Vector2(54,0),str(n.value),HORIZONTAL_ALIGNMENT_CENTER,108,h,5,Color(.04,.01,.07,col.a*.89))
		label(p.x-54,p.y,str(n.value),h,col,108)
	if g.hit_power>.09:
		for j in 4:
			var v = Vector2.from_angle(j*PI/2+.785)
			var c = Vector2(640,389)
			draw_line(c+v*16,c+v*(20.+20.*g.hit_power),Color(GOLD,g.hit_power),3.,true)

func _draw():
	if g==null: return
	if g.state==0:
		draw_rect(Rect2(0,0,1280,34),Color("060d14"))
		draw_rect(Rect2(0,602,1280,118),Color("060d14"))
		slab(25,65,352,149,Color("040c16bc"))
		label(62,104,"R I F T      /      熔 炉 之 主",17,GOLD)
		draw_line(Vector2(64,121),Vector2(319,121),Color("ba9d67"),1)
		diamond(319,121,4,GOLD)
		label(59,184,"暗 影 裂 谷",47,PAPER)
		label(0,648,"按  ENTER  开战      /      TAB  切换视角",22,GOLD,1280)
		label(0,691,"WASD  移动       空格  跳跃       SHIFT  闪避       左键 / J  连射       Q E R T  技能",17,PAPER,1280)
		return
	numbers()
	if g.lightweight: label(34,154,"F2   流畅模式",15,AQUA)
	slab(338,18,604,68,DARK)
	label(0,46,"熔 炉 领 主    ·    巴 洛 克",20,GOLD,1280)
	label(773,46,str(g.hp)+" / "+str(g.MAX_HP),14,PAPER,144)
	slab(358,59,564,10,Color("501d22"))
	slab(358,59,5+559*float(g.hp)/g.MAX_HP,10,ROSE)
	for i in 5:
		draw_line(Vector2(452+i*93,59),Vector2(448+i*93,69),DARK,2.)
	diamond(353,64,7,GOLD)
	diamond(927,64,7,GOLD)
	if g.warning.visible:
		var t = g.CONTACT[g.attack]-g.attack_time
		var hot = g.ground(g.hero.position).distance_to(g.ground(g.warning.position))<=g.RADIUS[g.attack]
		var color = Color("ff835d") if hot else AQUA
		slab(28,77,280,38,DARK)
		label(28,103,("拍地重击" if g.attack==0 else "右脚踩踏")+("    闪避   " if hot else "    圈外   ")+"%.2f"%t+" s",17,color,280)
		slab(28,115,5+275*t/g.CONTACT[g.attack],3,color)
	slab(28,25,207,40,DARK)
	label(28,52,("巴洛克视角" if g.second_person else "飞侠视角")+"   /   TAB",16,AQUA,207)
	slab(32,609,306,82,DARK)
	label(54,640,"飞 侠",20,GOLD)
	label(189,640,str(g.life)+" / 100  HP",16,PAPER,128)
	slab(52,652,262,10,Color("243747"))
	slab(52,652,5+257*g.life/100.,10,AQUA)
	slab(52,670,5+257*clampf(1-g.dash_cd/g.DASH_CD,0,1),4,GOLD)
	for k in 4:
		var x=846+101*k
		var c=COLORS[k]
		slab(x,603,96,87,DARK)
		slab(x,603,96,4,c)
		icon(Vector2(x+49,635),k,c)
		if g.cd[k]>0:
			slab(x,608,96,51,Color("090921c9"))
			label(x,644,"%.1f"%g.cd[k],22,PAPER,96)
		label(x,678,["Q 疾风","E 飞镖","R 三爆","T 天轮"][k],17,c,96)
	if g.buff>0:
		slab(36,568,164,33,DARK)
		label(54,592,"疾风   %.1f s"%g.buff,18,AQUA)
	if g.cast==3 and not g.skills[3].released:
		slab(526,583,228,6,DARK)
		slab(526,583,5+223*g.cast_time/g.FX.WINDUP[3],6,COLORS[3])
	slab(926,25,325,40,DARK)
	label(926,52,"J  连射     SHIFT  闪避     ESC  暂停",16,PAPER,325)
	if g.hurt>0:
		draw_rect(Rect2(0,0,1280,720),Color(1,.06,.1,g.hurt*.49))
	if g.state>=2:
		draw_rect(Rect2(0,0,1280,720),Color("05071999"))
		slab(329,258,622,192,DARK)
		label(0,341,["斩 杀 成 功","挑 战 失 败","暂 停"][g.state-2],46,GOLD,1280)
		label(0,407,"ENTER    返回开场      /      ESC    退出" if g.state!=4 else "ESC    继续战斗      /      F2    切换画质",20,PAPER,1280)
