# KiCad 工程复核

[返回首页](../README.md) · [只运行 ERC 或 DRC](../mcp/README.md)

| 范围 | 脚本 | 主要结果 |
| --- | --- | --- |
| 整个工程 | [project_review.py](project_review.py) | 复核报告、BOM、铜层图和裸板 STEP |
| 原理图 | [sheet_review.py](sheet_review.py) | 逐页图纸、文字检查和引脚表 |
| PCB | [board_review.py](board_review.py) | 目标相关多端布局估算、通道比较和可选的局部试布 |
| 高速项目复核 | [highspeed_review.py](highspeed_review.py) | [原生工程复测](../tests/highspeed/README.md)、接口与物料核对、重铺铜、接续孔和回流缺口定位 |
| 差分与 BGA | [escape_plan.py](escape_plan.py) | [跨层差分对、全阵列扇出与适用条件](../skills/pcb-zh/references/escape.md) |
| 普通网候选 | [routing_plan.py](routing_plan.py) | 只读多网、多端、层间通孔规划与失败原因 |
| 关键网几何复核 | [critical_review.py](critical_review.py) | 指定简单差分链的端点路径长、层序和换层匹配 |
| PCB 视觉预检 | [visual_review.py](visual_review.py) | 丝印、焊盘包络、朝向、短线与异常角度候选 |

## 开始复核

使用 KiCad 10、Python 3.11+，在仓库根目录执行。先准备只含当前项目的独立文件夹，同名的工程、根原理图和 PCB 放在同一层。输出选择项目外尚不存在的目录。程序复制整个工程目录，保留源文件，输出目录可能含私有库和项目资料，分享前先检查。

```bash
python -m pip install -r tools/requirements.txt
python tools/project_review.py ./board/board.kicad_pro ./review --ref U1
```

## 查看结果

### 原理图

在 `sheet/` 中逐页看 PDF 和 PNG，查看 `review.json` 中的疑似文字遮挡。可用 `--frames sections.json` 向副本的根页插入有标题的虚线图形框，插入前后对比 XML 网表中的引脚、网络和类型。每项为 `["区名", 左, 上, 右, 下]`，单位 mm，按自己的图纸确定边界。仅做这一步可执行 `python tools/sheet_review.py ./board/board.kicad_sch ./sheet-review`。

### 布局

用 `--ref` 指定目标封装，只对它实际相连的网比较四种朝向，含多端 MST 跨度、覆盖率、严格交叉和粗略通道负荷；供电样式网络分列排除。
可追加 `--offset 1,0` 比较平移。没有有效网、相同指标或仅一项通过包络预筛时不会凭空选出最佳。只做飞线与 AABB 估算，不旋转实板，不替代精确板框、禁布区、插拔与布线。要减孔，请在副本上用相同范围和规则做[候选试布](../skills/pcb-zh/references/layout.md)，先验连通、规则和回流，再比信号孔、线长和折弯。回流、功率和散热孔单列。

### 布线

默认只分析。确认网络允许改动后，按实际网络名逐条追加 `--try-net /PA10`。在 `routes/` 副本上进行局部 A* 搜索，优先减少拐点并限制长度。每个方案都重新铺铜并检查 DRC 与一致性，若产生新诊断则撤回。检查标识包括类型、严重性、描述、排除状态和对象 UUID。最终需人工复核改线、铺铜、回流和信号完整性。

### 多网路径规划与 PCB 视觉预检

需要可导入 pcbnew 的 KiCad Python（Linux 常用系统 Python），与纯 Python 报告工具可以使用不同解释器。

```bash
/usr/bin/python3 tools/routing_plan.py board.kicad_pcb routing.json > routing-candidates.json
/usr/bin/python3 tools/visual_review.py board.kicad_pcb > visual-review.json
```

按 [普通信号约束与候选规划](../skills/pcb-zh/references/routing-planner.md) 提供 config。规划器比较显式允许的普通多端网络和顺序，支持通孔候选，源 PCB 和约束文件 SHA256 前后比对。任何候选都不写入 PCB，仍须在副本实际布线、复填铜、DRC/一致性、实际层叠与回流检查。无路径不能证明不可布通。视觉预检报告是包络和统计候选，阈值不代表板厂 DFM；见 [视觉验收](../skills/pcb-zh/references/visual-acceptance.md)。

