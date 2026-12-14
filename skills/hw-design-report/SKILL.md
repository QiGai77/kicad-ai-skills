---
name: hw-design-report
description: 硬件项目完成后写课程/课题设计报告（LaTeX 优先，没有 LaTeX 环境时用 python-docx 出 .docx）。在用户要交实验报告、课设报告、项目总结文档时使用。Write a course or project design report for a finished hardware board.
---

# 硬件设计报告

1. **先问格式**：学校或老师有没有模板、字数、必须有的章节？有模板就照模板来。
2. **默认结构**（没有模板时）：设计目标与指标 → 系统方案与框图 → 器件选型与 BOM（附选型理由）→ 原理图分模块分析 → PCB 叠层、布局与布线思路 → ERC/DRC 结果 → 2D/3D 渲染与实物照片 → 问题与改进。
3. **素材都从工程里取**：BOM 优先用 `bom_lcsc.csv`，缺失时导出 KiCad BOM 并标记未核实料号，原理图和 PCB 图用 `kicad-cli sch export pdf/svg`、`kicad-cli pcb render` 导出，ERC/DRC 结果用工具实际输出，别手写数字。
4. **输出**：有 LaTeX 就写 `report.tex` 并编译出 `report.pdf`（中文用 ctex）；没有就用 `python-docx` 生成 `report.docx`。图表都要编号并在正文里引用。

## 证据与交付

- 对齐工程版本与文件哈希。优先复用 `review.json`、`erc.json`、`drc.json` 和导出的原生图纸。变更后重新导出，保留修改前后结果和未解决项。
- 把实测、仿真、手册典型值和设计目标分栏。软件编译、硬件点亮、机械试装分别列证据。没有仪器记录或实物照片时保留待测项。
- 表中分列错误、警告、排除项、未连接和一致性差异，注明未运行的检查。附上复现命令和工具版本。输出后逐页检查中文字体、公式、裁切和表格跨页。
