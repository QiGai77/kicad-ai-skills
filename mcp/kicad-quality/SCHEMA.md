# 几何预检输入契约 v1

这不是 `.kicad_sch` / `.kicad_pcb` 的替代格式，而是完整原生几何提取器应输出的中间格式。原型不包含该提取器。

```json
{
  "schema_version": 1,
  "units": "mm",
  "geometry_source": "verified_conservative_envelopes",
  "sources": { "board.kicad_sch": "<实际SHA-256>" },
  "spaces": ["sch:/root-instance"],
  "clearance_mm": 0.5,
  "objects": [
    {"id": "uuid:R1.reference", "space": "sch:/root-instance", "kind": "text", "bbox": [10, 10, 12, 11]},
    {"id": "uuid:R1.value", "space": "sch:/root-instance", "kind": "text", "bbox": [15, 10, 18, 11]}
  ],
  "coverage": {
    "sch:/root-instance": {
      "domain": "schematic",
      "complete": true,
      "unknowns": [],
      "categories": ["symbols", "fields", "labels", "pin_text", "free_text", "wires", "sheet_graphics"],
      "expected_count": 2,
      "expected_ids": ["uuid:R1.reference", "uuid:R1.value"]
    }
  }
}
```

这是字段示意，不是真实电路证据。不能复制示意中的 complete/count 作为完整性证明。

## 字段含义

- `sources`：工程、所有子页、规则及影响几何的库文件等真实输入哈希。文件必须位于配置 root 内；项目外库应先复制成项目固定版本再纳入。不能遗漏决定结果的输入。
- `spaces`：每个层级页实例及 PCB 面的唯一空间 ID。正反面应分别建空间；此服务不处理三维或通孔跨面机械干涉。
- `bbox`：`[xmin,ymin,xmax,ymax]`，mm 世界坐标，已应用镜像、旋转、平移、文字对齐及笔画宽度。必须包住真实渲染轮廓，不接受字符数估计。
- `kind`：body / text / wire / courtyard / silk / mask / keepout。所有需要比较的可见字段、网络标签与位号均映射为 text；阻焊开窗映射为 mask。
- `id`：全局唯一，层级复用时加入实例路径；同一器件 Reference 和 Value 必须是不同对象。
- `expected_ids`：独立遍历得到的应检查对象清单，而不是复制已提取对象的 ID 列表来宣称完整。
- `categories`：`schematic` 必须含例子中的 7 项；`pcb` 必须含 bodies、courtyards、footprint_text、board_text、silkscreen、mask_openings、keepouts。
- `complete` / `unknowns`：必须是 true / []；不支持的几何、字体、变换或缺库必须进入 unknowns。
- `clearance_mm`：一次审计的单一非负间距；盒间欧氏最短距离小于或等于它即为冲突。边界接触也保守阻断。正式类型特定规则需扩展实现。

## 正常接触与误报

本原型没有对象对豁免机制，避免把真实文字遮挡直接忽略。合法引脚端点、标签锚点、符号内部布局必须由上游完整几何/语义提取器正确区分并保留审计记录。输入通常需把电连接点与文本笔画分别表示。

旋转文字的 AABB、斜线的 AABB 可能相交但真实笔画不相交；当前结果仍为 BLOCKED，需后续精确碰撞引擎复核，而不是缩小包围盒。

## 返回值

- `geometry_clear`：提交的包围盒是否通过预检。
- `status`：BLOCKED 或 GEOMETRY_PREFLIGHT_CLEAR。
- `conflicts`：两个对象 ID、空间、种类、原始盒和盒间距离。
- `errors`：结构、覆盖或文件哈希问题；错误输入不进入碰撞计算。
- `checked_pairs`：X 方向广相位筛选后实际比较的候选对数量，不是全组合数量。
- `release_allowed`：始终为 false。输入声明没有独立可信验证，且无电气/视觉/生产放行逻辑。

JSON 最大 16 MiB、对象最多 10000 个。重复 JSON 键、NaN/Infinity、路径越界、空对象、空覆盖和过期源文件均拒绝通过。
