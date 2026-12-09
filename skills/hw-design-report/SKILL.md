---
name: hw-design-report
description: 硬件项目完成后写课程/课题设计报告（LaTeX 优先，没有 LaTeX 环境时用 python-docx 出 .docx）。在用户要交实验报告、课设报告、项目总结文档时使用。Write a course or project design report for a finished hardware board.
---

# 硬件设计报告

1. **先问格式**：学校或老师有没有模板、字数、必须有的章节？有模板就照模板来。
2. **默认结构**（没有模板时）：设计目标与指标 → 系统方案与框图 → 器件选型与 BOM（附选型理由）→ 原理图分模块分析 → PCB 叠层、布局与布线思路 → ERC/DRC 结果 → 2D/3D 渲染与实物照片 → 问题与改进。
3. **素材都从工程里取**：BOM 用 `bom_lcsc.csv`，原理图和 PCB 图用 `kicad-cli sch export pdf/svg`、`kicad-cli pcb render` 导出，ERC/DRC 结果用工具实际输出，别手写数字。
4. **输出**：有 LaTeX 就写 `report.tex` 并编译出 `report.pdf`（中文用 ctex）；没有就用 `python-docx` 生成 `report.docx`。图表都要编号并在正文里引用。
