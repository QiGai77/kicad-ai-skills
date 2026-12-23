<h1 align="center">KiCad AI Skills</h1>
<p align="center"><strong>从一句话，到一块能审查的电路板。</strong><br>
从需求、器件选型、原理图到 PCB 布局布线与样机验证的 AI 硬件设计技能。</p>

<p align="center">
  <img src="assets/pcb-cover.svg" alt="电路板概念插画，并非制造工程" width="390">
</p>

<p align="center">
  <a href="skills/pcb-zh/SKILL.md">中文</a> ·
  <a href="skills/pcb-en/SKILL.md">English</a> ·
  <a href="tools/README.md">Tools</a> ·
  <a href="mcp/README.md">MCP</a> ·
  <a href="LICENSE">MIT License</a>
</p>

<p align="center">KiCad 10 · Codex · Claude Code · Antigravity</p>

## 你只需要告诉 AI 想做什么

> 我想做一个小小的 STM32 学习板，能接屏幕和传感器，方便自己焊接。

AI 从用途出发，默认一次问一个关键问题，帮你确定预算、尺寸、供电、接口和元件。你可以说“不知道”，也可以直接交给 AI 决策。

最终拿到的不是一句建议，而是有依据的电路方案、可编辑的 KiCad 工程、BOM 与可复查的设计记录。**原理图、布局布线和检查逐步交付，没验证过的地方明确标记。**

## 工作流程

[![电路设计流程，从需求确认、器件选型、原理图、布局布线、工程复核到制板装配、样机验证和工程交付](assets/workflow.svg)](assets/workflow.svg)

<p align="center">
  <a href="assets/workflow.svg">查看大图</a> ·
  <a href="assets/workflow.excalidraw">可编辑流程图</a>（用 <a href="https://excalidraw.com/">Excalidraw</a> 打开）
</p>

## 设计电路方案

| 阶段 | 这套技能会做什么 |
| --- | --- |
| 需求与选型 | 把用途变成电路框图，逐项核对原厂数据手册、封装、成本、供货和最坏工况。 |
| 原理图 | 分功能区画图，检查引脚映射、网络、去耦、保护和图纸可读性。 |
| 布局与布线 | 先做关键回路和信号通道，将要求写成可测约束，先试关键路径，再比较位置、旋转、拥塞、跨层与过孔。 |
| 工程复核 | 用实际 KiCad 工具运行 ERC、DRC 与图板一致性检查，保留原始报告和工程指纹。 |
| 制造、固件、外壳 | 整理 BOM、Gerber、引脚表和装配资料，规划上电与实测，不将软件检查等同于实板验证。 |

## 可以从这里开始

| 想做什么 | 查阅 |
| --- | --- |
| 新设计、选型 | [需求与尺寸](skills/pcb-zh/references/plan.md) · [选型与封装](skills/pcb-zh/references/parts.md) · [典型电路与开源案例](skills/pcb-zh/references/circuit-patterns.md) |
| 原理图、PCB | [原理图](skills/pcb-zh/references/schematic.md) · [布局](skills/pcb-zh/references/layout.md) · [布线](skills/pcb-zh/references/routing.md) · [多网规划](skills/pcb-zh/references/routing-planner.md) |
| 高速、电源、模拟与射频 | [专项规则](skills/pcb-zh/references/rules.md) · [关键路径设计方法](skills/pcb-zh/references/critical-paths.md) |
| 评审、排错 | [检查](skills/pcb-zh/references/check.md) · [排错](skills/pcb-zh/references/fixes.md) · [视觉验收](skills/pcb-zh/references/visual-acceptance.md) |
| 准备打样 | [制造、装配与上电](skills/pcb-zh/references/release.md) |
| 配套开发 | [固件](skills/firmware/SKILL.md) · [Blender 外壳](skills/case/SKILL.md) · [项目报告](skills/report/SKILL.md) |

## 安装技能

将所需的技能目录复制到 AI 客户端的技能目录，保留 `references/`。只用中文 PCB 技能时，安装 [pcb-zh](skills/pcb-zh/) 即可。

