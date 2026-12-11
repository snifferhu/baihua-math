#!/usr/bin/env python3
"""交付物模板结构检查：正本 schema vs 模板 vs 新建交付物.py。

用法：python3 理论/交付/scripts/check_templates.py
报告：理论/交付/模板检查报告.md
"""
from pathlib import Path
import importlib.util
import re
import subprocess
import sys

HERE = Path(__file__).resolve()
ROOT = HERE
for p in [HERE] + list(HERE.parents):
    if (p / '理论/约束').is_dir():
        ROOT = p
        break

SCHEMA = ROOT / '理论/交付/正本/模板结构.md'
TPL = ROOT / '理论/交付/模板'
GEN = ROOT / '理论/交付/新建交付物.py'
REPORT = ROOT / '理论/交付/模板检查报告.md'
HEAD = ['id', 'type', 'version', 'status', 'source', 'owner', 'created', 'evidence', 'next', 'not_do']
FIELDS = ['模板文件', '交付物类型', '等级', '前缀', 'owner', 'next', '目录', '占位符', '必填节', '命名规则', '输出规格', '状态链', '填写规格']

checks = []


def add(name, ok, detail=''):
    checks.append((name, ok, detail))
    print('[' + ('PASS' if ok else 'FAIL') + '] ' + name + ((' ｜ ' + detail) if detail else ''))


def tables(text):
    rows, header = [], None
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith('|'):
            continue
        cells = [c.strip() for c in s.strip('|').split('|')]
        if all(set(c) <= set('-: ') for c in cells):
            continue
        if header is None:
            header = cells
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def section_body(text, head):
    m = re.search(r'^(#{2,3}) ' + re.escape(head) + r'\s*$', text, re.M)
    if not m:
        return ''
    level = len(m.group(1))
    start = m.end()
    rest = text[start:]
    for nm in re.finditer(r'^(#{2,3}) (.+)$', rest, re.M):
        if len(nm.group(1)) <= level:
            return rest[:nm.start()].strip()
    return rest.strip()


def index_header(text):
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if 'id' in cells and '文件' in cells:
            return cells
    return []


schema = tables(SCHEMA.read_text(encoding='utf-8'))
add('正本 schema 七行', len(schema) == 7, '实得 ' + str(len(schema)))

# 生成器读正本 schema
spec = importlib.util.spec_from_file_location('newfile', GEN)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
gen_schema = mod.load_schema()
add('生成器类型与 schema 一致', set(gen_schema) == {r['交付物类型'] for r in schema}, '生成器 ' + str(sorted(gen_schema)))

for row in schema:
    name = row['模板文件']
    f = TPL / name
    t = f.read_text(encoding='utf-8') if f.exists() else ''
    add(name + ' 存在', f.exists())
    if not f.exists():
        continue
    # 交付物头十字段
    m = re.match(r'^---\n(.*?)\n---', t, re.S)
    keys = []
    if m:
        keys = [line.split(':', 1)[0].strip() for line in m.group(1).splitlines() if ':' in line]
    missing = [k for k in HEAD if k not in keys]
    add(name + ' 交付物头十字段', not missing, '缺 ' + ','.join(missing) if missing else '')
    # 占位符
    got = set(re.findall(r'\{\{([A-Z_]+)\}\}', t))
    want = set(re.findall(r'\{\{([A-Z_]+)\}\}', row['占位符']))
    add(name + ' 占位符', got == want, '实得 ' + ','.join(sorted(got)))
    # 必填节
    heads = set(re.findall(r'^#{2,3} (.+)$', t, re.M))
    need = [x.strip() for x in row['必填节'].split('；') if x.strip()]
    miss = [x for x in need if x not in heads]
    add(name + ' 必填节', not miss, '缺 ' + '；'.join(miss) if miss else '')
    # 内容质量：必填节非空 + 标题占位 + 交付物头值非空
    empty = [x for x in need if section_body(t, x) == '']
    add(name + ' 必填节非空', not empty, '空 ' + '；'.join(empty) if empty else '')
    add(name + ' 标题占位', ('# ' in t and '{{TITLE}}' in t))
    vals = {}
    if m:
        for line in m.group(1).splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                vals[k.strip()] = v.strip()
    empty_vals = [k for k in HEAD if k != 'evidence' and not vals.get(k)]
    add(name + ' 交付物头值非空', not empty_vals, '空 ' + ','.join(empty_vals) if empty_vals else '')
    # 任务交付物：任务索引 + 需求/场景索引 + 任务细节块
    if row['交付物类型'] == '任务':
        add(name + ' 任务细节块', re.search(r'^#### T\d+ ', t, re.M) is not None)
        fields = ['对应需求 id', '对应场景 id', '为什么做', '完成定义', '范围', '不做', '施工步骤', '接口', '契约', '验收场景', '回滚', '依赖', '未决', '状态', '证据']
        miss_fields = [f for f in fields if f not in t]
        add(name + ' 任务细节字段', not miss_fields, '缺 ' + '；'.join(miss_fields) if miss_fields else '')
        add(name + ' 需求/场景索引', ('### 9.1 需求/场景索引' in t and 'R1' in t and 'S1' in t))
        add(name + ' 任务索引列', ('| id | 标题 | 需求 id | 场景 id | 状态 | 依赖 | 验收结论 | 证据 |' in t))

    # 裁决/回执/台账/闭环字段
    add(name + ' 裁决表字段', all(x in t for x in ['要裁什么（对象＋动作）', '为什么现在裁（不裁卡在哪）', '不裁会怎样（具体后果）', '默认（不裁时怎么办）', '裁决记录（谁/何时/原话）']))
    add(name + ' 确认单字段', all(x in t for x in ['确认单落点', '确认单号', '会话 id', '当前 agent', '历史']))
    add(name + ' 闭环检查', (('## 4 推进台账' in t or '## 0.5 推进台账' in t) and ('## 5 闭环检查' in t or '## 0.6 闭环检查' in t)))
    add(name + ' 确认单模板', ('接收确认单模板.md' in t))
    # 填写规格：多值字段不得用分号串；复合标签必须拆
    import re as _re
    multi_bad = _re.findall(r'\|\s*(来料|约束/契约|事实源|证据|依赖|未决|范围|接口|契约|状态)\s*\|[^|]*[；;][^|]*\|', t)
    add(name + ' 多值不串号', not multi_bad, '分号串 ' + ','.join(multi_bad[:3]) if multi_bad else '')
    compound_bad = _re.findall(r'\|\s*(范围\s*/\s*不做|接口\s*/\s*契约|依赖\s*/\s*未决|状态\s*/\s*证据|对应需求\s*/\s*场景)\s*\|', t)
    add(name + ' 复合字段已拆', not compound_bad, '未拆 ' + ','.join(compound_bad[:3]) if compound_bad else '')

    # 生成器读 schema 对齐（按类型＋等级）
    ty = row['交付物类型']
    try:
        g = mod.config_for(ty, row.get('等级', '—'))
    except SystemExit as e:
        g = None
        add(name + ' 生成器对齐', False, str(e))
    if g is not None:
        ok = (g.get('prefix') == row['前缀'] and g.get('owner') == row['owner'] and
              g.get('next') == row['next'] and g.get('folder') == row['目录'] and
              g.get('template') == name)
        add(name + ' 生成器对齐', ok, '' if ok else '生成器 schema 不一致')

