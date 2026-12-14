# STM32F103C8 Blue Pill 回归记录

本次以 [hvwyl/stm32-bluepill-kicad 的固定版本](https://github.com/hvwyl/stm32-bluepill-kicad/tree/83171863f2ac43f26cbf2dc03a499a1c36ee3e23/project) 为输入。该版本配有双排 20 针、8 MHz 与 32.768 kHz 晶振、Micro USB、SWD。仓库只保存本次测试的输入参数与[精简指标](metrics.json)，不分发上游设计。没有在实体板上烧录、量测或试装。

## 判定

**本次板级检查未通过。** Linux、KiCad CLI 10.0.8、Python 3.12.16，符号库、封装库使用本机 KiCad 10 表。工程来自旧版 KiCad，库版本与项目设置会影响结果。

| 检查 | 原始工程 | 加分区及试线后 |
| --- | ---: | ---: |
| ERC 错误 / 警告 | 0 / 35 | 0 / 35 |
| 重新铺铜后 DRC 错误 / 警告 | 44 / 71 | 44 / 71 |
| 未连接 / 图板差异 | 0 / 6 | 0 / 6 |
| 直线段 / 过孔 | 326 / 42 | 324 / 42 |
| 直线段总长 | 761.7878 mm | 761.7878 mm |

1. 初次直接检查存档铜面发现 43 个错误，重新铺铜后多发现 1 个 `starved_thermal`。后续对照统一重铺铜。44 个错误包含 34 个区域相交、4 个 courtyard 重叠、5 个热焊盘连接不足和 1 个封装类型不符。优先复查 U1、Y1 与两排排针的机械间隙、USB1 封装和旧版铜区。没有降低约束或排除违规。
2. 六项图板差异是五条网络命名差异及一条 Datasheet 字段差异。逐个核对焊盘后再从原理图更新 PCB。35 个 ERC 警告均与库符号有关。
3. 网表显示 R8（1.5 kΩ）接在 PA12 和 GND 之间。若目标是 USB 全速设备，应按 [ST AN4879](https://www.st.com/resource/en/application_note/an4879-usb-hardware-design-guidelines-for-stm32-microcontrollers-stmicroelectronics.pdf) 复核 D+ 上拉、电源和接入检测。没有自动改动电路。

## 执行结果

加入 USB 与电源、复位、SWD、启动与 LED、排针、主控与时钟六个可编辑分区。首轮目检发现边框经过 GND，第二轮词框检查还发现 VBAT 贴边。调整范围后 XML 网表的 155 条引脚记录逐项一致，U1 共 48 脚。根页 PDF 中 389 个不同的文字框，36 个重复框，当前启发式检查未发现异文重叠或新框压字。另用故意重叠的 POWER 和 CLOCK 标题验证探测器。

| U1 相对旋转 | 35 个双焊盘网络平面距离之和 | 飞线交叉 |
| --- | ---: | ---: |
| 0° | 346.042 mm | 32 |
| 90° | 489.587 mm | 122 |
| 180° | 573.161 mm | 372 |
| 270° | 460.485 mm | 68 |

保留原朝向。上述结果只反映双焊盘连线，不能证明散热、回流、器件间距合格。

| 网络 | 试线结果 | 长度 |
| --- | --- | ---: |
| PA10 | 3 个弯减为 2 个，去掉末端约 0.064 mm 的短折 | 7.6064 mm |
| PB14 | 3 个弯减为 2 个，合并同方向段 | 16.9379 mm |
| PB0 | 捷径与 PB1 短路，自动保留原线 | 5.8264 mm |

已检查原理图 PNG 与正反面铜层 SVG。另导出固件用引脚表、BOM、裸板 STEP 和检查报告。未生成整机装配模型，未验证控制器工作时钟、USB 枚举或外壳配合。

## 复现

在本仓库根目录执行，需要 KiCad 10 及已配置的库表。下面使用 POSIX shell，目标目录必须是新目录。

```bash
python -m pip install -r tools/requirements.txt -r mcp/kicad-quality/requirements.txt PyYAML
git clone https://github.com/hvwyl/stm32-bluepill-kicad.git ../bluepill-input
git -C ../bluepill-input checkout --detach 83171863f2ac43f26cbf2dc03a499a1c36ee3e23
python tools/project_review.py ../bluepill-input/project/stm32-bluepill.kicad_pro ../bluepill-review \
  --frames benchmarks/bluepill/sections.json --try-net /PA10 --try-net /PB14 --try-net /PB0
```

预计退出码为 1，打开 `../bluepill-review/review.md` 查看工程问题。若运行失败或缺少报告，先处理环境问题。再用当次报告执行回归断言。

```bash
BLUEPILL_REVIEW=../bluepill-review/review.json python -m unittest discover -s tests -v
```

Windows PowerShell 请把首条测试命令中的路径作为普通参数传入，跨行命令合并成一行，并在运行 unittest 前设置 `$env:BLUEPILL_REVIEW = "../bluepill-review/review.json"`。
