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
