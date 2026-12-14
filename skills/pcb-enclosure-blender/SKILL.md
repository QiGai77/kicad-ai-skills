---
name: pcb-enclosure-blender
description: 按 KiCad PCB 的尺寸和开孔，用 Blender 4.5 做配套外壳（.blend + .stl + 渲染图）。在用户要给已画好的板子做外壳、底座、顶盖或 3D 打印件时使用。Make a Blender enclosure that fits a finished KiCad board.
---

# PCB 配套外壳（Blender）

1. **先拿真实尺寸**：从 `.kicad_pcb` 读板框、安装孔、接口（USB-C、排针、开关、屏幕、LED）的坐标，按器件图纸或装配模型核对高度，或用 `kicad-cli pcb export step` 导出 STEP 作参考。不要凭截图估。
2. **问清用途**：3D 打印还是展示渲染？打印的话问材料（PLA/PETG）、喷嘴和是否要卡扣/螺丝柱。
3. **建模建议**：壁厚 1.6–2.4 mm；板子四周留 0.3–0.5 mm 间隙；接口开孔比实际外形每边大 0.3 mm 左右；螺丝柱对准 PCB 安装孔，M2/M3 热熔铜螺母按商家尺寸留孔；按键用柱子顶到轻触开关，LED 处留导光孔。
4. **交付**：`.blend`、每个零件单独的 `.stl`、一张 Cycles 渲染图；把关键尺寸和 PCB 对应坐标写在说明里，方便用户核对。

## 机械复核

- 先标出板正面、原点、X/Y 方向、板厚和单位。用两个不重合的孔或连接器中心核对旋转与镜像。导入后实测一段已知距离，排除 mm 与 m 换算错误。
- `project_review.py` 的 `board.step` 只有裸板。使用支持 STEP 的 CAD 工具转换后导入 Blender，按手册或完整装配模型补齐上下表面包络。缺模型时列出缺件和高度假设。
- 对照检查插头插拔、跳帽操作、调试排针、按键行程、背面焊脚、螺柱与顶盖的间隙。记录最小间隙、位置和依据。导出后复测 STL 尺寸、法线和封闭性。区分屏幕检查、试装与实物验证。
