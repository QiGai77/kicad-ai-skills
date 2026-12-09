---
name: pcb-4layer-design
description: 用 tscircuit + KiCad 设计可投板的四层 PCB（STM32 等 MCU 最小系统）。当用户要"画 4 层板 / STM32 最小系统 / 从原理图到 Gerber / 严格控制过孔数量 / 覆铜检查 / DRC 清零"时使用。包含单层优先布线器、真几何校验、覆铜与 netclass 配置、以及 27 条踩坑记录。
---

# 四层 PCB 设计与投板（tscircuit + KiCad）

## 何时用

- 要一块**能直接发给嘉立创/PCBWay**的四层板
- 明确要求"少过孔甚至零过孔"
- 需要同时交付原理图 + PCB + Gerber + DRC/ERC 报告
- 用 MCU（STM32 / RP2040 等）做最小系统

## 核心结论（先看这段）

1. **tscircuit 只用来出封装和网表，不要指望它布线。**
   它的自动布线对电容走线有 1–10mm 的硬限制，超了就**整体跳过布线**；
   手动 `pcbPath` 的坐标系是"anchor 元件局部坐标 + 旋转变换"，极易错。

2. **布线、覆铜、DRC 全部交给 pcbnew 脚本。** 这是唯一能精确控制过孔数量的路径。

3. **零过孔的充要条件是"所有网络在同一层布通"。** 做不到时，按
   `信号 → 电源 → 地` 的顺序决定谁换层，并把每个过孔的必要性写进交付说明。

4. **判定短路必须用 EDA 自己的几何模型**（pcbnew `GetBoundingBox()`），
   栅格近似只能用于搜索。

## 标准流程

### 第 0 步：环境
```bash
node -v && npm -v
export PATH="$PATH:$HOME/.bun/bin"      # tscircuit CLI 依赖 bun
KICAD=/e/kicad/bin                       # 按实际安装盘符改
$KICAD/kicad-cli.exe version
$KICAD/python.exe -c "import pcbnew; print(pcbnew.GetBuildVersion())"
```

### 第 1 步：导入真实封装（不要手搓）
```bash
npx tsci import --jlcpcb --use-exact-footprint C8734   # STM32F103C8T6
npx tsci import --jlcpcb --use-exact-footprint C165948 # USB-C 16P
```
生成 `imports/*.tsx`，里面已含 EsayEDA 的精确焊盘几何与 cadModel。

### 第 2 步：写电路（只写器件 + 连接）
```tsx
<board width="64mm" height="48mm" layers={4} borderRadius="1.5mm">
  <net name="GND" isGroundNet />
  <net name="VDD_3V3" isPowerNet />   // 网络名不能以数字开头
  <STM32F103C8T6 name="U1" pcbX={8} pcbY={0} />
  ...
</board>
```

**关键：用 `<trace from=".U1 > .pin7" to=".R1 > .pin1" />` 做引脚对引脚连接。**
`to="net.X"` 只给单个引脚贴标签，**不会**把多个引脚并成一个网络。

### 第 3 步：导出 KiCad
```bash
npx tsci export index.circuit.tsx -f kicad_pcb -o board.kicad_pcb
npx tsci export index.circuit.tsx -f kicad_sch -o board.kicad_sch
```

### 第 4 步：补 netcode（导出文件里焊盘没有网络）
```python
import pcbnew, json
b = pcbnew.LoadBoard("board.kicad_pcb")
nets = json.load(open("nets.json"))          # {net: ["U1.pin7", ...]}
existing = {n.GetNetname(): n for n in b.GetNetsByNetcode().values()}
for name in nets:
    if name not in existing:
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni); existing[name] = ni
for fp in b.GetFootprints():
    for p in fp.Pads():
        key = f"{fp.GetReference()}.{p.GetNumber()}"
        for n, pins in nets.items():
            if key in pins:
                p.SetNet(existing[n])
b.Save("board_net.kicad_pcb")
```
> 不要 `board.Remove(netinfo)` —— KiCad 10 的 SWIG 绑定会段错误。

### 第 5 步：布线
用 `scripts/kicad_route.py` 的模型，要点：

- **占用模型**：`blocker[layer][cell] = -2(禁布) / -1(空) / net_index(该网络可通行)`
- **escape 必须沿焊盘法线**：密脚封装（0.5mm pitch）不允许斜着出脚
- **A\***：`closed` 集合 + `gScore` 判定；goal 用 3×3 邻域容差
- **后处理简化**：每一段都要用真实几何复核，**不能只看共线**
- **线宽 fallback**：`[标称, 0.40, 0.30, 0.25, 0.20]`，下限与 DRC 最小线宽一致

