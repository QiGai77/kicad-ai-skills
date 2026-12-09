# KiCad AI Skills & MCP Toolkit (`kicad-ai-skills`)

面向 AI Agent（Antigravity / Codex / Claude Code）的 **KiCad 通用原理图与 2/4 层 PCB 设计技能（含中文版与英文版）+ 配套 MCP 工具包**。

## 这是什么

- **`pcb-universal-layout-zh`（主版本）/ `pcb-universal-layout`（英文对照）**：原理图和 2/4 层 PCB 的设计思路与经验值。给的是默认做法，不是死规则；项目有别的考虑时可以换做法，写明理由即可。
- **`mcu-firmware`**：给画好的板子写单片机程序（STM32/ESP32/51/RP2040），从原理图整理引脚表，逐个外设点亮，附“板子不动”排查顺序。
- **`pcb-enclosure-blender`**：按 PCB 尺寸做 Blender 外壳（按需）。
- **`hw-design-report`**：课程/课题设计报告（LaTeX 优先，没有就出 .docx）。
- **踩坑记录**：`references/lessons-learned.md`，出错时才读；新经验先写到工程目录的 `lessons-pending.md`，确认后再合并。
- **`mcp/kicad-quality`**：`quality_run_erc` / `quality_run_drc` 直接调 `kicad-cli` 输出结构化结果；另有一个只读的几何包围盒预检原型（还没有原生几何提取，见 `SCHEMA.md`）。

中文版是主版本，英文版跟着它改；两者不一致时以中文为准。

---

## 目录结构

```text
kicad-ai-skills/
├── README.md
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

### 1. 安装 Skill（按需选择中文版或英文版，或全部安装）

```powershell
# Windows (Antigravity / Codex)
Copy-Item .\skills\* "$env:USERPROFILE\.agents\skills\" -Recurse -Force
```

```bash
# macOS / Linux
cp -r ./skills/* ~/.agents/skills/
```

### 2. 配置 MCP (`kicad-quality` + `kicad`)
1. 安装 `kicad-quality` 依赖（需要 Python 3.11+）：
   ```bash
   pip install -r mcp/kicad-quality/requirements.txt
   ```
2. 参考 [`mcp/mcp_config.example.json`](mcp/mcp_config.example.json)，将配置合并到你的 `mcp_config.json`（Codex 用户参考 `codex-quality.example.toml`），并将 `<PATH_TO_...>` 替换为本机 `kicad-cli.exe`、`python.exe` 与工程目录路径。
