# PrimePCB 与工程验收

## 官方任务

使用 [Evolvent AI 的 PrimePCB 数据集与验证器](https://github.com/evolvent-ai/PrimePCB/tree/cb2c8957df4c0ec544ab89e6b0f87fecd841a1a4)（Apache-2.0，[论文](https://arxiv.org/abs/2612.31262)）。需要 Python 3.11+、Git 和运行 Linux 容器的 Docker。首次构建要联网安装上游依赖。运行以下示例前请审阅上游 Dockerfile。

```bash
git clone https://github.com/evolvent-ai/PrimePCB.git ../PrimePCB
git -C ../PrimePCB checkout --detach cb2c8957df4c0ec544ab89e6b0f87fecd841a1a4
python tools/primepcb.py ../PrimePCB 0001 ../PrimePCB/tasks/0001/solution/reference.kicad_pcb ./run-0001
```

参考板预期 PASS，165 条规则通过。评估自己的解答时替换板文件，使用新的输出目录。板子须来自同一任务，保留受保护的几何、器件和网络。脚本从固定提交导出该任务的 tests，构建验证器镜像，断网运行上游 test.sh，只读挂载候选板。它不运行求解智能体，也不提供 Harbor 的整套隔离与资源调度。固定的是验证器源码，基础镜像和系统软件版本仍随构建变化。

已有可信的完整验证目录时可以跳过 Docker。最后一个参数指向含 report.json 和 runs 的目录。

```bash
python tools/primepcb.py ../PrimePCB 0001 ./design.kicad_pcb ./trial/verifier --import-only
```

读取原始 JSON，核对任务规范、验证器、登记的输入文件、板文件 SHA-256、规则集合、版本、完成标记以及通过和失败规则引用的证据。散列用于发现错配和文件变化，无法认证报告来源。输出 JSON 按方法归类，保留上游判定。Builds 包含制造与连通性，Works 包含网络断言及 SPICE，Fits 包含装配，Craft 包含路径与布局。定位 findings 时在 evidence_root 下找文件。对照上游 rule_registry.py 的判定顺序如下。

| 状态 | 分数 | 退出码 | 处理 |
|---|---|---|---|
| EVALUATOR_ERROR | 无 | 2 | 检查环境、超时或报告完整性 |
| BLOCKED | 无 | 2 | 补齐独立阻塞条件 |
| FAIL | 0 | 1 | 修复失败规则并重跑，依赖阻塞不重复算缺陷 |
| PASS | 1 | 0 | 全部提交规则通过 |

## 普通 KiCad 工程

项目自行指定测量项与限值。用下列结构建立 plan.json，数值仅用于演示。每个域可配置多项。应事先按具体板卡确定完整工况、插拔方向、关键网络和限值。

```json
{"checks":{
  "gain_10Hz":{"domain":"spice","file":"measurements.json","unit":"V/V","min":9,"max":11},
  "J1_clearance":{"domain":"assembly","file":"measurements.json","unit":"mm","min":0.3},
  "GND_path_vias":{"domain":"return_path","file":"measurements.json","unit":"count","max":0}
}}
```

用独立仿真、装配和铜箔路径检查工具提供测量结果。文件相对 plan.json 所在目录解析，不能越出该目录。以下为格式示例，须使用实测或计算值和受测 PCB 原始字节的 SHA-256。若启用试布，针对 routes 下的最终副本取值。

```json
{"board_sha256":"替换为受测板的64位十六进制摘要","measurements":{
  "gain_10Hz":{"unit":"V/V","value":10},
  "J1_clearance":{"unit":"mm","value":0.275},
  "GND_path_vias":{"unit":"count","value":0}
}}
```

```bash
python tools/project_review.py ./board/board.kicad_pro ./review --ref U1 --acceptance ./plan.json
```

查 review.json 的 acceptance 和 review.md。Builds 沿用本库 ERC 与含图板一致性的 DRC 严格检查。其余三项只校验外部测量、单位和闭区间，示例的 J1 少了 0.025 mm，会失败。证据缺失、域不全或板版本不符返回 BLOCKED，格式或单位错误返回 EVALUATOR_ERROR。两种情况均退出 2。完整但有失败项退出 1。原有图纸检查仍独立影响退出码。不传 --acceptance 时保留原退出策略并列出未验证项。

此模式不自动生成 SPICE 模型或装配几何，不判断测量方法和限值是否充分，也不产生官方成绩。板摘要未覆盖外壳、工况或模型文件，变更后应重新测量。两种模式均不授权投产。

## 回归测试

```bash
python -m unittest discover -s tools -v
PRIMEPCB_REPO=../PrimePCB python -m unittest discover -s tools -v
```

第二条会执行可信上游工作树的 verify.py，需要提供 pcbnew 的系统 Python。它检查错误板输入、错板和证据被改动的情况。完整正例另用上面的 Docker 参考板命令。
