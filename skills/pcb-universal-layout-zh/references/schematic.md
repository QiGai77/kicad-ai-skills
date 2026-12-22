# 原理图分区与检查

[原理图](schematic.md) · [布局](layout-playbook.md) · [布线](routing.md)

> 下面是常用的默认做法和经验值。项目有别的约束时可以调整，说明理由即可。

## Step 0：原生原理图分区与检查

1. **把分区落实到图纸上**。以 MCU 最小系统为例，左侧放输入与稳压，中间放主控与去耦，时钟、复位和启动电路靠近相关引脚，右侧放调试与扩展接口。按实际电路增减或拆页。先给标题和跨区连线留空，再放器件。边框用无填充的图形，别用电气导线围框。跨区信号核对两端标签的名称和作用域。
2. **零重叠标注**：
   - 位号（`Reference`）与参数值（`Value`）紧贴器件外侧整齐排列（竖放 `R`/`C` 使用左对齐），不要压盖器件本体或导线。
   - **在原理图画布上隐藏 `LCSC` / `MPN` 属性文本**（`hide`），仅保留在数据字段中用于导出 `bom_lcsc.csv`。
   - **隐藏所有电源符号的引脚名与引脚编号**（`power:GND`、`power:+3V3`、`power:+5V`、`power:PWR_FLAG`），避免竖向文字与电源箭头/接地三角重叠。
3. **正交阶梯电源引线与零报错 ERC**：
   - 电源引脚（`VCC_3V3`、`VBUS_5V`、`GND`）先通过 `5.08–25.4 mm` 正交阶梯导线拉离相邻 `global_label`，保证 `+3V3`/`+5V` 朝上、`GND` 朝下且互不碰撞。
   - 追溯每条电源网的真实来源。只有确认由接插件等被动引脚供电、缺少 `power_out` 驱动时，才在该网上加 `PWR_FLAG`。LDO 输出已有 `power_out` 时不要再加。普通信号未驱动应检查连线和引脚类型。
   - 填好图框标题栏，跑 ERC，再用 `kicad-cli sch export svg -o review/ board.kicad_sch` 导出实际工程。逐页放大检查边框是否截断文字、标题是否压线、网络标签是否挤在一起。

**KiCad 10 分区示例**。在根节点 `(kicad_sch …)` 内、`(lib_symbols …)` 外插入这两个图形对象。坐标单位为 mm。复制时修改范围和标题，并为每个新对象生成独立 UUID。

```scheme
(rectangle (start 20 20) (end 85 65)
  (stroke (width 0.3) (type dash) (color 65 114 143 1))
  (fill (type none))
  (uuid "c63679cd-fd88-402d-a773-54f2884d480a"))
(text "POWER / 3V3" (at 24 25 0)
  (effects (font (size 1.75 1.75) (bold yes)) (justify left))
  (uuid "0181b524-beb4-452e-a699-d0bbca213d4e"))
```
