---
name: hw-design-report
description: 硬件项目完成后写课程/课题设计报告（LaTeX 优先，没有 LaTeX 环境时用 python-docx 出 .docx）。在用户要交实验报告、课设报告、项目总结文档时使用。Write a course or project design report for a finished hardware board.
---

# 硬件设计报告

## 报告结构

优先采用学校或老师的模板，确认字数和必写章节。没有模板时，按以下顺序组织内容。

| 章节 | 内容 |
| --- | --- |
| 设计目标 | 需求、技术指标与系统框图 |
| 硬件方案 | 器件选型依据、BOM 与各模块原理图 |
| PCB 设计 | 叠层、器件布局与关键网络布线 |
| 验证与改进 | ERC、DRC、二维图纸、三维渲染、实物照片及待改进项 |

## 图表与排版

- 优先读取 `bom_lcsc.csv`。缺失时从 KiCad 导出 BOM，标注尚未核实的料号。
- 用 `kicad-cli sch export pdf` 或 `kicad-cli sch export svg` 导出原理图，用 `kicad-cli pcb render` 渲染板图。检查数据取自实际运行结果。
- 有 LaTeX 环境时编写 `report.tex` 并编译为 `report.pdf`，中文使用 ctex。否则用 `python-docx` 生成 `report.docx`。图表逐一编号并在正文引用。

## 证据与交付

- 对齐工程版本与文件哈希。优先复用 `review.json`、`erc.json`、`drc.json` 和导出的原生图纸。变更后重新导出，保留修改前后结果和未解决项。
- 把实测、仿真、手册典型值和设计目标分栏。软件编译、硬件点亮、机械试装分别列证据。没有仪器记录或实物照片时保留待测项。
- 表中分列错误、警告、排除项、未连接和一致性差异，注明未运行的检查。附上复现命令和工具版本。输出后逐页检查中文字体、公式、裁切和表格跨页。
