# 高速板复测

[返回首页](../../README.md) · [差分换层和全阵列规划](../../skills/pcb-zh/references/escape.md)

## 原板与测试板分别验证

用 KiCad 10.0.8 读取两个固定提交的原工程，在独立副本上重铺铜，保留原规则及豁免。对照输入哈希，两个源工程的 KiCad 文件均未改变。下表列出原板在本环境的结果。实际运行请检查原始诊断，不能据此判定上游产品性能。

| 工程 | ERC 错误 / 警告 | DRC 有效错误 / 警告 | 未连接 | 图板一致性警告 | 明确指定的焊盘检查 |
| --- | --- | --- | --- | --- | --- |
| [Antmicro Jetson Nano 八层底板](https://github.com/antmicro/jetson-nano-baseboard/tree/d8d0b2d71ab4cc4bcdb204a09f78be40d4c8cda3) | 0 / 1861 | 61 / 424 | 1 | 202 | PCIe 第 0 通道、耦合电容和时钟 16 项符合 |
| [Great Scott Gadgets Cynthion 六层板](https://github.com/greatscottgadgets/cynthion-hardware/tree/40cbd9df5fc5237e8046e6e7c6f387bdbd8d226e) | 0 / 780 | 12 / 200 | 0 | 199 | AUX PHY、滤波器、时钟、复位和供电 14 项符合 |

- [Jetson 原始测量摘要](jetson-result.json)。1473 个映射引脚中，D8.5 的自动未连接网名有后缀差异。原生 DRC 报告的开路是另一项，位于 IC3 的 FAULT 网络。18 条 PCIe 信号的 36 个换层点，10 个在 2 mm 半径内找到同一参考网络的接续孔候选，8 个未找到，18 个涉及假定的不同参考网。F.Cu 下方采用 5V0_SYS 作为分析假设；该层还有 VIN 区域。必须先复核实际叠层与参考，再判断是否需要整改。
- [Cynthion 原始测量摘要](cynthion-result.json)。另有项目豁免的 3 个错误和 3 个警告。1342 个映射引脚在自动网名转义规范化后无差异。IC1 的 256 个球位中，97 个沿表层到达球心矩形外，145 个先到过孔，14 个未分配或标记为 NC。追踪只沿同网同层精确端点，不包含区域和线段内部接触。选取三个 USB PHY 的六条短线，合计约 15.175 mm，投影没有落在 In1.Cu 的 GND 填充之外。此结论只覆盖所选段。
- 检查清单取自固定版已有工程，适用于复测引脚变化。无法独立证明设计满足用户需求。原项目与许可证见上游链接。

## 重跑

在独立目录检出上述固定提交，路径分别存入 JET 和 CY。使用可导入 pcbnew 的 Python 3.11+，在同一环境安装 [Shapely 依赖](../../tools/requirements-highspeed.txt)。从本仓库根目录执行。示例使用 Linux 系统 Python。

```bash
/usr/bin/python3 tools/highspeed_review.py "$JET/jetson-nano-baseboard.kicad_pro" tests/highspeed/jetson.json ../jet-review
/usr/bin/python3 tools/highspeed_review.py "$CY/cynthion.kicad_pro" tests/highspeed/cynthion.json ../cy-review
python tests/highspeed/summarize.py ../jet-review/review.json
python tests/highspeed/summarize.py ../cy-review/review.json
CYNTHION_BOARD="$CY/cynthion.kicad_pcb" /usr/bin/python3 -m unittest discover -s tests -p test_multilayer.py -v
```

两个工程预期退出 1，有待复核项目。2 表示阶段失败或来源变化，0 只表示本次检查未列出问题。review.json 分阶段保存，原始 pcb.json、sch.json、日志和 XML 网表留在输出目录。配置文件中 nets 是要分析的网络，references 将走线层映射到 [参考层,参考网]，stitch_radius_mm 是项目自定的筛查半径。packages 选择现有封装。functions 按功能给出来源、器件和引脚条件，见 [Cynthion 配置](cynthion.json) 和 [Jetson 配置](jetson.json)。改板前冻结独立要求，不能根据本轮结果倒改要求。

## 铜皮与回流

按层提取指定网的已填充多边形，剔除 KiCad 标记的孤岛，保留孔洞，复原折返轮廓后检查面积。将每段中心线与铜区做几何差集。圆弧折线近似弓高上限为 1 µm。缺口包括反焊盘等正常开窗，摘要保留最长单片段，不能当成跨多段的最长连续缺口。每个信号过孔按相接走线层找到两侧邻近铜区，再查两侧都覆盖的同网接续孔中心。网名变化、缺少参考映射或无法辨认层序时保留未验证。这里只分析已填充区域，不合并同网焊盘或走线。不能证明实际高频电流分布、阻抗、时延或 EMI。

## 新算法的独立夹具

- 六层测试板以 F.Cu → In2.Cu → F.Cu 绕开障碍，两次成对换层，共四个信号通孔，要求已有参考孔同时靠近正负两根线。写入测试副本后原生 DRC 零错误、零未连接。没有真实参考平面，回流接续仅检查附近候选。过小搜索半径或过大孔径会拒绝。
- 在十层测试板上使用 10×10 合成阵列，以及 Cynthion IC1 的 16×16 焊盘直径和坐标。后者保留 Cynthion 工程规则，给每个球分配独立测试网络，采用 0.127 mm 线宽和净距、0.41/0.15 mm 通孔。分别用 5 和 8 个出口层完成 100 和 256 个信号的几何扇出。两块测试板 violations 中均无有效错误，远端仍分别有 100、256 个未连接。这是局部通道压力测试，未为完整电源与参考叠层分配空间，不代表六层 Cynthion 可直接按此方案重布。
- 模型只支持矩形板、通孔、规定的通道和层序。真实混合 BGA 的电源、地、差分、微盲孔和余下总线仍需按实际封装规划。
