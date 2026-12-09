#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按「括号深度」解析 s-expression 文件（.kicad_sch / .kicad_sym / .kicad_pcb 等）。

为什么必须自己写：多数 EDA 的原理图**没有官方 Python API**，只能做文本级手术。
而这类文件常用**扁平缩进**（所有嵌套层只缩进固定宽度），
**任何"按缩进判断父子关系"的解析器都是错的** —— 会把子节点当成兄弟节点，
于是永远取不到内层字段（典型症状：用已知正确的数据去标定，命中率 0/50）。

本模块只依赖标准库，不依赖任何 EDA 运行时，可直接复用。

核心 API
--------
children(text, start, end)     遍历 [start, end) 内的**直接子形式** → (name, s, e)
                               （只返回以 '(' 开头的体，不返回裸原子）
walk(text)                     生成器，深度优先遍历所有**形式** → (depth, name, s, e)
match_paren(text, i, end)      返回与 text[i]=='(' 配对的 ')' **之后**的索引
find_first(text, name, ...)    找第一个名为 name 的子形式 → (s, e) 或 None
find_all(text, name, ...)      同上，返回全部
name_and_args(text, s, e)      取**形式自己**的名字与其平铺值 → (name, [args...])
atoms(text, start, end)        取区间内的平铺原子（含名字）→ 'a', '1', '2' ...
get_value(text, s, e, key)     取**子形式** key 的第一个原子值 → str 或 None
get_list(text, s, e, key)      取**子形式** key 的全部原子值 → [str, ...]
get_field(text, s, e, field)   取 (property "Field" "Value") 的 Value
replace_range(text, s, e, new) 用 new 替换 [s, e)（手术用；配合快照与复核）
node_text(text, s, e)          节点原文
strip_parens_ok(text)          整份文本括号是否配平

约定
----
* 一个"节点"= `(name ... )`，其中 name 是紧随 '(' 的第一个 token。
* 字符串 "..." 内的括号/分号**不参与**结构解析；支持 \" 与 \\ 转义。
* 不修改文件；所有函数都是纯函数，输入输出都是 str。

用法示例
--------
    src = open(p, encoding='utf-8').read()
    for name, s, e in children(src, 0, len(src)):
        if name != 'symbol':
            continue
        nm = get_value(src, s, e, 'symbol')      # 符号名
        for cname, cs, ce in children(src, s, e):
            if cname == 'pin':
                num = get_value(src, cs, ce, 'number')
                at = get_list(src, cs, ce, 'at')  # [x, y, rot]
