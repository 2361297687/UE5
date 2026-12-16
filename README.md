# 暗影裂谷 · RIFT

在水晶深窟中挑战巴洛克。玩家自动朝向首领，红色扇形显示下一次挥击的范围。首领残血后追击加速。

![开场](screenshots/title.png)

## 下载游玩

- [Windows x64](https://github.com/2361297687/UE5/raw/refs/heads/main/dist/Rift-Windows-x64.zip) 解压后双击 Rift.exe。
- [Linux x64](https://github.com/2361297687/UE5/raw/refs/heads/main/dist/Rift-Linux-x64.zip) 解压后运行 ./Rift.x86_64。如果解压工具丢失执行权限，先运行 `chmod +x Rift.x86_64`。

Enter 开战，Esc 暂停或继续。胜负结算时按 Enter 回到开场，Esc 退出。

| 按键 | 动作 | 效果 |
| --- | --- | --- |
| WASD | 移动 | 按屏幕方向移动 |
| 空格 | 跳跃 | 跳至足够高度可跃过横扫 |
| Shift + 方向 | 闪避 | 0.18 秒无敌，冷却 0.85 秒，金条显示恢复进度 |
| 左键或 J | 连射 | 按住自动投掷，每发 19 |
| Q | 疾影 | 6 秒内移速提升 50%，连射间隔减半，冷却 12 秒 |
| E | 飞刃 | 100 伤害，冷却 2.4 秒 |
| R | 三叠 | 双轨汇聚后连续引爆三次，每次 70，冷却 5.5 秒 |
| T | 天轮 | 蓄力 0.72 秒，命中或到达射程末端时造成 360 范围伤害，冷却 9 秒 |

![扇形预警和天轮蓄力](screenshots/battle.png)

## 开发

用 Godot 4.7.2 打开 game/project.godot，按 F5。安装相同版本导出模板后可从仓库根目录运行以下命令。导出预设把资源嵌入可执行文件。

```sh
godot --headless --path game --import
godot --headless --path game --fixed-fps 60 --script ../tests/combat.gd
godot --headless --path game --fixed-fps 60 --script ../tests/defense.gd
godot --headless --path game --export-release Windows
godot --headless --path game --export-release Linux
```

art 内包含可编辑的 Blender 4.3.2 模型、用户提供的技能动图和生成脚本。运行 `blender -b -P art/model.py` 会重建并覆盖三个 blend 和对应的 GLB。手工修改模型后可直接从 Blender 导出，保留各部件名称和原点。运行 `python art/effects.py` 和 `python art/audio.py` 可重新生成序列帧及合成音效，依赖 Pillow、NumPy。

引擎与 Noto Sans CJK 字体子集的许可见 Godot-license.txt 和 Font-license.txt。

## 角色与环境材质

本版重新制作了影刃、巴洛克和洞穴。Blender 导出时将局部遮蔽写入顶点颜色。Godot 根据材质名称前缀选择表面贴图，用物体局部坐标做三平面投射，让纹理跟随各个活动部件。运行时的光照、粗糙度和凹凸细节以 Godot 中的效果为准。

- 安装 NumPy、SciPy、Pillow 后运行 `python art/surfaces.py` 可以重新生成六张无缝材质贴图。RG 通道存储法线 XY，B 通道调制颜色，A 通道控制粗糙度。贴图应保留为线性数据并生成多级渐远纹理。
- 玩家面部和颈部的拓扑来自 MakeHuman 的 [hm08 基础网格](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj)，采用 CC0 授权，原始版权声明见 art/hm08.obj 文件头。
- 除原有的游戏操作外，蓄力、投射和爆炸会照亮附近的角色和地面。画面使用实时方向光阴影，性能取决于显卡与分辨率。
