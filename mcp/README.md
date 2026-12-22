# KiCad 质量检查

[返回首页](../README.md) · [完整工程复核](../tools/README.md)

以下命令从仓库根目录运行。`kicad-quality/` 存放服务端代码和几何预检规范，`examples/` 存放客户端配置模板。

## 直接检查 ERC 和 DRC

需要 Python 3.11+ 和支持 JSON 报告与原理图一致性检查的 [KiCad CLI](https://docs.kicad.org/10.0/en/cli/cli.html)。以下命令无需安装 MCP。把 `./project` 换成工程目录，把文件名换成相对该目录的路径。若找不到 `kicad-cli`，可追加 `--cli "可执行文件完整路径"` 或设置 `KICAD_CLI`。

```bash
python mcp/kicad-quality/server.py --root ./project --erc board.kicad_sch
python mcp/kicad-quality/server.py --root ./project --drc board.kicad_pcb
```

检查前保存工程并更新铺铜。DRC 同时检查同目录同名的根原理图。工具不传 `--save-board`，KiCad 运行时可能更新本地状态文件 `.kicad_prl`。需要原目录完全不变时请在工程副本上运行。

| ERC / DRC 退出码 | JSON 结果 | 含义 |
| --- | --- | --- |
| 0 | `ok=true`，`clean=true` | 已完成，报告中没有条目 |
| 1 | `ok=true`，`clean=false` | 已完成，有错误、警告、排除项、未连接或图板差异 |
| 2 | `ok=false`，`clean=false` | 检查未完成或结果无法确认，查看 `error` 和可用的诊断输出 |

- DRC 应先看 `parity_checked`。仅有空的 `schematic_parity` 列表无法证明执行过一致性检查。若缺少原理图或 KiCad 向标准错误流写入诊断信息，工具保守地标为未确认，能解析的部分计数仍会返回。
- `errors` 只统计未排除的错误。各组 `count` 和 `by_severity` 保留原始统计，`excluded` 单列排除数。若 KiCad 提供了忽略规则，可在 `ignored_checks` 查看。样例最多 50 条。
- [几何预检](kicad-quality/SCHEMA.md)另用 `--audit manifest.json`，沿用退出码 0（预检通过）和 2（阻断）。所有检查都不能替代工程目检与生产审核。

## 连接 MCP 客户端

```bash
python -m pip install -r mcp/kicad-quality/requirements.txt
```

将 [JSON 示例](examples/mcp_config.example.json) 中的 `kicad-quality` 或 [Codex TOML 示例](examples/codex-quality.example.toml) 合并到客户端配置。把占位符换成绝对路径，使用安装了依赖的 Python 解释器。JSON 中另一个 `kicad` 服务需要独立安装的 Node.js 项目，仅使用质量检查时可省略。连接后运行 `quality_doctor` 核对工程根目录和 CLI 版本。
