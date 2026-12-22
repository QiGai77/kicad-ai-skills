# KiCad AI Skills

给 Codex、Claude Code 和 Antigravity 使用的硬件设计技能。画板从[中文 PCB 设计](skills/pcb-universal-layout-zh/SKILL.md)开始，已有工程可以直接做[工程复核](tools/README.md)。

## 按任务选择技能

| 任务 | 技能入口 | 适用场景 |
| --- | --- | --- |
| 画板与改板 | [中文主版](skills/pcb-universal-layout-zh/SKILL.md) · [English](skills/pcb-universal-layout/SKILL.md) | 原理图、2 层与 4 层板布局布线、排错 |
| 调试固件 | [单片机固件](skills/mcu-firmware/SKILL.md) | 核对引脚、烧录、外设联调 |
| 设计外壳 | [Blender 外壳](skills/pcb-enclosure-blender/SKILL.md) | 按板框、安装孔和接口建模 |
| 整理交付 | [硬件设计报告](skills/hw-design-report/SKILL.md) | 课程设计、项目总结、LaTeX 或 Word 报告 |

PCB 设计以中文版为准。新板先确认功能分区和尺寸草图，再按阶段查阅资料。

[原理图分区](skills/pcb-universal-layout-zh/references/schematic.md) → [叠层与布局](skills/pcb-universal-layout-zh/references/layout-playbook.md) → [布线与铺铜](skills/pcb-universal-layout-zh/references/routing.md) → [工程复核](tools/README.md)

专项设计查[电源、高速、射频等规则](skills/pcb-universal-layout-zh/references/domain-rules.md)，遇到报错查[排错记录](skills/pcb-universal-layout-zh/references/lessons-learned.md)。

## 安装技能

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

## 仓库目录

| 目录 | 内容 |
| --- | --- |
| [skills/](skills/) | 可独立复制的技能，每个目录从 `SKILL.md` 进入 |
| [tools/](tools/README.md) | 在工程副本上做完整复核，导出图纸、BOM 和检查报告 |
| [mcp/](mcp/README.md) | 单独运行 ERC、DRC、几何预检，或接入 MCP 客户端 |

脚本和 MCP 服务按需使用。复制技能时不会安装 Python 依赖或 KiCad。