"""

from typing import Iterator, List, Optional, Tuple

_WS = ' \t\r\n'


def _skip_ws(text: str, i: int, end: int) -> int:
    while i < end and text[i] in _WS:
        i += 1
    return i


def match_paren(text: str, i: int, end: int) -> int:
    """text[i] 必须是 '('。返回配对的 ')' 之后的索引。字符串内的括号被正确跳过。"""
    if text[i] != '(':
        raise ValueError('match_paren: 位置 %d 不是 "("' % i)
    depth = 0
    while i < end:
        c = text[i]
        if c == '"':
            i += 1
            while i < end:
                if text[i] == '\\':
                    i += 2
                    continue
                if text[i] == '"':
                    break
                i += 1
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError('match_paren: 括号不配平（起点 %d）' % i)


def children(text: str, start: int, end: int) -> Iterator[Tuple[str, int, int]]:
    """遍历 [start, end) 内的**直接子形式** → (形式名, 起始索引, 结束索引[不含])。

    只返回以 '(' 开头的**形式**（form），不返回裸原子。
    例：对 `(at 1.5 2.5 90)` 的**内部区间**调用，返回 `('at', ...)` 一个形式，
        而不是 `at / 1.5 / 2.5 / 90` 四个 token。

    ⚠ 若把裸原子也当子节点返回，会把节点**自己的名字**变成它的"子节点"，
      使遍历计数翻倍、层级判断出错。需要平铺取值时用 `atoms()`。
    """
    i = start
    while i < end:
        c = text[i]
        if c in _WS:
            i += 1
            continue
        if c == '(':
            e = match_paren(text, i, end)
            j = _skip_ws(text, i + 1, e)
            k = j
            while k < e and text[k] not in _WS + '()':
                k += 1
            yield text[j:k], i, e
            i = e
            continue
        if c == ')':
            # 区间末端出现了多余的 ')' —— 视为"本层已结束"，停止扫描而不是抛异常。
            # （常见误用：把**节点自身**的区间 (s, e) 当成了内部区间 (s+1, e-1)。
            #   宽容处理可以避免这种误用直接崩掉；整份文件的合法性用 strip_parens_ok 检查。）
            return
        # 裸原子：跳过（用 atoms() 取平铺值）
        j = i
        while j < end and text[j] not in _WS + '()':
            j += 1
        i = j


def atoms(text: str, start: int, end: int) -> Iterator[str]:
    """产出 [start, end) 内的**平铺原子**（跳过括号结构；字符串原样给出）。

    例：对 `(at 1.5 2.5 90)` 的**内部区间**调用 → `at`、`1.5`、`2.5`、`90`。
    """
    yield from _atoms(text, start, end)


def walk(text: str, start: int = 0, end: Optional[int] = None,
         depth: int = 0) -> Iterator[Tuple[int, str, int, int]]:
    """深度优先遍历 → (深度, 节点名, 起始, 结束)。"""
    if end is None:
        end = len(text)
    for name, s, e in children(text, start, end):
        yield depth, name, s, e
        if text[s] == '(':
            yield from walk(text, s + 1, e - 1, depth + 1)


def name_and_args(text: str, s: int, e: int) -> Tuple[Optional[str], List[str]]:
    """返回 **(形式自己的名字, 其后的平铺值)**。

    用于取"节点自身"的名字与直接参数 —— 例如 `(symbol "R" ...)` → `('R', [])`，
    `(at 100 50 0)` → `('at', ['100', '50', '0'])`。

    ⚠ 直接用 `get_value(..., 'symbol')` 取不到节点自己的名字 ——
      `get_value` 找的是**子形式**，而节点名字不是它的子节点。
    """
    vals = list(_atoms(text, s + 1, e - 1))
    return (vals[0] if vals else None), vals[1:]


def interior_of(s: int, e: int) -> Tuple[int, int]:
    """把"节点区间 (s, e)"转成"内部区间 (s+1, e-1)"。

    ⚠ 这是个高频误用点：`children/find_first/find_all` 的区间语义是
      **不包含外层括号的内部区间**。直接把节点的 (s, e) 传进去，
      会把整个节点当成它的第一个（也是唯一）子节点，于是**永远找不到内层形式**。
      凡是"要把某个已定位节点的内部再往下找"，一律用本函数。
    """
    return s + 1, e - 1


def node_text(text: str, s: int, e: int) -> str:
    return text[s:e]


def find_first(text: str, name: str, start: int = 0,
               end: Optional[int] = None) -> Optional[Tuple[int, int]]:
    """找第一个名为 name 的直接子节点（不递归）。"""
    if end is None:
        end = len(text)
    for n, s, e in children(text, start, end):
        if n == name:
            return s, e
    return None


def find_all(text: str, name: str, start: int = 0,
             end: Optional[int] = None) -> List[Tuple[int, int]]:
    if end is None:
        end = len(text)
    return [(s, e) for n, s, e in children(text, start, end) if n == name]


def _atoms(text: str, start: int, end: int) -> Iterator[str]:
    """产出 [start, end) 内的原子 token（跳过括号结构，但把字符串原样给出）。"""
    i = start
    while i < end:
        c = text[i]
        if c in _WS:
            i += 1
            continue
        if c == '(':
            i = match_paren(text, i, end)
            continue
        if c == '"':
            j = i + 1
            out = []
            while j < end:
                if text[j] == '\\':
                    out.append(text[j:j + 2])
                    j += 2
                    continue
                if text[j] == '"':
                    break
                out.append(text[j])
                j += 1
            yield ''.join(out)
            i = j + 1
            continue
        j = i
        while j < end and text[j] not in _WS + '()"':
            j += 1
        yield text[i:j]
        i = j


def get_list(text: str, s: int, e: int, key: str) -> List[str]:
    """取节点内 `(key a b c ...)` 的**全部原子值**（不含 key 本身）。"""
    if text[s] != '(':
        return []
    for name, cs, ce in children(text, s + 1, e - 1):
        if name == key:
            return list(_atoms(text, cs + 1, ce - 1))[1:]
    return []


def get_value(text: str, s: int, e: int, key: str) -> Optional[str]:
    """取节点内 key 的**第一个**原子值。"""
    vals = get_list(text, s, e, key)
    return vals[0] if vals else None


def get_field(text: str, s: int, e: int, field_name: str) -> Optional[str]:
    """取形如 (property "Field" "Value") 的字段值（按字段名匹配）。"""
    for name, cs, ce in children(text, s + 1, e - 1):
        if name not in ('property', 'field'):
            continue
        vals = list(_atoms(text, cs + 1, ce - 1))[1:]
        if len(vals) >= 2 and vals[0] == field_name:
            return vals[1]
    return None


def strip_parens_ok(text: str) -> bool:
    """整份文本的括号是否配平（⚠ 配平 ≠ 文件合法：缺失必需子节点时也会配平）。"""
    try:
        match_paren(text, _skip_ws(text, 0, len(text)), len(text))
        return True
    except (ValueError, IndexError):
        return False


def replace_range(text: str, s: int, e: int, new: str) -> str:
    """用 new 替换 [s, e)。

    ⚠ 手术纪律（务必遵守）：
      1. 先复制一份快照，改完**重新加载**验证（不要只看括号是否配平）；
      2. 改完做**残留复核**：确认"该没了的确实没了、该有的条数对得上"；
      3. 逐条比对新旧坐标，**不要只比条数**（条数相同也可能整块错位）。
    """
    return text[:s] + new + text[e:]


# --------------------------------------------------------------------- 自检

if __name__ == '__main__':
    SAMPLE = (
        '(kicad_sch\n'
        '  (version 20250114)\n'
        '  (lib_symbols\n'
        '    (symbol "R"\n'
        '      (pin passive line (at 0 3.81 270) (length 1.27)\n'
        '        (name "~" (effects (font (size 1.27 1.27))))\n'
        '        (number "1" (effects (font (size 1.27 1.27)))))\n'
        '      (pin passive line (at 0 -3.81 90) (length 1.27)\n'
        '        (name "~" (effects (font (size 1.27 1.27))))\n'
        '        (number "2" (effects (font (size 1.27 1.27)))))))\n'
        '  (symbol (lib_id "R") (at 100 50 0) (unit 1)\n'
        '    (property "Reference" "R1" (at 102 49 0))\n'
        '    (property "Value" "10k" (at 102 51 0))))\n'
    )
    assert strip_parens_ok(SAMPLE), '括号应配平'

    root = find_first(SAMPLE, 'kicad_sch')
    assert root is not None
    inner = (root[0] + 1, root[1] - 1)
    top = [n for n, s, e in children(SAMPLE, *inner)]
    assert top == ['version', 'lib_symbols', 'symbol'], top

    # 深遍历的层级与数量（关键回归：节点自己的名字不能再被当成子节点）
    names = [n for d, n, s, e in walk(SAMPLE)]
    assert names.count('number') == 2, 'number 形式应恰好 2 个，实际 %d' % names.count('number')
    assert SAMPLE.count('(number') == 2

    # 取值：形式名之后的值不能被算进来
    lb = find_first(SAMPLE, 'lib_symbols', *inner)
    sym = find_all(SAMPLE, 'symbol', lb[0] + 1, lb[1] - 1)[0]
    nm_sym, _ = name_and_args(SAMPLE, sym[0], sym[1])
    assert nm_sym == 'symbol'
    assert list(atoms(SAMPLE, sym[0] + 1, sym[1] - 1))[1] == 'R'   # 节点自己的名字 R
    pin = find_all(SAMPLE, 'pin', sym[0] + 1, sym[1] - 1)[1]
    assert get_value(SAMPLE, pin[0], pin[1], 'number') == '2'
    assert get_list(SAMPLE, pin[0], pin[1], 'at') == ['0', '-3.81', '90']
    nm_at, args_at = name_and_args(SAMPLE, *find_first(SAMPLE, 'at', *interior_of(*pin)))
    assert (nm_at, args_at) == ('at', ['0', '-3.81', '90'])

    inst = [x for x in find_all(SAMPLE, 'symbol', *inner)
            if get_value(SAMPLE, x[0], x[1], 'lib_id')][0]
    assert get_field(SAMPLE, inst[0], inst[1], 'Reference') == 'R1'
    assert get_field(SAMPLE, inst[0], inst[1], 'Value') == '10k'
    assert get_list(SAMPLE, inst[0], inst[1], 'at') == ['100', '50', '0']

    # 含括号的字符串不能被当作结构
    q = '(a (b "x (y) z") (c 1))'
    assert strip_parens_ok(q)
    assert [n for n, s, e in children(q, 1, len(q) - 1)] == ['b', 'c']

    print('sexpr.py 全部自检通过')
