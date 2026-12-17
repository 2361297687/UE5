# 暗影裂谷 · 熔炉之主

飞侠使用 3D 技能特效升级版 V1，在水晶洞窟挑战巴洛克 V3 熔炉装甲版。飞侠直立约 1.75 米，巴洛克翼尖约 13.78 米。巴洛克有 6,000 点生命，低于 40% 时追击加速。

## 直接游玩

- [Windows x64](https://github.com/2361297687/UE5/raw/refs/heads/main/dist/Rift-Windows-x64.zip) 解压后双击 `Rift.exe`。
- [Linux x64](https://github.com/2361297687/UE5/raw/refs/heads/main/dist/Rift-Linux-x64.zip) 解压后运行 `./Rift.x86_64`。如果解压工具丢失执行权限，先运行 `chmod +x Rift.x86_64`。

资源已嵌入可执行文件。按 Enter 开战，Esc 暂停或继续。结算画面按 Enter 返回开场，按 Esc 退出。

## 视角和操作

默认第二人称从巴洛克眼前看向飞侠。你始终控制飞侠，攻击自动锁定巴洛克。按 Tab 切换到飞侠背后，方便观察巴洛克全身和技能命中位置。滚轮调整取景，F2 切换流畅模式，降低 3D 分辨率并关闭实时方向光阴影和多重采样。

| 按键 | 动作 |
| --- | --- |
| WASD | 按镜头方向移动。巴洛克视角下 W 远离、S 接近，飞侠视角下 W 接近、S 远离 |
| Ctrl + 方向 | 慢走 |
| 空格 | 跳跃，脚底高于 1.06 米时可越过地面冲击 |
| Shift + 方向 | 快速闪避，无敌 0.21 秒，冷却 0.78 秒。左下金条显示恢复进度 |
| 左键或 J | 按住连续投掷，每发造成 19 点伤害 |
| Q 疾风 | 6 秒内移速提高 50%，普攻间隔减半，冷却 12 秒 |
| E 飞镖 | 中型飞镖命中造成 100 点伤害，冷却 2.4 秒 |
| R 三爆 | 双轨光束汇聚，间隔 0.4 秒引爆三次，每次 70 点伤害，冷却 5.5 秒 |
| T 天轮 | 蓄力 0.82 秒后掷出巨型手里剑，命中或抵达 36 米射程末端时爆炸，范围伤害 360 点，冷却 9 秒 |

## 战斗提示

- 青色边界内可自由移动。飞侠活动半径为 32 米，巴洛克追击半径为 25 米。两者以场地中心为基准。
- 巴洛克交替使用双掌拍地和右脚踩踏。红圈显示拍地范围，半径 10 米，前摇 1.6 秒，伤害 22。橙圈显示踩踏范围，半径 6.85 米，前摇 0.9 秒，伤害 14。
- 攻击开始时锁定圆心。亮环扩至边缘时判定伤害，可提前跑出范围，或贴近落点时机闪避、跳跃。
- 受击僵直 0.13 秒，并短距离后退。被打断且尚未出手的 E、R、T 立即返还冷却，已发射的技能继续飞行。

## 工程

用 Godot 4.7.2 打开 `game/project.godot`，等待首次导入完成后按 F5。飞侠、手里剑和巴洛克的材质存放在 GLB 内，首次导入会自动解出表面贴图。飞侠使用十段动作，巴洛克保留动作预览第一版的待机、行走、拍地，另加 Blender 烘焙的 Stomp 踩踏。30 fps 下拍地在第 48 帧接触地面，踩踏在第 27 帧触地。

在仓库根目录运行以下命令检查战斗和导出。导出需要相同版本的 Godot 模板。

```sh
godot --headless --path game --import
godot --headless --path game --script ../tests/combat.gd
godot --headless --path game --script ../tests/defense.gd
godot --headless --path game --export-release Windows
godot --headless --path game --export-release Linux
```

仅下载当前版本源码时可用 `git clone --depth 1 https://github.com/2361297687/UE5.git` 跳过以往的大文件历史。引擎和字体许可分别见 Godot-license.txt 和 Font-license.txt。
