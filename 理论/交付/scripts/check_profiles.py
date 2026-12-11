#!/usr/bin/env python3
"""方案交付物分级模板（L1 / L2 / L3）检查；L0 并入 L1、L4 并入 L3；验证档按设计规范映射。"""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve()
ROOT = HERE
for p in [HERE] + list(HERE.parents):
    if (p / '理论/约束').is_dir():
        ROOT = p
        break

TPL = ROOT / '理论/交付/模板'
OUT = ROOT / '理论/交付/试点'
FILES = {
    'L1': {'file': '方案交付物模板-L1.md', 'level': 'L1', 'verify': '轻'},
    'L2': {'file': '方案交付物模板-L2.md', 'level': 'L2', 'verify': '中'},
    'L3': {'file': '方案交付物模板-L3.md', 'level': 'L3', 'verify': '重'},
}
CORE_PREFIX = ['1.2', '2 ', '3 ', '4 ', '5 ', '6 ']
EXTRA = {
    'L1': ['7 变化表', '9 可划面（简表）', '10 未决/待划', '11 否决记录（简表）'],
    'L2': ['7 变化表', '9 多轴', '10 可划面六项', '11 设计级别', '12 质量门', '13 未决/待划', '14 否决记录'],
    'L3': ['7 变化表', '9 多轴', '10 可划面六项', '11 设计级别', '12 质量门', '12.5 验证门 / 证据', '13 未决/待划', '14 否决轨迹 / 再肯定', '图（关系图'],
}
checks = []


def add(name, ok, detail=''):
    checks.append((name, ok, detail))
    print('[' + ('PASS' if ok else 'FAIL') + '] ' + name + ((' ｜ ' + detail) if detail else ''))


def headings(text):
    return [h.strip() for h in re.findall(r'^#{2,3} (.+)$', text, re.M)]


for key, meta in FILES.items():
    path = TPL / meta['file']
    add(key + ' 模板存在', path.exists())
    if not path.exists():
        continue
    t = path.read_text(encoding='utf-8')
    heads = headings(t)
    m = re.match(r'^---\n(.*?)\n---', t, re.S)
    fm = m.group(1) if m else ''
    add(key + ' 复杂度标记', ('design_level: ' + meta['level']) in fm)
    add(key + ' 阶段', 'stage: 方案' in fm)
    add(key + ' 占位', ('{{LEVEL}}' in t and '{{VERIFY}}' in t))
    add(key + ' 无旧档残留', ('默认验证档' not in t and 'verify_default' not in t and '展示档' not in t and 'profile:' not in t))
    add(key + ' 适用定义', ('## 适用定义（本模板）' in t and
                            ('适用：复杂度 ' + meta['level'] + '＋验证档' + meta['verify'] + '（按设计规范映射）') in t))
    add(key + ' 复杂度触发', ('复杂度触发：' + meta['level'] + '；验证档按设计规范映射＝' + meta['verify']) in t)
    add(key + ' 图表选择', ('图表选择：' in t and '- 表（' in t and '- 图（' in t))
    miss_core = [p for p in CORE_PREFIX if not any(h.startswith(p) for h in heads)]
    add(key + ' 核心节', not miss_core, '缺 ' + ','.join(miss_core) if miss_core else '')
    miss_extra = [x for x in EXTRA[key] if not any(h.startswith(x) for h in heads)]
    add(key + ' 级别节', not miss_extra, '缺 ' + '；'.join(miss_extra) if miss_extra else '')
    if key == 'L1':
        heavy = [x for x in ['12.5 验证门', '否决轨迹', '图（关系图'] if any(h.startswith(x) for h in heads)]
        add('L1 未装重内容', not heavy, '含 ' + '；'.join(heavy) if heavy else '')
    if key == 'L2':
        heavy = [x for x in ['12.5 验证门', '否决轨迹'] if any(h.startswith(x) for h in heads)]
        add('L2 未装重内容', not heavy, '含 ' + '；'.join(heavy) if heavy else '')
    if key == 'L3':
        add('L3 不降档', ('不降档' in t) and ('L3（含架构 L4）' in t or '含架构' in t))

bad = [c for c in checks if not c[1]]
OUT.mkdir(parents=True, exist_ok=True)
REPORT = OUT / '方案模板分级-检查报告.md'
lines = ['# 方案交付物分级模板（L1 / L2 / L3）检查报告', '',
         '> 来源：理论/交付/模板/方案交付物模板-L1/L2/L3.md；L0 并入 L1、L4 并入 L3；验证档按设计规范映射（轻/中/重）。', '',
         '| 检查 | 结果 | 详情 |', '|---|---|---|']
for n, ok, d in checks:
    lines.append('| ' + n + ' | ' + ('PASS' if ok else 'FAIL') + ' | ' + d + ' |')
lines += ['', '共 ' + str(len(checks)) + ' 项，PASS ' + str(len(checks) - len(bad)) + '，FAIL ' + str(len(bad)), '']
REPORT.write_text('\n'.join(lines), encoding='utf-8')
print('报告：' + str(REPORT.relative_to(ROOT)))
print('共 ' + str(len(checks)) + ' 项，PASS ' + str(len(checks) - len(bad)) + '，FAIL ' + str(len(bad)))
sys.exit(1 if bad else 0)
