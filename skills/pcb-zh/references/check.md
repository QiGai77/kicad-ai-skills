# 工程复核

只运行适用于本次任务的检查。打开并检查产物后再下结论。只读评审使用独立副本，保留层级页、同名项目、规则和依赖。记录工具版本、输入版本或哈希、变体、实际命令、返回码与诊断。输出放到新目录，避免误读上次的报告。

## KiCad 10 独立检查

在工程副本根目录先建空目录 `review/`，将 `board` 替换为真实文件名。逐条执行，先用相应子命令的 `--help` 确认版本支持。仅有 PCB 时可以去掉 `--schematic-parity` 做局部 DRC，明确标注图板一致性未验证。

```bash
kicad-cli version
kicad-cli sch erc --format json --severity-all -o review/erc.json board.kicad_sch
kicad-cli sch export netlist --format kicadxml -o review/nets.xml board.kicad_sch
kicad-cli sch export pdf -o review/sheets.pdf board.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --format json --severity-all -o review/drc.json board.kicad_pcb
```

- 检查输出是否来自本次命令。核对文件名、页数与顶层结构。运行失败、空白导出、解析异常或诊断提示读取失败时，保留已有发现，相关结论标未验证。命令未使用 `--exit-code-violations`，返回 0 仍可能有违规。
- ERC 按 `sheets[].violations` 定位页与引脚。DRC 分开看 `violations`、`unconnected_items` 和 `schematic_parity`。分别统计错误、警告、排除项并列出 `ignored_checks`。必须确认同名根图成功加载，空差异数组本身不足以证明一致性。
- 对比基线时按类别、对象、坐标、严重性与排除状态识别变化。旧错消失和新错出现可能抵消总数。检查是否因改规则、丢器件或缩小范围才减少了报告条目。
- 逐页看图框、引脚和标注。逐层显示板框、铜、过孔及参考面。按实际封装核对第一脚和装配极性。外层截图不足以审查内层。DRC 不覆盖负载工况、完整回流分析或插头操作空间。

## 使用完整仓库

在仓库根目录安装 `tools/requirements.txt`，准备独立工程目录和项目外尚不存在的输出目录。用有联网焊盘的实际位号替换 U1。

```bash
python tools/project_review.py ./board/board.kicad_pro ./review --ref U1
```

读取 `review.json` 和各原始报告。返回 0 表示脚本覆盖范围内无发现，1 表示有发现，2 表示运行未完成。脚本导出的 STEP 只有裸板，F/B SVG 只含外层、丝印与板框。输出含工程副本，分享前筛掉私有资料。试布后以 `routes/` 下的实际候选为准，确认最终文件摘要，原始 sources 只包含三个根文件。

使用本库 MCP 时先查 `ok`，DRC 另查 `parity_checked`，再读 `clean` 和各项计数。提前更新铺铜。几何预检依赖用户提供的二维包围盒，不能代替三维装配检查。

## 需要仿真时

从一条可判定的问题开始，例如负载阶跃时 MCU 端电压是否低于复位门限。先写测点、参考地、工况、时间窗和限值来源，再选择模型。

| 分析 | 输入与动作 | 结果如何核实 |
| --- | --- | --- |
| 电路与电源 | 核对 SPICE 子电路端口顺序、模型适用范围、源阻抗和负载。先查直流工作点，再做启动、负载阶跃或交流分析 | 保存网表、模型版本和波形。按时间窗提取极值和恢复时间，改变步长并与手算交叉检查 |
| 信号与电源完整性 | 指明层叠、驱动与接收模型、互连、过孔、耦合及端接。按问题选阻抗求解、IBIS 或含寄生的网络模型 | 对比接收端裕量、反射、串扰、压降或目标阻抗。区分理想电路、几何提取与实测 |
| 热与兼容性 | 标出损耗源、导热路径、边界、环境和线缆耦合路径。检查敏感端与噪声源之间的回路 | 报最坏工况和模型敏感性，提出热测、近场或传导测试点。仿真无法代替认证 |

记录模型缺失、未收敛和未扫到的角落。只做静态计算时明确简化假设。若有波形，标出单位、时间轴和游标值。不要把仿真当成示波器实拍。[KiCad 仿真](https://docs.kicad.org/10.0/en/eeschema/eeschema.html) · [IBIS 简介](https://www.ti.com/lit/an/snla046/snla046.pdf)

## 写一条可复核的结论

| 状态 | 何时使用 |
| --- | --- |
| 通过 | 对象与版本正确，检查完成且有证据满足已定义要求 |
| 失败 | 有具体反例或测量超限，注明影响和位置 |
| 未验证 | 输入、限值、模型或工具缺失，运行中断或证据过期 |
| 不适用 | 设计中没有该对象或该工况，记录理由 |

示例记录（假设数据）：

| 对象 | 要求与依据 | 观察与证据 | 结论与动作 |
| --- | --- | --- | --- |
| Rev B · J1 / C4 | 结构图 M2，插头侧隙 ≥ 0.30 mm | 装配剖面 A，最窄 0.275 mm | 失败，少 0.025 mm。移动 C4 后复查公差和插拔 |
| Rev B · TX± | 要求连续参考 | 缺内层铺铜数据 | 未验证，取得实际铜层再逐段追踪 |

优先报告会导致损坏、接错或无法装配的问题，其次是功能及制造风险，最后是外观优化。交付时列明已检查范围、剩余失败、未验证依赖和复测步骤。最终文件变化后重跑受影响项目。

来源：[KiCad CLI](https://docs.kicad.org/10.0/en/cli/cli.html) · [原理图编辑器](https://docs.kicad.org/10.0/en/eeschema/eeschema.html) · [PCB 编辑器](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html)
