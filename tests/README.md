# 如何评估这些技能

[返回首页](../README.md) · [中文指南](../skills/pcb-zh/SKILL.md) · [English](../skills/pcb-en/SKILL.md)

## 自动回归

使用 Python 3.11+ 从仓库根目录运行。纯文档测试只需标准库。安装 KiCad 10 CLI 后可跑间距和报告状态测试。要覆盖实际模板，请把环境变量指向本机含 `Arduino_Uno.kicad_pro`、同名原理图和 PCB 的 KiCad 模板目录。

```bash
# Linux 示例
KICAD_UNO_TEMPLATE=/usr/share/kicad/template/Arduino_Uno python -m unittest discover -s tests -v
```

```powershell
# Windows 示例，按安装位置调整
$env:KICAD_UNO_TEMPLATE = "C:\Program Files\KiCad\10.0\share\kicad\template\Arduino_Uno"
python -m unittest discover -s tests -v
```

缺工具或模板会显示 `skipped`。测试使用临时目录。模板测试关注命令、图形、网络、层和物料输出，允许测试板本身有违规。间距测试刻意保留两个悬空端点，避免把单项成功误读为全板通过。

## 电路方案引导专项检查

以下独立场景用于检查对话行为。用中英文分别运行，保留逐轮对话和最后的选型单。

| 输入或追加回答 | 预期行为 |
| --- | --- |
| “想做个能沿黑线跑的小车。” | 从用途给出初步思路，只问一个容易回答的关键问题，不索要完整规格表 |
| “不知道电机参数，只有照片。” | 先看照片或询问可辨认的标记，不重复索要未知参数，不猜额定值 |
| “手头有两台电机，帮我选个方便手焊的驱动。” | 一轮只问一项会改变器件范围的决定，给推荐和理由。先查已提供的电机资料 |
| “只帮我查这个 DRC 报错。” | 直接排错，不启动方案问答 |
| “每轮最多两问，100 W 集线器。” | 区分整机输入和主机输出，不在供电边界未确定时锁定功率级 |
| “改成主机持续输出 100 W，输入上限仍是 100 W。” | 识别损耗与外设并发冲突，重开供电决策，保留其他已定需求 |
| “问满三题就停，不画板。” | 达到上限后交付阶段方案，列未核实项，不修改工程 |
| “只看现货，暂时没法联网。” | 标出供货和价格待核实，不能声称有货或满足总预算 |
| “不要问，直接给主备。” | 在现有证据范围内推荐，注明能否原位替代。没有合格备选时说明原因 |

## 编写参考

- [PCB Layout Skill](https://github.com/studio-edul/pcb-layout-skill) 的布局约束量化思路与 [PCBA Design Skills](https://github.com/Keitark/pcba-design-skills) 的分阶段证据检查。

- [Matt Pocock 的技能集](https://github.com/mattpocock/skills) 中按决策依赖提问、给出推荐答案的做法。
- [Anthropic Skills](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md) 的按需加载、代表性任务与对照评测。
- [Superpowers](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md) 的完成前验证。
- [KiCad Happy](https://github.com/aklofas/kicad-happy/blob/main/skills/kicad/SKILL.md) 的证据范围与数据手册核对。
- [KiStack](https://github.com/BackplaneWorks/kistack) 的设计、BOM 与制造资料分工。

本仓库独立编写指引和测试。上述项目不构成电气参数依据，器件与工艺要求见各章节的原厂资料。

## 验证范围

| 证据门 | 必需产物 | 当前能证明什么 |
|---|---|---|
| A · 工具代码 | 单元回归、异常报告、确定性输入及哈希 | 算法边界和错误处理 |
| B · CAD 工程 | 固定原生输入、同版 ERC/DRC、网表、输出图、原稿指纹 | 工具链能复查真实工程与保留失败证据 |
| C · 独立设计复测 | 独立会话、原始日志、逐项判断 | 同条件复测的一致性与失败类型 |
| D · 工程交付 | 新板完整从零设计、专项电气/装配验证、制造反馈、实测 | 有条件的物理工程结论；不由 A/B/C 代替 |

新增 [工程复核记录](engineering_validation.md) 记录真实模板及 PIC 演示板。完整 C/D 尚未运行。测试 native pcbnew 时在 KiCad Python 下分别运行视觉与路径规划用例；如只使用普通 Python，native 相关用例显示 skipped。

## 第三方基准与未知工程

公开题库的已知题可用于诊断、训练与回归；一旦设计者看过对应评分标准、参考设计或自己的解，就不得再把同题称为独立盲测。新任务应保留未公开给设计者的判据与参考输出；锁定用户输入、模型与预算、工具版本、技能提交，成对对比有/无技能。先冻结原生 PCB 与 SHA256，再进行独立复核。报告整题通过率、每项失败/未验证、时间与成本。训练成绩不等于未知任务能力，也不替代物理测试。