<details open>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
$dest = Join-Path $HOME ".agents/skills"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Path ".\skills\*" -Destination $dest -Recurse -Force
```

</details>

<details>
<summary><strong>macOS · Linux</strong></summary>

```bash
mkdir -p "$HOME/.agents/skills"
cp -R ./skills/* "$HOME/.agents/skills/"
```

</details>

默认目录为 `~/.agents/skills/`；按客户端实际安装位置调整。升级前备份旧版本，避免同名技能覆盖或重复加载。复制技能不会安装 KiCad 或 Python 依赖。

## 开始使用

打开 AI，直接说：

- 「我想做一块 USB-C 扩展板，给我设计电路方案。」
- 「帮我优化这块 PCB，想少打一些过孔，但不牺牲回流。」
- 「只检查这个工程，原文件不要改。」

已有工程会先记录基线。新工程会先从需求出发，而不是立即选芯片或盲目画板。

<details>
<summary><strong>可自定义的设计偏好</strong></summary>

| 你可以这样说 | AI 会怎么做 |
| --- | --- |
| “手焊优先，尽量用立创现货” | 优先比较易焊封装，查不到的库存与价格标为待核实。 |
| “只换电源芯片，板框和针序不动” | 核对替代兼容性，列出必要外围改动。 |
| “做 5 块，每块新增器件不超过 80 元” | 分列单板与整批费用，说明缺价项。 |
| “最多问三题，先不画板” | 达到上限交付阶段方案，列假设与待确认项。 |
| “直接给我两个方案” | 比较真正可行的方案和代价，不凑候选数量。 |

</details>

## 不只是提示词：工程工具

- **[工程复核](tools/README.md)**：在工程副本运行检查，导出原理图、BOM、铜层图、裸板 STEP 与分阶段报告。
- **[多器件联合布局](tools/README.md#联合布局)**：先核对针序和通道宽度，再联合比较局部平移、旋转、回路和可选的普通网试布，列出每个淘汰原因。
- **[高速板实测与复核](tests/highspeed/README.md)**：在副本上重铺铜，对照原理图和焊盘，按实际填充多边形定位参考层缺口与接续孔。附 Jetson Nano 与 Cynthion 复测数据。
- **[差分与 BGA 扇出](skills/pcb-zh/references/escape.md)**：差分对同步绕障与成对换层，完整单端球阵分层逃逸。混合封装逐球追踪到表层出口或首枚过孔。
- **[多端布局与布线规划](skills/pcb-zh/references/routing-planner.md)**：对目标相关网络和普通网显式约束，用多因素 A* 比较线长、转角、临近障碍和换层代价，冲突时限次重布；不自动修改源板。
- **[关键网复核](skills/pcb-zh/references/constraints.md)**：明确端点、拓扑、参考面及来源；提供简单差分链的实际长度、层序、换层匹配检查。
- **[视觉验收](skills/pcb-zh/references/visual-acceptance.md)**：量化字号、遮挡候选、丝印、元件朝向和异常短线，再结合人工看图。
- **[KiCad Quality MCP](mcp/README.md)**：可从命令行运行，或通过 [Codex TOML](mcp/examples/codex.toml) / [JSON](mcp/examples/mcp.json) 配置接入 AI。

## 实测和边界

| 当前证据 | 结果 |
| --- | --- |
| 软件回归 | 覆盖原生 KiCad、局部联合布局及普通网间距。复测方法见下方记录。 |
| 原生工程 | Arduino Uno Shield、STM32H7 DevEBox、PIC Programmer，实际 KiCad 10.0.8 检查并保留源工程。 |
| 电路知识 | 6 类典型电路，14 类关键路径设计知识，6 个读取原生 PCB 的固定版本案例、4 个嘉立创索引级候选。 |
| 完整工程交付 | 仍需独立工程复测、制造反馈和实板测量。 |

查看 [工程回归记录](tests/engineering_validation.md) 和 [测试说明](tests/README.md)。布线规划只是候选，DRC 零错误不等于电气正确，更不等于量产放行。

## License

[MIT](LICENSE) © QiGai77。引用的外部资料与开源案例遵循各自许可证。首页插画是概念图，不是实际电路设计或制造证明。
