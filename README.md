# KiCad AI Skills & MCP Toolkit (`kicad-ai-skills`)

面向 AI Agent（Antigravity / Codex / Claude Code）的 **KiCad 通用原理图与 2/4 层 PCB 设计技能（含中文版与英文版）+ 配套 MCP 工具包**。

## 这是什么

- **`pcb-universal-layout-zh`（主版本）/ `pcb-universal-layout`（英文对照）**：原理图和 2/4 层 PCB 的设计思路与经验值。给的是默认做法，不是死规则；项目有别的考虑时可以换做法，写明理由即可。
- **`mcu-firmware`**：给画好的板子写单片机程序（STM32/ESP32/51/RP2040），从原理图整理引脚表，逐个外设点亮，附“板子不动”排查顺序。
- **`pcb-enclosure-blender`**：按 PCB 尺寸做 Blender 外壳（按需）。
- **`hw-design-report`**：课程/课题设计报告（LaTeX 优先，没有就出 .docx）。
- **踩坑记录**：`references/lessons-learned.md`，出错时才读；新经验先写到工程目录的 `lessons-pending.md`，确认后再合并。
- **`mcp/kicad-quality`**：`quality_run_erc` / `quality_run_drc` 直接调 `kicad-cli` 输出结构化结果；支持独立命令行。另有[几何包围盒预检](mcp/kicad-quality/SCHEMA.md)，需要调用方提供几何数据。

中文版是主版本，英文版跟着它改；两者不一致时以中文为准。

---

## 目录结构

```text
kicad-ai-skills/
├── README.md
├── tools/                            # 工程检查与交接
├── mcp/
│   ├── mcp_config.example.json
│   └── kicad-quality/
│       ├── server.py                 # ERC/DRC 运行 + 几何预检（Python 3.11+）
│       ├── quality_core.py
│       ├── SCHEMA.md
│       ├── requirements.txt
│       └── codex-quality.example.toml
└── skills/
    ├── pcb-universal-layout-zh/      # 主版本
    │   ├── SKILL.md
    │   └── references/ (layout-playbook.md, domain-rules.md, lessons-learned.md)
    ├── pcb-universal-layout/         # 英文对照
    │   ├── SKILL.md
    │   └── references/ (layout-playbook.md, domain-rules.md, lessons-learned.md)
    ├── mcu-firmware/SKILL.md
    ├── pcb-enclosure-blender/SKILL.md
    └── hw-design-report/SKILL.md
```

---

## 快速安装

### 1. 安装技能

先进入仓库根目录。以下命令把全部技能复制到当前用户的 `.agents/skills`，覆盖同名文件。若本地改过，请先备份。只需中文版时可单独复制 `skills/pcb-universal-layout-zh` 整个目录，保留 `references/`。其他客户端按其技能搜索路径调整目标目录。

```powershell
# Windows PowerShell
$dest = Join-Path $HOME ".agents/skills"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Path ".\skills\*" -Destination $dest -Recurse -Force
```

```bash
# macOS / Linux
mkdir -p "$HOME/.agents/skills"
cp -R ./skills/* "$HOME/.agents/skills/"
```

从零画板时，先展示原理图分区和按尺寸绘制的 PCB 布局草图。用户确认后，把功能框和标题画进原生原理图，再导出逐页检查。[中文画法参考](skills/pcb-universal-layout-zh/references/layout-playbook.md)附带可编辑的 KiCad 分区示例。

### 2. 直接运行检查

