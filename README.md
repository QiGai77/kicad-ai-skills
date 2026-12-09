# KiCad AI Skills & MCP Toolkit (`kicad-ai-skills`)

一套面向 AI Agent（Antigravity / Codex / Claude Code）的 **KiCad 原理图与 2/4 层 PCB 工程化设计技能集 + 几何/哈希预检 MCP 工具包**。

## 核心亮点

1. **按需错误自愈经验库（Error-Driven Lesson Log）**：
   - 位于 [`skills/pcb-universal-layout/references/lessons-learned.md`](skills/pcb-universal-layout/references/lessons-learned.md)。
   - **设计前不读取**（节省上下文窗口）；**仅在遇到 ERC/DRC 报错、QFN 扇出死锁、KiCad API 异常、铺铜孤岛或丝印碰撞时读取**，直接命中根因与一键修复方案，并在解决新错误后自动追加经验。
2. **OSHWHub 开源级原理图与 2L/4L PCB 设计规范**：
   - 涵盖 `Step 0` 原理图分区/无重叠标注/隐去 BOM 冗余属性/`PWR_FLAG` 独立电源轨，到 `Step 1–5` 4 层叠层、`50 Ω` RF、`90 Ω` USB 差分、0.40 mm QFN 交错扇出、0 DRC 门禁与 Gerber 导出。
3. **配套 MCP 服务**：
   - 自带 [`mcp/kicad-quality`](mcp/kicad-quality/)（保守包围盒零重叠几何预检 + SHA-256 工程哈希校验服务）。
   - 提供 [`mcp/mcp_config.example.json`](mcp/mcp_config.example.json) 配置模板（适配 `kicad-quality` 与 `KiCAD-MCP-Server`）。

---

## 目录结构

```text
kicad-ai-skills/
├── README.md
├── mcp/
│   ├── mcp_config.example.json       # MCP 配置模板（替换占位路径即可使用）
│   └── kicad-quality/                # 几何零重叠预检 & 工程完整性 MCP 服务
│       ├── server.py
│       ├── quality_core.py
│       ├── SCHEMA.md
│       ├── requirements.txt
│       └── codex-quality.toml
└── skills/
    ├── pcb-universal-layout/         # 核心：通用 2/4 层 PCB + 开源级原理图方法论 + 按需经验库
    │   ├── SKILL.md
    │   └── references/
    │       ├── domain-rules.md       # 射频/USB/开关电源/电机/模拟等专项规则
    │       └── lessons-learned.md    # 仅出错时读取与追加的踩坑经验库
    ├── pcb-4layer-design/            # 四层板（STM32/MCU 最小系统）设计规范
    ├── kicad-hardware-lead/          # KiCad 高级硬件工程师零重叠验收门禁
    ├── kicad-circuit-design/         # 电路设计、器件选型与检查工作流
    ├── kicad-sch-to-pcb/             # 原理图到 PCB 转换与同步规范
    └── kicad-free/                   # KiCad 自由布局辅助技能
```

---

## 快速安装

### 1. 安装 Skills
将 `skills/` 下的目录复制到你的 Agent 技能目录中：

```powershell
# Windows (Antigravity / Codex)
Copy-Item .\skills\* "$env:USERPROFILE\.agents\skills\" -Recurse -Force
```

```bash
# macOS / Linux
cp -r ./skills/* ~/.agents/skills/
```

### 2. 配置 MCP (`kicad-quality` + `kicad`)
1. 安装 `kicad-quality` 依赖：
   ```bash
   pip install -r mcp/kicad-quality/requirements.txt
   ```
2. 参考 [`mcp/mcp_config.example.json`](mcp/mcp_config.example.json)，将配置合并到你的 `mcp_config.json`（或 Codex `config.toml`），并将 `<PATH_TO_...>` 替换为本机 `kicad-cli.exe`、`python.exe` 与工程目录路径。
