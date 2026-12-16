extends Control

var font = preload("res://rift.otf")
var g
const PAPER = Color("fff5dd")
const AQUA = Color("74faff")
const DARK = Color("090c20ed")
const GOLD = Color("ffd691")
const ROSE = Color("ff6379")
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

func _draw():
	if g==null:return
	if g.state==0:
		slab(358,43,564,99,DARK)
		label(0,76,"R I F T    /    01      •      水 晶 深 窟",16,AQUA,1280)
		label(0,121,"暗 影 裂 谷",36,PAPER,1280)
		slab(208,549,864,116,DARK)
		label(0,589,"WASD   移动       SPACE   跳跃       SHIFT + 方向   闪避       鼠标左键 / J   连射",19,PAPER,1280)
		label(0,635,"按  ENTER  开战     /     自动锁定目标",22,GOLD,1280)
		return
	slab(368,18,544,63,DARK)
	label(0,45,"裂 窟 领 主     /     巴 洛 克",19,GOLD,1280)
	slab(388,56,504,10,Color("522138"))
	slab(388,56,5+499*g.hp/1800.0,10,ROSE)
	label(0,98,str(max(0,g.hp))+"  /  1800",14,PAPER,1280)
	slab(34,611,302,79,DARK)
	label(55,640,"影刃    /    "+str(max(0,g.life))+" HP",19)
	slab(53,652,260,10,Color("313049"))
	slab(53,652,5+255*g.life/100.0,10,AQUA)
	slab(53,670,5+255*clampf(1-g.dash_cd/.85,0,1),4,GOLD)
	for k in 4:
		var x=442+101*k
		var c=COLORS[k]
		slab(x,603,96,87,DARK)
		slab(x,603,96,4,c)
		icon(Vector2(x+49,635),k,c)
		if g.cd[k]>0:
			slab(x,608,96,51,Color("090921c9"))
			label(x,644,"%.1f"%g.cd[k],22,PAPER,96)
		label(x,678,["Q 疾影","E 飞刃","R 三叠","T 天轮"][k],17,c,96)
	if g.buff>0:label(54,597,"疾影   %.1f s"%g.buff,20,AQUA)
	label(977,681,"J  连射     SHIFT  闪避     ESC  暂停",16)
	if g.hurt>0:draw_rect(Rect2(0,0,1280,720),Color(1,.06,.1,g.hurt*.6))
	if g.state>=2:
		draw_rect(Rect2(0,0,1280,720),Color("050719a6"))
		slab(329,258,622,192,DARK)
		label(0,341,["斩 杀 成 功","挑 战 失 败","暂 停"][g.state-2],46,GOLD,1280)
		label(0,407,"ENTER    重新挑战      /      ESC    退出" if g.state!=4 else "ESC    继续战斗",20,PAPER,1280)
