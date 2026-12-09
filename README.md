# KiCad AI Skills & MCP Toolkit (`kicad-ai-skills`)

面向 AI Agent（Antigravity / Codex / Claude Code）的 **KiCad 通用原理图与 2/4 层 PCB 设计技能（含中文版与英文版）+ 配套 MCP 工具包**。

## 核心亮点

1. **中英双语技能版本（Bilingual Skills）**：
   - **英文版**：[`skills/pcb-universal-layout/`](skills/pcb-universal-layout/)
   - **中文版**：[`skills/pcb-universal-layout-zh/`](skills/pcb-universal-layout-zh/)
2. **按需错误自愈经验库（Error-Driven Lesson Log）**：
   - 位于 `references/lessons-learned.md`。
   - **设计前不读取**（节省上下文窗口）；**仅在遇到 ERC/DRC 报错、QFN 扇出死锁、KiCad API 异常、铺铜孤岛或丝印碰撞时读取**，直接命中根因与修复方案，并在解决新错误后自动追加沉淀。
3. **OSHWHub 开源级原理图与 2L/4L PCB 设计规范**：
   - 涵盖 `Step 0` 原理图分区/无重叠标注/隐去 BOM 冗余属性/`PWR_FLAG` 独立电源轨，到 `Step 1–5` 4 层叠层、`50 Ω` RF、`90 Ω` USB 差分、0.40 mm QFN 交错扇出、0 DRC 门禁与 Gerber 导出。
4. **配套 MCP 服务**：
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
    ├── pcb-universal-layout/         # 英文版：通用 2/4 层 PCB + 开源级原理图 + 按需经验库
    │   ├── SKILL.md
    │   └── references/
    │       ├── domain-rules.md
    │       └── lessons-learned.md
    └── pcb-universal-layout-zh/      # 中文版：通用 2/4 层 PCB + 开源级原理图 + 按需经验库
        ├── SKILL.md
        └── references/
            ├── domain-rules.md
            └── lessons-learned.md
```

---

## 快速安装

### 1. 安装 Skill（按需选择中文版或英文版，或全部安装）

```powershell
# Windows (Antigravity / Codex)
Copy-Item .\skills\pcb-universal-layout-zh "$env:USERPROFILE\.agents\skills\pcb-universal-layout-zh" -Recurse -Force
Copy-Item .\skills\pcb-universal-layout "$env:USERPROFILE\.agents\skills\pcb-universal-layout" -Recurse -Force
```

```bash
# macOS / Linux
cp -r ./skills/pcb-universal-layout-zh ~/.agents/skills/
cp -r ./skills/pcb-universal-layout ~/.agents/skills/
```

### 2. 配置 MCP (`kicad-quality` + `kicad`)
1. 安装 `kicad-quality` 依赖：
   ```bash
   pip install -r mcp/kicad-quality/requirements.txt
   ```
2. 参考 [`mcp/mcp_config.example.json`](mcp/mcp_config.example.json)，将配置合并到你的 `mcp_config.json`（或 Codex `config.toml`），并将 `<PATH_TO_...>` 替换为本机 `kicad-cli.exe`、`python.exe` 与工程目录路径。
