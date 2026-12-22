<h1 align="center">KiCad AI Skills</h1>

<p align="center">从原理图到实物调试，面向 Codex、Claude Code 和 Antigravity 的硬件设计指南。</p>

<p align="center">
  <a href="skills/pcb-zh/references/parts.md">电路方案</a> ·
  <a href="skills/pcb-zh/SKILL.md">中文指南</a> ·
  <a href="skills/pcb-en/SKILL.md">English</a> ·
  <a href="tools/README.md">工程复核</a> ·
  <a href="mcp/README.md">MCP 配置</a>
</p>

[![电路设计流程，从需求确认、器件选型、原理图、布局布线、工程复核到制板装配、样机验证和工程交付](assets/workflow.svg)](assets/workflow.svg)

<p align="center">
  <a href="assets/workflow.svg">查看大图</a> ·
  <a href="assets/workflow.excalidraw">下载源文件</a>后用 <a href="https://excalidraw.com/">Excalidraw</a> 打开
</p>

## 设计电路方案

说说你想做什么就可以。哪怕只有一句话，AI 也会从你的用途出发，一次问一个关键问题，帮你把电路方案定下来。

> **你**　我想做一辆能沿黑线跑的小车。
>
> **AI**　建议用红外传感器识别黑线，靠左右轮的速度差转弯。你手里已经有哪些零件？不清楚型号的话，拍张照片也行。
>
> **你**　有两台电机和一块 STM32 核心板，其他还没买。
>
> **AI**　电机标签上写的是多少伏？这会影响电池怎么选。看不清也没关系，我可以先列出供电方案，把需要核实的地方标出来。

条件明确后，AI 会给出电路框图、供电和接口方案、[器件选型单](skills/pcb-zh/references/parts.md)与成本估算。也可以只问「这块板怎么供电」或「帮我选个驱动芯片」，只做你需要的部分。

<details>
<summary><strong>有偏好时，随时补充一句</strong></summary>

| 你可以这样说 | AI 会怎么做 |
| --- | --- |
| “手焊优先，尽量用立创现货” | 优先比较易焊的封装，查不到的库存和价格标为待核实 |
| “只换电源芯片，板框和针序不动” | 核对能否直接替换，列出需要调整的外围器件 |
| “做 5 块，每块新增器件不超过 80 元” | 分列单板和整批费用，说明缺价项和预算范围 |
| “最多问三题，先不画板” | 到上限就给阶段方案，列出假设与待确认项 |
| “直接给我两个方案” | 跳过提问，比较可行方案和取舍。候选不足时说明原因 |

</details>

## 按阶段查阅

| 我想做什么 | 从这里开始 |
| --- | --- |
| 规划一块新板 | [需求与尺寸](skills/pcb-zh/references/plan.md) · [器件与封装](skills/pcb-zh/references/parts.md) · [典型电路案例](skills/pcb-zh/references/circuit-patterns.md) |
| 画图与布线 | [原理图](skills/pcb-zh/references/schematic.md) → [布局](skills/pcb-zh/references/layout.md) → [布线](skills/pcb-zh/references/routing.md) · [多网规划](skills/pcb-zh/references/routing-planner.md) |
| 检查已有工程 | [ERC、DRC 与仿真](skills/pcb-zh/references/check.md) · [排查报错](skills/pcb-zh/references/fixes.md) · [视觉验收](skills/pcb-zh/references/visual-acceptance.md) · [导出复核报告](tools/README.md) |
| 查电源、射频或高速信号的走线要求 | [专项设计规则](skills/pcb-zh/references/rules.md) |
| 准备投板或样机测试 | [制造、装配与上电](skills/pcb-zh/references/release.md) |
| 给板子写程序 | [核对引脚、烧录固件、调试外设](skills/firmware/SKILL.md) |
| 按板框和接口做外壳 | [Blender 建模与试装](skills/case/SKILL.md) |
| 写课程设计报告 | [整理图纸、BOM 和测试结果](skills/report/SKILL.md) |

> 评审时先定位到位号、网络或坐标，再给出依据和复测方法。只看过截图、只做过仿真或只跑过 DRC 时，说明尚未验证的部分。

## 工程检查怎么做

- **布局比较**：只对目标封装确实参与的网络进行多端最小生成树估算，同时报告覆盖率、跨网飞线交叉、通道负荷和庭院包络，指标无判别力时不排名。可在不改板的情况下比较平移和转角。
- **多网规划**：普通网显式约束后在多个次序中规划树形与层间路径，比较覆盖、通孔与总长，生成候选 JSON；不是对原 PCB 的自动写入。已有铜、特殊网、异形板和未确认参考平面需另行处理。
- **视觉检查**：原理图字号、边界、文字碰撞候选与 PCB 丝印焊盘覆盖、朝向、折线和短线量化；保留图纸与人工检查。
- **工程回归**：保留全项目指纹，不因 STEP 失败而丢失 ERC、DRC、图纸或 BOM；失败及未测步骤明确标记见 [实测记录](tests/engineering_validation.md)。95 分是 [独立重复评测目标](tests/README.md)，不是当前已取得的分数。

## 安装技能

> 从旧版升级时，先备份并移出原来的技能目录，再安装新版，避免客户端同时加载两套技能。已有快捷指令也要改用新名称。

只用中文画板时，把 [pcb-zh](skills/pcb-zh/) 整个文件夹复制到客户端的技能目录，保留其中的 `references/`。中英文内容有差异时，以中文版为准。

要安装[全部技能](skills/)，在仓库根目录运行对应命令。默认目标为 `~/.agents/skills/`，其他客户端请按实际路径调整。**同名文件会被覆盖，请先备份本地修改。**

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

## 可选工具

- **[工程复核](tools/README.md)** 在工程副本上检查原理图与 PCB，导出 BOM、铜层图和裸板 STEP。
- **[KiCad 质量检查](mcp/README.md)** 可从命令行运行，也可通过 [Codex](mcp/examples/codex.toml) 或 [JSON 配置](mcp/examples/mcp.json) 接入 MCP。

复制技能不会安装 KiCad 或 Python 依赖。使用工具时，再按对应说明安装。

## 维护与验证

[自动化测试与 20 个评测场景](tests/README.md)覆盖间距规则、图板一致性、源文件保护、供电预算和装配判断。评分目标为 95/100，自动测试与任务评分分开记录。
