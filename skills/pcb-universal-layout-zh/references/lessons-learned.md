# PCB 与原理图避坑经验库（仅出错时按需读取）

> **用法**：刚开始设计时不用读。出现 ERC/DRC 报错、API 异常或布线卡住时再翻。新问题解决后，先按 `现象 → 原因 → 改法` 写到工程目录的 `lessons-pending.md`，确认靠谱后再合并到这里。

---

## 1. KiCad 10 Python (`pcbnew`) 与 CLI 常见坑

### 1.1 明明设置了 `SetClearance(mm(0.127))`，DRC 仍按 `0.2000 mm` 报间距违规
- **现象**：`kicad-cli pcb drc` 在 0.40 mm / 0.50 mm 间距 QFN/QFP 焊盘上报错 `[clearance]: 间距违规 (间距 0.2000 mm; 实际 0.14xx mm)`，似乎忽略了板级间距。
- **根因**：KiCad 10 的 `Default` 网络类默认清零值为 `200000 nm`（`0.200 mm`），会覆盖 `ds.m_TrackClearance`。
- **精确修复**：在 `pcbnew` 脚本中显式修改 `Default` 网络类的间距：
  ```python
  ds = board.GetDesignSettings()
  ds.m_NetSettings.GetDefaultNetclass().SetClearance(mm(0.127))
  ```

### 1.2 宽电源线旁的 SMD GND 焊盘报 `starved_thermal`（花焊盘连接不完整）
- **现象**：退耦电容或储能电容的 GND 焊盘周围明明有 GND 铺铜，DRC 仍报 `starved_thermal`（最小引线 2 根，实际 1 根）。
- **根因**：旁边的 `VBUS`/`VCC` 走线或过孔距离 GND 焊盘太近，挤占了热焊盘十字连接的开口空间。
- **精确修复**：将邻近电源走线与 GND 焊盘边缘保持 `>= 0.65 mm` 距离，并在该 GND 焊盘旁就近补打 1 颗 GND 缝合过孔连至 `In1.Cu` / `B.Cu`。

---

## 2. 高密 QFN / QFP 扇出（`0.40 mm` / `0.50 mm` 引脚间距）

### 2.1 `0.40 mm` 间距 QFN-56 引脚外侧密集报 `tracks_crossing`、`clearance` 或 `solder_mask_bridge`
- **现象**：相邻引脚引出的扇出线互相碰撞，或斜向走线擦碰相邻扇出过孔（`0.50 / 0.30 mm`）。
- **根因**：
  1. 扇出过孔的 Y 顺序与芯片引脚 Y 顺序不单调一致，导致 `F.Cu` 上必须交叉。
  2. 出焊盘后斜切过陡（`dx < 0.9 * dy`），使平行斜线间的垂直中心距小于 `线宽 + 0.127 mm`。
- **精确修复**：
  1. 所有扇出过孔保持与引脚**严格单调的顺序**。
  2. 采用 **3 列交错过孔矩阵**（列距 `dx >= 1.00 mm`，相邻引脚过孔行距 `dy = 0.55–0.60 mm`），既满足 `hole_to_hole >= 0.45 mm`，又能让每条走线与相邻过孔保持 `0.55 - 0.25 - 0.065 = 0.235 mm >= 0.127 mm` 的余量。
  3. 先从焊盘水平直出约 `0.40 mm`，再用 `0.13 mm` 线宽以 `<= 45°` 平缓斜连到过孔。

### 2.2 相邻 `0.30 mm` 钻孔过孔报 `hole_to_hole` 警告（`< 0.4500 mm`）
- **现象**：`[hole_to_hole]: 钻孔太靠近其他孔 (最小 0.4500 mm; 实际 0.37–0.41 mm)`。
- **根因**：两颗 `0.30 mm` 钻孔过孔的圆心距小于 `0.75 mm`（`0.75 - 0.30 = 0.45 mm`）。
- **精确修复**：让任意两颗过孔圆心距 `sqrt(dx^2 + dy^2) >= 0.80 mm`（对应孔壁间距 `>= 0.50 mm`）。

---

## 3. 多层板干道布线（4 层：`F.Cu / In1.Cu GND / In2.Cu / B.Cu`）

### 3.1 纵向干道与横向扇出/热焊盘过孔发生 `tracks_crossing` 或 `shorting_items`
- **现象**：`B.Cu` 或 `In2.Cu` 上的正交连线撞上长总线干道，或穿过 QFN 底部散热焊盘的 `3×3` GND 过孔阵。
- **根因**：X 向逃逸与 Y 向干道混在同一层，或从 QFN 底部穿过时与散热过孔同行。
- **精确修复**：
  1. 将外围长信号干道干净拆分为 **`B.Cu` 与 `In2.Cu` 双层通道**，同层相邻干道间距 `>= 0.47 mm`（`0.15 mm` 线宽 + `0.25 mm` 过孔半径 + `0.07 mm` 余量）。
  2. 不要从 QFN 散热焊盘 GND 过孔行内部穿线，从孔阵上方或下方空隙绕过。
  3. 保持 `In1.Cu` 为**完整连续 `GND` 参考平面**（仅在全 4 层天线净空区内挖空）。

---

## 4. 原理图与 ERC（`kicad-cli sch erc`）

### 4.1 电源符号上出现竖向重叠引脚文字（`+3V3`、`GND`、`PWR_FLAG`）
- **现象**：原理图中的电源箭头和接地三角旁边出现竖着叠在一起的引脚号 `1` 和引脚名 `GND`/`+3V3`。
- **根因**：`power:*` 库符号定义中的 `pin_names` 和 `pin_numbers` 默认未隐藏。
- **精确修复**：为所有 `power:*` 符号设置 `(pin_numbers hide)` 与 `(pin_names (offset 0) hide)`，并在画布上隐藏 `LCSC` / `MPN` 属性文本（保留在数据中供导出 BOM）。

### 4.2 `VBUS` 或 `VCC_3V3` 报 ERC `pin_not_driven` / `power_pin_not_driven`
- **现象**：`kicad-cli sch erc` 提示 MCU/LDO/USB 接口的电源输入脚未驱动。
- **根因**：接插件（如 USB-C `VBUS`/`GND`）为 `passive` 属性而非 `power_out`，或电源网络缺少 `PWR_FLAG`。
- **精确修复**：在独立的干净 ERC 电源标志轨上放置 `power:PWR_FLAG` 并连接至 `GND`、`VBUS`、`VCC_3V3`（不要硬塞在接插件引脚上）。

### 4.3 `kicad-cli sch erc` 报 `加载原理图失败`（脚本生成 `.kicad_sch` 解析失败）
- **现象**：括号数完全匹配，但 KiCad 10 无法加载脚本生成的 `.kicad_sch`。
- **根因**：KiCad 10 `.kicad_sch` 严格要求：1) `(justify center)` 非法，居中对齐必须省略 `justify`；2) 顶层分区框不可用 `(rectangle ...)`（仅 `lib_symbols` 内部可用），必须用闭合 `(polyline ...)`，加粗必须用 `(bold yes)`；3) 每个引脚的 `(name ...)` 与 `(number ...)` 内部均须带 `(effects (font (size 1.27 1.27)))`；4) 仅对无 `power_out` 驱动的网络加 `PWR_FLAG`，若 LDO `VO` 已为 `power_out`，再接 `PWR_FLAG` 会报 `pin_to_pin`。
- **精确修复**：遵守上述 4 条 S-expression 语法规范，居中时省略 `(justify ...)`、顶层方框改用 `(polyline ...)`。
