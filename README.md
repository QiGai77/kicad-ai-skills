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
├── tests/                            # 自动化测试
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

### 运行测试

```bash
python -m pip install -r mcp/kicad-quality/requirements.txt PyYAML
python -m unittest discover -s tests -v
```

测试覆盖技能元数据、MCP 标准输入输出、报告解析和几何预检。本机可用 KiCad CLI 时还会将文档中的分区示例写入临时原理图，运行 ERC、导出 SVG，并对比有无同名原理图时的 DRC 结果。未检测到 CLI 时跳过这两项。
