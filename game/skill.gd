extends "res://field.gd"
## Each skill owns an independent V1 effect. Cast / flight / impact have
## separate clocks so the contact frame follows the actual moving target.
const RELEASE = [0.,25.,37.,63.]
const WINDUP = [0.,.19,.32,.82]
const SPEED = [0.,36.,31.,27.]
const RANGE = [0.,32.,34.,36.]
const CUES = [[],["pierce"],["punch1","punch2","punch3"],["rupture"]]
const SPLASH = [0.,.35,3.9,5.4]
var kind: int
var frame = 0.
var elapsed = 0.
var travel = 0.
var impact_time = -1.
var count = 0
var active = false
var direct = false
var released = false

func start(game):
    active = true
    visible = true
    elapsed = 0.
    travel = 0.
    impact_time = -1.
    count = 0
    direct = false
    released = false
    frame = [14.,8.,16.,13.][kind]
    if kind==0: game.sound("wind")
    if kind==3: game.sound("charge",1.82)

func step(dt: float,game):
    if not active: return
    elapsed += dt
    if not released:
        position = game.hero.position
        rotation.y = game.aim_angle()
    if kind==0:
        frame = 14+elapsed*37
        active = game.buff>0
    elif not released:
        frame = lerpf([0.,8.,16.,13.][kind],RELEASE[kind],minf(1,elapsed/WINDUP[kind]))
        if elapsed>=WINDUP[kind]:
            released = true
            game.sound(["","cut","split","launch"][kind])
    if released:
        if impact_time<0:
            fly(dt,game)
        else:
            impact_time += dt
        if impact_time>=0:
            # A direct R hit attaches the three discharges to the armor.
            if direct and kind==2:
                target = to_local(game.weak_point(position))
            frame = CONTACTS[kind][0]+impact_time*30
            if count<CONTACTS[kind].size() and frame+.0001>=CONTACTS[kind][count]:
                var at = to_global(target)
                game.sound(CUES[kind][count])
                if game.ground(at).distance_to(game.boss.position)<=game.BODY+SPLASH[kind]:
                    game.deal_damage(kind,at)
                count += 1
            active = frame<CONTACTS[kind].back()+[0,31,26,48][kind]
    visible = active

func fly(dt: float,game):
    travel += SPEED[kind]*dt
    var point: Vector3 = game.weak_point(position)
    var length_to_armor = position.distance_to(point)
    var distance = minf(length_to_armor,RANGE[kind])
    if length_to_armor>RANGE[kind]:
        point = position.move_toward(point,distance)
        point.y = .95
    target = to_local(point)
    var u = clampf(travel/maxf(.1,distance),0,1)
    frame = lerpf(RELEASE[kind],CONTACTS[kind][0],u)
    if u>=1:
        direct = length_to_armor<=RANGE[kind]
        if kind==1 and not direct:
            active = false
        else:
            impact_time = 0.
