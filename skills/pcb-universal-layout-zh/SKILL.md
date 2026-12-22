---
name: pcb-universal-layout-zh
description: KiCad 原理图和 PCB 设计、改板、评审与排错。适用于 KiCad、嘉立创EDA专业版和 tscircuit。
---

# PCB 设计

1. **定方案。** 核对供电、接口、引脚表、板框、孔距和实物封装。新板先给功能分区图和按毫米比例绘制的布局草图，确认后再画；改板先备份并记录基线，纯评审不改文件。
2. **先原理图，后 PCB。** 用原生功能框或层级页，导出逐页核对。器件料号、模块线序、电平及耐压以手册和实物资料为准，不凭网络名推断。缺资料就标未知，影响接线或封装时先补证据。
3. **先试布，再减信号孔。** 先保护关键电源、晶振、差分和回流，按焊盘顺序规划普通信号束。按[候选试布流程](references/layout-playbook.md)比较真实布线，先过连通、DRC、图板一致性和回流门槛，再比信号孔、线长和折弯。保护必要的回流、载流、散热与扇出孔。
4. **验收。** ERC；重新铺铜后跑 DRC 和图板一致性。检查未连接、警告、排除项及忽略规则，确认检查确实跑过。另算外部电源保护的最坏情况裕量，核对插拔、按压和双面装配净空。生产交付才核 Gerber、钻孔、BOM 和贴片坐标。理论设计、KiCad 检查、板厂 DFM、实测分开报告。

有完整仓库时用 `tools/project_review.py`。只装技能时用 `kicad-cli sch erc --severity-all` 和 `kicad-cli pcb drc --severity-all --schematic-parity`。MCP 先看 `ok` 和 `parity_checked`，再看计数。

四项验收时，官方 PrimePCB 任务用 `tools/primepcb.py`。自有工程用 `tools/project_review.py --acceptance plan.json` 加工程和输出路径。分别报告制造、电气仿真、装配与回流，记录受测板摘要。按失败证据修复后重跑，缺测标为 BLOCKED。只安装技能时也要列出未验证项。

**按需读：** [分区和布局](references/layout-playbook.md) · [专项规则](references/domain-rules.md) · [踩坑与 FieldLog-06](references/lessons-learned.md)。新经验先写入工程的 `lessons-pending.md`，确认后再纳入技能。固件、外壳、报告分别用 `mcu-firmware`、`pcb-enclosure-blender`、`hw-design-report`。