# 生成器 dry-run 命名
for row in schema:
    ty = row['交付物类型']
    lv = row.get('等级', '—')
    cmd = [sys.executable, str(GEN), ty, '自检', '--dry-run']
    if lv in ('L1', 'L2', 'L3'):
        cmd += ['--level', lv]
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    pth = Path(out) if out else Path('')
    pat = re.compile(r'^' + re.escape(row['前缀']) + r'-[A-Z]+-\d{8}-\d{2}-' + re.escape(ty) + r'\.md$')
    ok = r.returncode == 0 and bool(pat.match(pth.name)) and pth.parent.name == row['目录']
    add(ty + ' 生成器 dry-run 命名', ok, '' if ok else ('输出 ' + out))

# 交付物索引一致性
IDX = ROOT / '理论/交付/索引.md'
if IDX.exists():
    it = IDX.read_text(encoding='utf-8')
    cols = index_header(it)
    need_cols = ['id', '类型', '等级', '状态', '标题', 'owner', 'next', '文件']
    add('交付物索引表头', all(c in cols for c in need_cols), '实得 ' + ','.join(cols))
    prefix_by_type = {'需求': 'R', '方案': 'D', '任务': 'T', '复核': 'V', '否决记录': 'C'}
    bad_rows = []
    for row in tables(it):
        fp = row.get('文件', '')
        rid = row.get('id', '')
        if fp and not ((ROOT / fp).exists() or (ROOT / '理论/交付' / fp).exists()):
            bad_rows.append(fp + ' 不存在')
        ty = row.get('类型', '')
        if rid and ty in prefix_by_type and not rid.startswith(prefix_by_type[ty] + '-'):
            bad_rows.append(rid + ' 前缀与类型不符')
        lv = row.get('等级', '')
        if lv not in ('—', 'L1', 'L2', 'L3'):
            bad_rows.append(rid + ' 等级非法：' + lv)
    add('交付物索引条目一致', not bad_rows, '；'.join(bad_rows) if bad_rows else '')
else:
    add('交付物索引存在', False)

bad = [c for c in checks if not c[1]]
lines = ['# 交付物模板检查报告', '',
         '> 来源：理论/交付/正本/模板结构.md；模板：理论/交付/模板/；生成器：理论/交付/新建交付物.py',
         '> 机器只验结构/占位符/命名对齐；内容质量由人审。', '',
         '| 检查 | 结果 | 详情 |', '|---|---|---|']
for n, ok, d in checks:
    lines.append('| ' + n + ' | ' + ('PASS' if ok else 'FAIL') + ' | ' + d + ' |')
lines += ['', '共 ' + str(len(checks)) + ' 项，PASS ' + str(len(checks) - len(bad)) + '，FAIL ' + str(len(bad)), '']
REPORT.write_text('\n'.join(lines), encoding='utf-8')
print('报告已写：' + str(REPORT.relative_to(ROOT)))
print('共 ' + str(len(checks)) + ' 项，PASS ' + str(len(checks) - len(bad)) + '，FAIL ' + str(len(bad)))
sys.exit(1 if bad else 0)
