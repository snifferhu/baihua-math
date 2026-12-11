#!/usr/bin/env python3
"""C 阶段整链检查：图生成/图册一致/单元清单/模板/确认/元信息。

用法：python3 理论/图纸/scripts/check_all.py
"""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve()
ROOT = HERE
for p in [HERE] + list(HERE.parents):
    if (p / '理论/约束').is_dir():
        ROOT = p
        break

SPEC = ROOT / '理论/图纸/图规范-v1.6.md'
SRC = ROOT / '理论/图纸/正本'
TPL = ROOT / '理论/图纸/模板/逐个'
BOOK = ROOT / '理论/图纸/图册-v1.0.md'
CONFIRM = SRC / '表单元确认.md'
META = ROOT / '理论/约束/模板元信息-v1.0.md'

checks = []


def add(name, ok, detail=''):
    checks.append((name, ok, detail))
    print('[' + ('PASS' if ok else 'FAIL') + '] ' + name + ((' ｜ ' + detail) if detail else ''))


def norm_id(raw):
    m = re.fullmatch(r'D(\d+)', raw.strip())
    return int(m.group(1)) if m else None


def spec_forms():
    text = SPEC.read_text(encoding='utf-8')
    m = re.search(r'### 形式\n(.*?)(?=\n### )', text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 2 and norm_id(cells[0]) is not None:
            out[norm_id(cells[0])] = cells[1]
    return out


# 1 图生成/字段
r = subprocess.run([sys.executable, str(ROOT / '理论/图纸/scripts/regen.py'), '--check'],
                   capture_output=True, text=True)
add('图生成/字段', r.returncode == 0, '' if r.returncode == 0 else '见 regen --check')

# 2 图册一致
r = subprocess.run([sys.executable, str(ROOT / '理论/图纸/scripts/regen.py'), '--check-book'],
                   capture_output=True, text=True)
add('图册（正本→图册）', r.returncode == 0 and 'PASS' in r.stdout, '' if r.returncode == 0 else '跑 --book 重生成')

# 3 规范形式表：22 单元 D0–D18＋D20/D21/D22（D19 废弃）
forms = spec_forms()
VALID = set(range(19)) | {20, 21, 22}
add('图规范形式表 22 单元', set(forms) == VALID, '实得 ' + str(sorted(forms)))

# 4 模板目录：22 个，D19 不在
dirs = set()
for p in TPL.glob('D*'):
    if p.is_dir():
        n = norm_id(p.name[:3].replace('-', ''))
        if n is None:
            m = re.match(r'D(\d+)', p.name)
            n = int(m.group(1)) if m else None
        if n is not None:
            dirs.add(n)
add('模板目录 D0–D18＋D20/D21/D22', dirs == VALID, '实得 ' + str(sorted(dirs)))

# 5 正本图文件 = 非表单元
fig_ids = {k for k, v in forms.items() if v != '表'}
src_ids = set()
for p in SRC.glob('D*.md'):
    n = norm_id(p.name.split('-')[0])
    if n is not None:
        src_ids.add(n)
add('正本图文件 = 非表单元', src_ids == fig_ids, '图正本 ' + str(sorted(src_ids)) + ' / 非表 ' + str(sorted(fig_ids)))

# 6 表单元确认覆盖所有表单元
table_ids = {k for k, v in forms.items() if v == '表'}
conf = set()
if CONFIRM.exists():
    for line in CONFIRM.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 4 and norm_id(cells[0]) is not None:
            conf.add(norm_id(cells[0]))
add('表单元确认覆盖', conf == table_ids, '确认 ' + str(sorted(conf)) + ' / 表 ' + str(sorted(table_ids)))

# 7 D19 归档/废弃
meta = META.read_text(encoding='utf-8')
d19_ok = ('| D19 |' in meta and '废弃' in meta and
          (ROOT / '理论/图纸/history/D19-辅助规划功能模块/模板.md').exists())
add('D19 归档/废弃', d19_ok)

# 8 图册存在
add('图册存在', BOOK.exists())

# 9 交付物模板结构
r = subprocess.run([sys.executable, str(ROOT / '理论/交付/scripts/check_templates.py')],
                   capture_output=True, text=True)
add('交付物模板结构', r.returncode == 0, '' if r.returncode == 0 else '见 模板检查报告.md')

# 10 方案模板分级（试点）
r = subprocess.run([sys.executable, str(ROOT / '理论/交付/scripts/check_profiles.py')],
                   capture_output=True, text=True)
add('方案模板分级（试点）', r.returncode == 0, '' if r.returncode == 0 else '见 试点/方案模板分级-检查报告.md')

bad = [c for c in checks if not c[1]]
print('')
print('共 ' + str(len(checks)) + ' 项，PASS ' + str(len(checks) - len(bad)) + '，FAIL ' + str(len(bad)))
sys.exit(1 if bad else 0)