```python
# 真几何检查（pcbnew 的 bounding box）
def seg_rect_dist(ax, ay, bx, by, r):   # r = {x1,y1,x2,y2}
    # 端点在内 -> 0；否则算线段到四条边的最小距离
    ...
```

### 第 6 步：覆铜
```python
z = pcbnew.ZONE(board)
z.SetLayer(board.GetLayerID("In1.Cu"))
z.SetNetCode(board.GetNetcodeFromNetname("GND"))
poly = z.Outline(); poly.NewOutline()          # ← 必须取 z.Outline() 再改
for px, py in corners: poly.Append(FromMM(px), FromMM(py))
board.Add(z)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
```
**四层叠层**：`F.Cu 信号+GND` / `In1.Cu GND 平面` / `In2.Cu VDD 平面` / `B.Cu 信号+GND`

### 第 7 步：netclass（写在 `.kicad_pro`，不是 `.kicad_pcb`）
```json
"net_settings": {
  "classes": [{"name":"Default","clearance":0.15,"track_width":0.25,...},
              {"name":"POWER","clearance":0.20,"track_width":0.50,...},
              {"name":"USB","clearance":0.12,"track_width":0.20,...}],
  "netclass_assignments": {"USB_DP":"USB", "VDD_3V3":"POWER", ...}
}
```

### 第 8 步：验收
```bash
kicad-cli pcb drc --severity-all --units mm board.kicad_pcb -o drc.rpt
kicad-cli sch erc --severity-all board.kicad_sch -o erc.rpt
```
目标：**0 error**。warning 要逐条解释（off-grid、lib_footprint_issues 通常可接受）。

### 第 9 步：出生产文件
```bash
kicad-cli pcb export gerbers --output fab/ \
  --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts board.kicad_pcb
kicad-cli pcb export drill --output fab/ --format excellon --excellon-units mm board.kicad_pcb
```

## 设计规则（嘉立创四层能力内）

| 项目 | 值 |
|------|----|
| 最小线宽 | 0.15 mm（信号默认 0.20–0.25） |
| 最小间距 | 0.15 mm（密脚区可 0.12） |
| 过孔 | 0.3 钻 / 0.6 盘 |
| 孔到孔 | ≥ 0.25 mm（实际建议 ≥ 0.5） |
| 铜到板边 | 0.30 mm |
| 丝印到焊盘 | 0.15 mm |

## 原理图补救（tscircuit 导出的 sch 没有导线）

tscircuit 的 `kicad_sch` 只有符号没有 connectivity。补救：

1. 解析 `lib_symbols` 里每个 symbol 的 `(pin ... (at x y ang) (length L) (number N))`
2. 解析实例 `(symbol (lib_id "...") (at X Y ROT) ... (property "Reference" "U1"))`
3. 全局引脚位置 = `(X,Y) + R(ROT) · (px, -py)`  ← 注意 KiCad 原理图 Y 轴向下
4. 在每个引脚位置插入 `(global_label "NET" ...)`

**坑**：`(pin ... (at ...))` 的 `at` 就是电气连接点，**不要再沿角度加 `length`**。

## 最常犯的 6 个错

1. **简化路径时不做碰撞校验** → 斜线切穿焊盘（必查）
2. **把本网络焊盘也当障碍** → 起点永远出不来
3. **`to="net.X"` 当网络合并用** → 网表全错
4. **netclass 写进 `.kicad_pcb`** → 加载后失效
5. **`zone.Outline()` 前用了游离的 SHAPE_POLY_SET** → 覆铜是空的
6. **缝合孔同网络不查间距** → hole_to_hole 爆表

## 过孔最小化策略

1. 全网络先在 F.Cu 尝试；
2. 失败则逐级降线宽（到 0.20mm）再试；
3. 仍失败时判断该网络能否走内层平面（GND/电源）——**平面连接不算过孔**；
4. 最后才用 B.Cu + 2 个过孔，并记录理由。

本项目的实际结果是：260 段走线 / 47 过孔（其中 43 个是电源平面缝合孔，4 个是信号换层）。

## 交付物清单

- [ ] `.kicad_sch`（ERC 0 error）
- [ ] `.kicad_pcb`（DRC 0 error）
- [ ] `.kicad_pro`（含 netclass）
- [ ] `gerbers/`（10 层文件 + .drl）
- [ ] DRC / ERC 报告
- [ ] 3D 渲染图（`kicad-cli pcb render`）
- [ ] 过孔清单 + 每个过孔的理由