需要 Python 3.11+ 和支持 JSON 报告与原理图一致性检查的 [KiCad CLI](https://docs.kicad.org/10.0/en/cli/cli.html)。以下命令无需安装 MCP。把 `./project` 换成工程目录，把文件名换成相对该目录的路径。若找不到 `kicad-cli`，可追加 `--cli "可执行文件完整路径"` 或设置 `KICAD_CLI`。

```bash
python mcp/kicad-quality/server.py --root ./project --erc board.kicad_sch
python mcp/kicad-quality/server.py --root ./project --drc board.kicad_pcb
```

检查前保存工程并更新铺铜。DRC 同时检查同目录同名的根原理图。工具不传 `--save-board`，KiCad 运行时可能更新本地状态文件 `.kicad_prl`。需要原目录完全不变时请在工程副本上运行。

| ERC / DRC 退出码 | JSON 结果 | 含义 |
| --- | --- | --- |
| 0 | `ok=true`，`clean=true` | 已完成，报告中没有条目 |
| 1 | `ok=true`，`clean=false` | 已完成，有错误、警告、排除项、未连接或图板差异 |
| 2 | `ok=false`，`clean=false` | 检查未完成或结果无法确认，查看 `error` 和可用的诊断输出 |

- DRC 应先看 `parity_checked`。仅有空的 `schematic_parity` 列表无法证明执行过一致性检查。若缺少原理图或 KiCad 向标准错误流写入诊断信息，工具保守地标为未确认，能解析的部分计数仍会返回。
- `errors` 只统计未排除的错误。各组 `count` 和 `by_severity` 保留原始统计，`excluded` 单列排除数。若 KiCad 提供了忽略规则，可在 `ignored_checks` 查看。样例最多 50 条。
- 几何预检另用 `--audit manifest.json`，沿用退出码 0（预检通过）和 2（阻断）。所有检查都不能替代工程目检与生产审核。

### 3. 配置 MCP（可选）

```bash
python -m pip install -r mcp/kicad-quality/requirements.txt
```

将 [JSON 示例](mcp/mcp_config.example.json) 中的 `kicad-quality` 或 [Codex TOML 示例](mcp/kicad-quality/codex-quality.example.toml) 合并到客户端配置。把占位符换成绝对路径，使用安装了依赖的 Python 解释器。JSON 中另一个 `kicad` 服务需要独立安装的 Node.js 项目，仅使用质量检查时可省略。连接后运行 `quality_doctor` 核对工程根目录和 CLI 版本。

## 从原理图到工程复核

使用 KiCad 10、Python 3.11+，在仓库根目录执行。先准备只含当前项目的独立文件夹，同名的工程、根原理图和 PCB 放在同一层。输出选择项目外尚不存在的目录。程序复制整个工程目录，保留源文件，输出目录可能含私有库和项目资料，分享前先检查。

```bash
python -m pip install -r tools/requirements.txt
python tools/project_review.py ./board/board.kicad_pro ./review --ref U1
```

- **原理图**。在 `sheet/` 中逐页看 PDF 和 PNG，查看 `review.json` 中的疑似文字遮挡。可用 `--frames sections.json` 向副本的根页插入有标题的虚线图形框，插入前后对比 XML 网表中的引脚、网络和类型。每项为 `["区名", 左, 上, 右, 下]`，单位 mm，按自己的图纸确定边界。仅做这一步可执行 `python tools/sheet_review.py ./board/board.kicad_sch ./sheet-review`。
- **布局**。用 `--ref` 指定主控，比较四种相对朝向下双焊盘网络的平面连线总长与严格交叉数。只估算飞线，不旋转实板。要减孔，请在副本上用相同范围和规则做[候选试布](skills/pcb-universal-layout-zh/references/layout-playbook.md)，先验连通、规则和回流，再比信号孔、线长和折弯。回流、功率和散热孔单列。
- **布线**。默认只分析。确认网络允许改动后，按实际网络名逐条追加 `--try-net /PA10`。在 `routes/` 副本上进行局部 A* 搜索，优先减少拐点并限制长度。每个方案都重新铺铜并检查 DRC 与一致性，若产生新诊断则撤回。检查标识包括类型、严重性、描述、排除状态和对象 UUID。最终需人工复核改线、铺铜、回流和信号完整性。
- **交接**。固件读取 `sheet/pinmap.csv` 并检查引脚复用。外壳使用 `board.step` 裸板定位，另行核实器件高度。报告使用 `bom.csv`、`F.svg`、`B.svg`、原始规则报告和 `review.md`。B 面按俯视图显示。检查无发现返回 0，有发现返回 1，运行失败返回 2。输出不提供生产放行结论。

### PrimePCB 四项验收

[运行说明与测量文件示例](tools/PRIMEPCB.md) · [上游仓库](https://github.com/evolvent-ai/PrimePCB)

- 官方任务用 `tools/primepcb.py` 运行对应的 Docker 验证器，或导入已有的完整报告，按 Builds、Works、Fits、Craft 汇总。
- 自有工程用 `tools/project_review.py` 加 `--acceptance plan.json` 检查外部仿真、装配和回流测量。缺少证据会阻止通过。默认复核仍可单独运行。

### 工具边界

- PDF 文字检查使用可提取的词框，交叠达到较小词框面积的 35% 时提示。完全相同的重复词框单列计数。只检查新分区框与根页文字的交叉，不会自动识别全部导线、符号图形与已有边框。标题和框由脚本插入，元件位置不自动调整。
- 自动试线只适用于明确选择的普通双焊盘信号。同层、同宽、无分支、无过孔、无圆弧、未锁定且两端在焊盘中心附近的短链才会参与。禁止用于电源、时钟、差分、等长或特殊阻抗网络。搜索沿既有锚点扩展水平、垂直和 45° 连接，可调整不超过 0.25 mm 的端部短线。每网最多 100 个路径点、1500 次队列弹出和 8 个候选。不能代替整板自动布线或多网协商。
- 参考了 [kicad-happy 的证据记录方法](https://github.com/aklofas/kicad-happy/blob/6b9767e19979cdef91631573753b1547efdbeab9/skills/kicad/SKILL.md)，工具在本仓库独立实现。

布局与布线实践参考（未引入外部代码或依赖）：[KiCadRoutingTools](https://github.com/drandyhaas/KiCadRoutingTools/tree/main/.claude/skills)的候选试布和分项排名；[kicad-pcb-workflow](https://github.com/hminhphi/kicad-pcb-workflow/tree/main/skills)的通道顺序与局部重布；[pcb-layout-design](https://github.com/zhbi98/pcb-layout-design/blob/main/SKILL.md)的整束约束；[KiCad PCB Designer](https://github.com/Novin3dp/claude-KiCad-pcb-designer-skill)的扇出保护；[pcb-place](https://github.com/mccartyp/pcb-place)、[kicad-clean-pcb](https://github.com/haohao-0725/PCB_Layout_with_AGENT_in_KiCAD)、[studio-edul](https://github.com/studio-edul/pcb-layout-skill)的机械/布局预检，以及 [power-pcb-design](https://github.com/ChengminLi/AI-PCB-layout)和[嘉立创工作流](https://github.com/zhoushoujianwork/easyeda-agent)的关键回路与回流优先级。
