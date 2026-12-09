---
name: pcb-enclosure-blender
description: 按 KiCad PCB 的尺寸和开孔，用 Blender 4.5 做配套外壳（.blend + .stl + 渲染图）。在用户要给已画好的板子做外壳、底座、顶盖或 3D 打印件时使用。Make a Blender enclosure that fits a finished KiCad board.
---

# PCB 配套外壳（Blender）

1. **先拿真实尺寸**：从 `.kicad_pcb` 读板框、安装孔、接口（USB-C、排针、开关、屏幕、LED）的坐标和高度，或用 `kicad-cli pcb export step` 导出 STEP 作参考。不要凭截图估。
2. **问清用途**：3D 打印还是展示渲染？打印的话问材料（PLA/PETG）、喷嘴和是否要卡扣/螺丝柱。
3. **建模建议**：壁厚 1.6–2.4 mm；板子四周留 0.3–0.5 mm 间隙；接口开孔比实际外形每边大 0.3 mm 左右；螺丝柱对准 PCB 安装孔，M2/M3 热熔铜螺母按商家尺寸留孔；按键用柱子顶到轻触开关，LED 处留导光孔。
4. **交付**：`.blend`、每个零件单独的 `.stl`、一张 Cycles 渲染图；把关键尺寸和 PCB 对应坐标写在说明里，方便用户核对。
