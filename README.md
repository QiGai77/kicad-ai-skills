<h1 align="center">KiCad AI Skills</h1>

<p align="center">从原理图到实物调试，给 Codex、Claude Code 和 Antigravity 的硬件设计指南。</p>

<p align="center">
  <a href="skills/pcb-universal-layout-zh/SKILL.md">中文指南</a> ·
  <a href="skills/pcb-universal-layout/SKILL.md">English</a> ·
  <a href="tools/README.md">工程复核</a> ·
  <a href="mcp/README.md">MCP 配置</a>
</p>

## 从哪里开始

| 我想做什么 | 从这里开始 |
| --- | --- |
| 设计一块新板 | [原理图](skills/pcb-universal-layout-zh/references/schematic.md) → [布局](skills/pcb-universal-layout-zh/references/layout.md) → [布线](skills/pcb-universal-layout-zh/references/routing.md) |
| 检查已有工程 | [运行 ERC / DRC](mcp/README.md) · [排查报错](skills/pcb-universal-layout-zh/references/fixes.md) · [导出复核报告](tools/README.md) |
| 查电源、射频或高速信号的走线要求 | [专项设计规则](skills/pcb-universal-layout-zh/references/rules.md) |
| 给板子写程序 | [核对引脚、烧录固件、调试外设](skills/mcu-firmware/SKILL.md) |
| 按板框和接口做外壳 | [Blender 建模与试装](skills/pcb-enclosure-blender/SKILL.md) |
| 写课程设计报告 | [整理图纸、BOM 和测试结果](skills/hw-design-report/SKILL.md) |

## 安装技能

只用中文画板时，把 [pcb-universal-layout-zh](skills/pcb-universal-layout-zh/) 整个文件夹复制到客户端的技能目录，保留其中的 `references/`。中英文内容有差异时，以中文版为准。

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
