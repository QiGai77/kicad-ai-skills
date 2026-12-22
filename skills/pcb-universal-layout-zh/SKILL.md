---
name: pcb-universal-layout-zh
description: KiCad 原理图和 PCB 设计、改板、评审与排错。适用于 KiCad、嘉立创EDA专业版和 tscircuit。
---

# PCB 设计

## 设计流程

1. **确定边界**　核对供电、接口、引脚、板框、孔距和封装。新板先给出功能分区与标注尺寸的布局草图，确认后再画。改板先备份并记录基线，评审时保留原文件。
2. **画原理图**　用原生图形框或层级页组织电路，导出后逐页检查。按手册核实料号、引脚顺序、电平与耐压。缺失的信息标为未知，涉及接线或封装时先查清。
3. **比较布局**　优先安排电源、晶振、差分对和回流路径。普通信号按焊盘顺序成束布线。在副本上试布，先检查连通性、DRC、图板一致性和回流，再比较信号过孔、线长和折弯。保留回流、载流、散热和扇出所需的过孔。
4. **复核交付**　运行 ERC，重新铺铜后执行 DRC 和图板一致性检查。核对未连接、警告、排除项和忽略规则。计算最坏工况下的电源保护裕量，检查插拔、按压与双面装配净空。投产前另核 Gerber、钻孔、BOM 和贴片坐标。

分别报告设计推算、KiCad 检查、板厂 DFM 和实测结果。

## 运行检查

- **完整仓库**　使用 `tools/project_review.py` 在工程副本上复核。
- **单独安装**　运行 `kicad-cli sch erc --severity-all` 和 `kicad-cli pcb drc --severity-all --schematic-parity`，分别传入原理图和板文件。
- **MCP**　先确认 `ok`，DRC 还要核对 `parity_checked`，再读取统计结果。

## 按阶段查阅

- [原理图](references/schematic.md) · 分区框、标注、逐页检查
- [布局](references/layout.md) · 叠层、机械约束、候选试布
- [布线](references/routing.md) · 关键网络、铺铜、丝印
- [专项规则](references/rules.md) · 电源、高速、射频等
- [排错记录](references/fixes.md) · ERC、DRC、FieldLog-06

新经验先写入工程的 `lessons-pending.md`，确认后再纳入技能。固件、外壳、报告分别用 `mcu-firmware`、`pcb-enclosure-blender`、`hw-design-report`。
