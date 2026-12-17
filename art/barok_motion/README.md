# 巴洛克 V3 · 动作预览

[观看视频](BarokMotion.mp4)　[Windows x64](../../dist/BarokMotion-Windows.zip)　[Linux x64](../../dist/BarokMotion-Linux.zip)

解压对应系统的压缩包，运行 BarokMotion。默认按待机、走近、双掌重击的顺序循环。玩家是固定的比例参照，巴洛克翼尖与玩家帽尖的静态高度比约为 7.87∶1。场景用于动作评审，伤害结算和战斗 AI 由正式游戏处理。

| 控制 | 功能 |
| --- | --- |
| 1 / 2 / 3 / 4 | 连播 / 待机 / 行走 / 拍地重击 |
| 空格 / S | 暂停或继续 / 切换半速 |
| 左右方向键 | 每次前后移动一帧 |
| 鼠标左键拖动 / 滚轮 / R | 环绕查看 / 缩放 / 复位镜头 |
| Esc | 退出 |

## 资产与时序

- Blender 4.3 打开 BarokMotion.blend，选中 Barok 骨架，在「摄影表 → 动作编辑器」选择动作。文件默认选中 GroundSlam，时间轴的 Impact 标记位于第 48 帧。帧率为 30 fps。
- review/Barok.glb 内嵌骨骼、蒙皮、材质和三段动画。Idle 循环 4.8 秒。Walk 每周期 1.6 秒、两步，预览脚本每周期向前移动 4.05 米。GroundSlam 持续 3.6 秒，第 1.6 秒触地。
- 用 Godot 4.7 打开 review/project.godot，按 F5 查看整套效果。review/motion.gd 同步驱动脚步、地裂、碎石、镜头和音效。冲击半径设为 10 米。视频和预览程序包含这些场景效果。
- rig.py 读取仓库中 barok_reactor/Barok.blend，通过 Blender 4.3 后台运行可重建骨骼、动画和 GLB。重建会覆盖同名模型文件。

字体来自 Noto Sans CJK SC，授权见仓库根目录 Font-license.txt。