### 交付文件

固件读取 `sheet/pinmap.csv` 并检查引脚复用。外壳使用 `board.step` 裸板定位，另行核实器件高度。报告使用 `bom.csv`、`F.svg`、`B.svg`、原始规则报告和 `review.md`。B 面按俯视图显示。检查无发现返回 0，有发现返回 1，任何必需阶段失败或跳过返回 2，保留已完成报告、原始诊断与源工程指纹。异常导出标记未验证。输出不提供生产放行结论。

## 工具边界

- PDF 文字检查使用可提取的词框，交叠达到较小词框面积的 35% 时提示。完全相同的重复词框单列计数。只检查新分区框与根页文字的交叉，不会自动识别全部导线、符号图形与已有边框。标题和框由脚本插入，元件位置不自动调整。
- 自动试线只适用于明确选择的普通双焊盘信号。同层、同宽、无分支、无过孔、无圆弧、未锁定且两端在焊盘中心附近的短链才会参与。禁止用于电源、时钟、差分、等长或特殊阻抗网络。搜索沿既有锚点扩展水平、垂直和 45° 连接，可调整不超过 0.25 mm 的端部短线。每网最多 100 个路径点、1500 次队列弹出和 8 个候选。不能代替整板自动布线或多网协商。
- 参考了 [kicad-happy 的证据记录方法](https://github.com/aklofas/kicad-happy/blob/6b9767e19979cdef91631573753b1547efdbeab9/skills/kicad/SKILL.md)，工具在本仓库独立实现。

布局与布线实践参考（未引入外部代码或依赖）：[KiCadRoutingTools](https://github.com/drandyhaas/KiCadRoutingTools/tree/main/.claude/skills)的候选试布和分项排名；[kicad-pcb-workflow](https://github.com/hminhphi/kicad-pcb-workflow/tree/main/skills)的通道顺序与局部重布；[pcb-layout-design](https://github.com/zhbi98/pcb-layout-design/blob/main/SKILL.md)的整束约束；[KiCad PCB Designer](https://github.com/Novin3dp/claude-KiCad-pcb-designer-skill)的扇出保护；[pcb-place](https://github.com/mccartyp/pcb-place)、[kicad-clean-pcb](https://github.com/haohao-0725/PCB_Layout_with_AGENT_in_KiCAD)、[studio-edul](https://github.com/studio-edul/pcb-layout-skill)的机械/布局预检，以及 [power-pcb-design](https://github.com/ChengminLi/AI-PCB-layout)和[嘉立创工作流](https://github.com/zhoushoujianwork/easyeda-agent)的关键回路与回流优先级。

### 关键网几何复核

准备独立约束 JSON，明确两条实际网络与同一逻辑方向的起始焊盘。以下数值仅为合成测试例，不是实际接口规范。

```json
{
  "pairs": [{
    "members": [
      {"net": "/P", "start_ref": "J1", "start_pad": "1"},
      {"net": "/N", "start_ref": "J1", "start_pad": "2"}
    ],
    "source": "合成测试约束（实际工程替换为手册章节、计算或确认需求）",
    "max_skew_mm": 0.05,
    "max_transition_offset_mm": 1.1
  }]
}
```

```bash
/usr/bin/python3 tools/critical_review.py board.kicad_pcb critical.json > critical-report.json
/usr/bin/python3 -m unittest discover -s tests -p test_critical_review.py -v
```

仅支持精确焊盘中心接入的双 SMD 端点直线段链、分层端点及独立通孔；支路、弧线、同网铺铜、非中心连接和复杂孔结构标未验证。长度是 XY 导体中心线长度，不含过孔垂直长度或传播延时。换层偏移为匹配过孔中心的 XY 距离。统计不检测铜边间隙、参考面、异网走廊侵入或完整网连通。PASS 只表示这些几何指标符合调用者给的规则；退出码 0/1/2 分别表示指定指标通过/失败/未验证或输入错误。只读源哈希前后比对，不写回 PCB，不提供制造放行。

## 联合布局

用能导入 pcbnew 的 KiCad 10 Python 在**未布线副本**上运行。先按[布局指引](../skills/pcb-zh/references/layout.md)核对接口和板框。选定可移动件，锁定其他器件的坐标，保留原始工程。程序不写 PCB。

```bash
python tools/placement_search.py board.kicad_pcb placement.json > candidates.json
```

以下是格式示例。数值只用于演示，请逐项替换为本项目的依据和预算。

```json
{
  "source": "example only, replace with drawing and constraint ledger revision",
  "moves": {"C1": [[0,-1,0],[0,-1,180]], "C2": [[1,0,90]]},
  "reserve_mm": [[30,10,35,12]],
  "checks": [
    {"kind":"span","pads":["U1.3","C1.1"],"limit_mm":4},
    {"kind":"loop","pads":["U1.3","C1.1","C1.2","U1.4"],"limit_mm":12},
    {"kind":"separation","pads":["C2.1","U1.9"],"limit_mm":2},
    {"kind":"pair_delta","pads":["J1.1","U1.1","J1.2","U1.2"],"limit_mm":1}
  ]
}
```

- 每个位号列出相对原始位置的 [Δx mm, Δy mm, KiCad 增量角度]。正 Y 向下，角度可选 0、90、180、270。自动加入原位，按位号排序枚举笛卡尔积。最多 8 件、128 个组合。未列出的器件固定。矩形板框可由多段直线组成。拒绝锁定、编组、所选器件有已布线网络、规则区域与封装内区域。请人工排除机械固定件。
- reserve_mm 是可选的绝对矩形 [左,上,右,下]，给回流、孔阵列、插拔或其他通道留空。它阻挡移动组和试布，不检查原有固定件是否侵入。所有封装按不含文字的投影包围盒比较，正反面重叠也会保守排除。未核实精确庭院、开槽、限高或板边制造余量。
- checks 使用唯一的位号.焊盘号，最多 64 条。span 是两中心直线距离上限，separation 是中心距离下限，loop 按给定顺序回到首点，pair_delta 比较前两点和后两点两段距离的绝对差。后三者分别不能证明电气净距、实际电感或走线时延。使用 pair_delta 时给两条路径各加 span，避免过长但相等。逐项核实端点网名和极性，脚本不推断电路功能。
- 可增加 trial 字段，值为[普通网规划 JSON](../skills/pcb-zh/references/routing-planner.md)对象。只有通过初筛的候选才在内存中试布。各次使用相同的显式网络、网格和状态预算。组合数 × 每次序预算 × 6 不得超过 600 万。跳过网络时终止比较，未布通的候选保留原因并排除。网格不兼容或预算不足时修正后对全部候选重跑。
- 输出 baseline 固定为 0。blockers 标记碰撞、边界、区域、约束索引或试布失败。margin_mm 为负表示超限。以每项裕量越大越好、普通网通孔、长度、转折及近障采样数越小越好保留非支配集合。tie 不排名，single_survivor 只表示一个候选留下。没有 trial 就没有可布性证据。退出码 0 有初筛候选，1 全部淘汰，2 输入或模型不支持。
- 将入围方案在独立副本中实际摆放、布线、重铺铜、核对 ERC/DRC、未连接与图板一致性，再复核回流、颈缩、差分耦合及机械装配。保留输入哈希、布局坐标、失败原因和实际复测结果。

## 高速板工程复核

用能加载 pcbnew 和 Shapely 2 的 KiCad Python 运行 highspeed_review.py。参数顺序为工程文件、配置和全新的外部输出目录。示例、输入格式和退出状态见[完整复测流程](../tests/highspeed/README.md)。输出会包含完整项目副本，请核实权限后再分享。仅需投影检查时用 return_path.py 传入已经重铺并保存的 PCB 和同一份配置。该模式没有网表核对或自动重铺。
