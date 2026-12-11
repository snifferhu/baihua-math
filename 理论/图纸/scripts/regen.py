#!/usr/bin/env python3
"""正本→Mermaid 生成与验收（B：D17/D18 + D0/D1/D4/D5）。

用法：
  python3 理论/图纸/scripts/regen.py --check     # 生成并与模板比对；不写文件
  python3 理论/图纸/scripts/regen.py --write     # 把生成结果写回模板 §2（谨慎）
  python3 理论/图纸/scripts/regen.py --report    # 写 理论/图纸/正本/生成报告.md
"""
from pathlib import Path
import argparse
import datetime
import re
import sys

HERE = Path(__file__).resolve()
ROOT = HERE
for p in [HERE] + list(HERE.parents):
    if (p / '理论/约束').is_dir():
        ROOT = p
        break

SRC = ROOT / '理论/图纸/正本'
TPL = ROOT / '理论/图纸/模板/逐个'
BOOK = ROOT / '理论/图纸/图册-v1.0.md'
FORM = {'D01': '表+辅图', 'D03': '图', 'D04': '图', 'D05': '表+辅图', 'D07': '图', 'D14': '表+辅图', 'D15': '表+辅图', 'D17': '图', 'D18': '图', 'D20': '图', 'D21': '图', 'D22': '图+表'}
TABLE_UNITS = [('D0','init 层级缺口','D00-init层级缺口'),('D2','分层架构','D02-分层架构'),('D6','否决记录流','D06-否决记录流'),('D8','验证门决策','D08-验证门决策'),('D9','责任边界','D09-责任边界'),('D10','交付物依赖/版本','D10-交付物依赖版本'),('D11','数据/记录流','D11-数据记录流'),('D12','模板结构','D12-模板结构'),('D13','版本/证据','D13-版本证据'),('D16','物理/目录视图','D16-物理目录视图')]
FIGS = {
    'D01': ('D1 系统上下文', 'D01-系统上下文', 'flow'),
    'D03': ('D3 模块/功能树＋主责能力', 'D03-模块功能树', 'flow'),
    'D04': ('D4 状态流转', 'D04-状态流转', 'state'),
    'D05': ('D5 交付物生命周期', 'D05-交付物生命周期', 'flow'),
    'D07': ('D7 入口判别树', 'D07-入口判别树', 'flow'),
    'D14': ('D14 全生命周期闭环', 'D14-全生命周期闭环', 'flow'),
    'D15': ('D15 系统内数据流转', 'D15-系统内数据流转', 'flow'),
    'D17': ('D17 概念数据模型（ER）', 'D17-概念数据模型', 'er'),
    'D18': ('D18 人机交互', 'D18-人机交互', 'seq'),
    'D20': ('D20 运行时状态机', 'D20-运行时状态机', 'state'),
    'D21': ('D21 多条件判定树', 'D21-多条件判定树', 'flow'),
    'D22': ('D22 类图', 'D22-类图', 'cls'),
}
CARD = re.compile(r'^(1:1|1:N|N:1|N:M)\??$')
ALIAS = {'实': 'solid', '虚': 'dotted', '双向': 'both'}
SHAPE_OPEN = {'box': '["', 'diamond': '{"'}
SHAPE_CLOSE = {'box': '"]', 'diamond': '"}'}


def read(p):
    return p.read_text(encoding='utf-8')


def section(text, title):
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == title:
            start = i + 1
            break
    if start is None:
        raise ValueError('找不到节：' + title)
    out = []
    for line in lines[start:]:
        if out and line.startswith('## '):
            break
        out.append(line)
    return out


def tables(lines):
    rows, header = [], None
    for line in lines:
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


def extract_mermaid(tpl_text):
    m = re.search(r'~~~mermaid\n(.*?)\n~~~', tpl_text, re.S)
    if not m:
        raise ValueError('模板里没有 mermaid 块')
    return m.group(1)


def norm(s):
    return '\n'.join(x.rstrip() for x in s.strip().splitlines())


def direction(text):
    m = re.search(r'方向：([A-Z]+)', text)
    d = m.group(1) if m else 'LR'
    if d not in ('TB', 'BT', 'LR', 'RL'):
        raise ValueError('方向不合法：' + d)
    return d


def node_tok(alias, info, seen):
    if alias in seen:
        return alias
    if alias not in info:
        raise ValueError('节点未登记：' + alias)
    shape = info[alias]['形状']
    seen.add(alias)
    return alias + SHAPE_OPEN[shape] + info[alias]['标签'] + SHAPE_CLOSE[shape]


def gen_flow(text):
    nodes = tables(section(text, '## 节点'))
    edges = tables(section(text, '## 边'))
    info = {n['节点']: n for n in nodes}
    seen = set()
    out = ['flowchart ' + direction(text)]
    for e in edges:
        left = node_tok(e['从'], info, seen)
        right = node_tok(e['到'], info, seen)
        style, label = e['线型'], e.get('标签', '')
        if style == '实':
            out.append('  ' + left + (' -->|' + label + '| ' if label else ' --> ') + right)
        elif style == '虚':
            out.append('  ' + left + (' -.' + label + '.-> ' if label else ' -.-> ') + right)
        elif style == '双向':
            out.append('  ' + left + ' <--> ' + right)
        else:
            raise ValueError('线型不合法：' + style)
    return '\n'.join(out)


def checks_flow(text):
    errs = []
    nodes = tables(section(text, '## 节点'))
    edges = tables(section(text, '## 边'))
    ids = {n['节点'] for n in nodes}
    if not nodes or not edges:
        errs.append('节点/边表为空')
    for n in nodes:
        if n['形状'] not in ('box', 'diamond'):
            errs.append('形状不合法：' + n.get('节点', '?'))
    for e in edges:
        if e['从'] not in ids or e['到'] not in ids:
            errs.append('边端点不存在：' + e.get('从', '?') + '→' + e.get('到', '?'))
        if e['线型'] not in ALIAS:
            errs.append('线型不合法：' + e.get('线型', '?'))
    if len(nodes) > 12 or len(edges) > 20:
        errs.append('超画布上限（节点≤12/边≤20）')
    return errs


def gen_state(text):
    trans = tables(section(text, '## 迁移'))
    out = ['stateDiagram-v2']
    for t in trans:
        out.append('  ' + t['从'] + ' --> ' + t['到'])
    return '\n'.join(out)


def checks_state(text):
    errs = []
    states = [s['状态'] for s in tables(section(text, '## 状态'))]
    trans = tables(section(text, '## 迁移'))
    if not states or not trans:
        errs.append('状态/迁移表为空')
    for t in trans:
        for side in ('从', '到'):
            if t[side] != '[*]' and t[side] not in states:
                errs.append('迁移端点未登记：' + t[side])
    used = {t['从'] for t in trans} | {t['到'] for t in trans}
    for s in states:
        if s not in used:
            errs.append('状态未被任何迁移使用：' + s)
        if len(s) < 2:
            errs.append('状态为单字：' + s)
    if not any(t['到'] == '[*]' for t in trans):
        errs.append('无终态出口（→[*]）')
    return errs


def gen_er(text):
    ents = tables(section(text, '## 实体'))
    rels = tables(section(text, '## 关系'))
    names = {e['节点']: e['实体'] for e in ents}
    seen = set()
    out = ['flowchart LR']
    for r in rels:
        left, right = r['左端'], r['右端']
        if left not in names or right not in names:
            raise ValueError('关系端点未登记：' + r['关系'])
        lnode = left if left in seen else left + '["' + names[left] + '"]'
        seen.add(left)
        rnode = right if right in seen else right + '["' + names[right] + '"]'
        seen.add(right)
        out.append('  ' + lnode + ' ---|"' + r['基数'] + ' ' + r['关系'] + '"| ' + rnode)
    return '\n'.join(out)


def checks_er(text):
    errs = []
    ents = tables(section(text, '## 实体'))
    rels = tables(section(text, '## 关系'))
    ids = {e['节点'] for e in ents}
    if not ents:
        errs.append('实体表为空')
    for e in ents:
        if not e.get('主键'):
            errs.append('实体缺主键：' + e.get('实体', '?'))
    if not rels:
        errs.append('关系表为空')
    for r in rels:
        if r['左端'] not in ids or r['右端'] not in ids:
            errs.append('关系端点不存在：' + r.get('关系', '?'))
        if not CARD.match(r.get('基数', '')):
            errs.append('基数不合法：' + r.get('关系', '?') + '=' + r.get('基数', ''))
    if not any('?' in r.get('基数', '') for r in rels):
        errs.append('无待定基数（?）')
    return errs


def msg_line(m):
    arrow = '->>' if m['线型'] == '实' else '-->>'
    return m['从'] + arrow + m['到'] + ': ' + m['消息']


def gen_seq(text):
    parts = tables(section(text, '## 参与者'))
    branches = tables(section(text, '## 分支'))
    msgs = tables(section(text, '## 消息'))
    out = ['sequenceDiagram', '  autonumber']
    for p in parts:
        kw = 'actor' if p['类型'] == 'actor' else 'participant'
        out.append('  ' + kw + ' ' + p['别名'] + ' as ' + p['名称'])
    groups = {}
    for m in msgs:
        groups.setdefault(m['组'], []).append(m)
    has_alt = False
    for b in branches:
        kind, title = b['类型'], b['标题']
        rows = groups.get(b['组'], [])
        if kind == 'main':
            for m in rows:
                out.append('  ' + msg_line(m))
        elif kind == 'alt':
            out.append('  alt ' + title)
            for m in rows:
                out.append('    ' + msg_line(m))
            has_alt = True
        elif kind == 'else':
            out.append('  else ' + title)
            for m in rows:
                out.append('    ' + msg_line(m))
    if has_alt:
        out.append('  end')
    return '\n'.join(out)


def checks_seq(text):
    errs = []
    parts = tables(section(text, '## 参与者'))
    branches = tables(section(text, '## 分支'))
    msgs = tables(section(text, '## 消息'))
    ids = {p['别名'] for p in parts}
    for p in parts:
        if p['类型'] not in ('actor', 'participant'):
            errs.append('参与者类型不合法：' + p.get('别名', '?'))
    groups = {b['组'] for b in branches}
    fail_rows = [m for m in msgs if m['组'] == '失败']
    if not any(b['类型'] == 'alt' for b in branches):
        errs.append('缺失败分支（alt）')
    if not fail_rows:
        errs.append('失败出口为空')
    for m in msgs:
        if m['从'] not in ids or m['到'] not in ids:
            errs.append('消息端点不存在：' + m.get('消息', '?'))
        if m['线型'] not in ('实', '虚'):
            errs.append('线型不合法：' + m.get('消息', '?'))
        if m['组'] not in groups:
            errs.append('消息组不存在：' + m.get('组', '?'))
    return errs


CLS_REL = {'继承': '--|>', '实现': '..|>', '依赖': '..>', '关联': '-->'}


def gen_cls(text):
    classes = tables(section(text, '## 类'))
    rels = tables(section(text, '## 关系'))
    names = {c['节点']: c['类'] for c in classes}
    out = ['classDiagram']
    for c in classes:
        out.append('  class ' + c['类'])
    for r in rels:
        left, right = r['左端'], r['右端']
        if left not in names or right not in names:
            raise ValueError('关系端点未登记：' + r['左端'] + '/' + r['右端'])
        sym = CLS_REL.get(r['关系'])
        if sym is None:
            raise ValueError('关系不合法：' + r.get('关系', '?'))
        out.append('  ' + names[left] + ' ' + sym + ' ' + names[right])
    return '\n'.join(out)


def checks_cls(text):
    errs = []
    classes = tables(section(text, '## 类'))
    rels = tables(section(text, '## 关系'))
    names = {c['节点']: c['类'] for c in classes}
    if not classes or not rels:
        errs.append('类/关系表为空')
    for c in classes:
        if len(c['类']) < 2:
            errs.append('类名为单字：' + c['类'])
    for r in rels:
        if r['左端'] not in names or r['右端'] not in names:
            errs.append('关系端点未登记：' + r.get('左端', '?') + '/' + r.get('右端', '?'))
        if r.get('关系') not in CLS_REL:
            errs.append('关系不合法：' + r.get('关系', '?'))
    if len(classes) > 12 or len(rels) > 20:
        errs.append('超画布上限（类≤12/关系≤20）')
    return errs


GENS = {'flow': gen_flow, 'state': gen_state, 'er': gen_er, 'seq': gen_seq, 'cls': gen_cls}
CHECKS = {'flow': checks_flow, 'state': checks_state, 'er': checks_er, 'seq': checks_seq, 'cls': checks_cls}


def signoff(src_text):
    m = re.search(r'签收：([^｜\n]+)', src_text)
    return m.group(1).strip() if m else '未标'


def main_table(text):
    try:
        lines = section(text, '## 主表')
    except ValueError:
        return ''
    return '\n'.join(x.rstrip() for x in lines).strip()


def first_table(text):
    out = []
    started = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('|'):
            out.append(line.rstrip())
            started = True
        elif started:
            break
    return '\n'.join(out)


def table_confirmed():
    p = SRC / '表单元确认.md'
    if not p.exists():
        return {}
    out = {}
    for line in p.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 4 and re.fullmatch(r'D\d+', cells[0]):
            out[cells[0]] = (cells[1], cells[2])
    return out


def table_example(dirname):
    tpl = TPL / dirname / '模板.md'
    text = tpl.read_text(encoding='utf-8')
    m = re.search(r'^## 2 .*$', text, re.M)
    if not m:
        return ''
    rest = text[m.start():]
    end = rest.find('\n## 3 ')
    body = rest[:end] if end > 0 else rest
    return first_table(body)


def run(fig, write=False):
    title, dirname, kind = FIGS[fig]
    src_path = SRC / (dirname + '.md')
    tpl_path = TPL / dirname / '模板.md'
    src, tpl = read(src_path), read(tpl_path)
    gen = GENS[kind](src)
    errs = CHECKS[kind](src)
    current = extract_mermaid(tpl)
    same = norm(gen) == norm(current)
    if write:
        new_tpl = re.sub(r'~~~mermaid\n.*?\n~~~', '~~~mermaid\n' + gen + '\n~~~', tpl, count=1, flags=re.S)
        tpl_path.write_text(new_tpl, encoding='utf-8')
    return {'fig': fig, 'title': title, 'src': str(src_path.relative_to(ROOT)), 'gen': gen, 'main': main_table(src),
            'signoff': signoff(src), 'same': same, 'errs': errs, 'ok': same and not errs}


def build_book(results):
    conf = table_confirmed()
    lines = ['# 辅助规划图册 v1.0（生成，勿手改）', '',
             '> 来源：图 = 正本→生成；表 = 模板首表（表即正本）。',
             '> 生成：python3 理论/图纸/scripts/regen.py --book；检查：python3 理论/图纸/scripts/check_all.py', '']
    for r in results:
        lines += ['## ' + r['title'], '',
                  '- 形式：' + FORM.get(r['fig'], '') + ' ｜ 签收：' + r['signoff']]
        if r.get('main'):
            lines += ['- 主表（正本）：', '', r['main'], '']
        lines += ['- 图：', '', '~~~mermaid', r['gen'], '~~~', '']
    lines += ['# 表单元（表即正本）', '']
    for uid, name, d in TABLE_UNITS:
        c = conf.get(uid)
        status = ('已确认 ' + c[0] + '（' + c[1] + '）') if c else '待确认'
        lines += ['## ' + uid + ' ' + name, '',
                  '- 模板：理论/图纸/模板/逐个/' + d + '/模板.md',
                  '- 状态：' + status,
                  '- 表：', '', table_example(d), '']
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--book', action='store_true')
    ap.add_argument('--check-book', action='store_true')
    args = ap.parse_args()
    if not (args.check or args.write or args.report or args.book or args.check_book):
        args.check = True
    results = [run(f, write=args.write) for f in FIGS]
    all_ok = True
    for r in results:
        all_ok = all_ok and r['ok']
        print('[' + ('PASS' if r['ok'] else 'FAIL') + '] ' + r['title'] + ' ｜ 签收：' + r['signoff'])
        if not r['same']:
            print('  - 生成与模板不一致（跑 --write 或按 diff 改）')
        for e in r['errs']:
            print('  - ' + e)
    if args.book or args.check_book:
        book = build_book(results)
        if args.book:
            BOOK.write_text(book, encoding='utf-8')
            print('图册已写：' + str(BOOK.relative_to(ROOT)))
        if args.check_book:
            same = BOOK.exists() and norm(BOOK.read_text(encoding='utf-8')) == norm(book)
            print('[' + ('PASS' if same else 'FAIL') + '] 图册（正本→图册）')
            all_ok = all_ok and same
    if args.report:
        out = SRC / '生成报告.md'
        lines = ['# 生成报告（正本→投影）', '',
                 '> 时间：' + datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') + ' ｜ 脚本：理论/图纸/scripts/regen.py',
                 '> 机器只验「一致/字段齐」；「值得做/可进正文」由人签收。', '',
                 '| 图 | 形式 | 主表 | 一致 | 字段 | 签收 | 结论 |', '|---|---|---|---|---|---|---|']
        for r in results:
            fields = '过' if not r['errs'] else '不过（' + '；'.join(r['errs']) + '）'
            concl = '可签收' if r['ok'] and r['signoff'] != '未签' else ('待签收' if r['ok'] else '需改')
            lines.append('| ' + r['title'] + ' | ' + FORM.get(r['fig'], '') + ' | ' + ('有' if r.get('main') else '—') + ' | ' + ('过' if r['same'] else '不过') + ' | ' + fields + ' | ' + r['signoff'] + ' | ' + concl + ' |')
        lines += ['', '## 逐图示例（正本→生成）', '',
                  '> 先看示例明白「这图长什么样」；完整正本见各行路径；改动以正本为准。', '']
        for r in results:
            block = ['### ' + r['title'], '',
                     '- 正本：' + r['src'],
                     '- 形式：' + FORM.get(r['fig'], '') + ' ｜ 签收：' + r['signoff'] + ' ｜ 结果：' + ('一致/字段过' if r['ok'] else '不过')]
            if r.get('main'):
                block += ['- 主表（正本，优先看这里）：', '', r['main'], '']
            block += ['- 生成示例：', '', '~~~mermaid', r['gen'], '~~~', '']
            lines += block
        table_units = TABLE_UNITS
        lines += ['', '## 表单元（表即正本，人工确认）', '',
                  '> 下表不参与生成；表即正本，需人工看表确认。', '',
                  '| 单元 | 名称 | 模板 | 状态 |', '|---|---|---|---|']
        conf = table_confirmed()
        for uid, name, d in table_units:
            c = conf.get(uid)
            status = ('已确认 ' + c[0] + '（' + c[1] + '）') if c else '待确认'
            lines.append('| ' + uid + ' | ' + name + ' | 理论/图纸/模板/逐个/' + d + '/模板.md | ' + status + ' |')
        lines += ['', '## 表单元示例（首表；完整见模板）', '',
                  '> 表单元不生成图；这里给首表示例，先看内容再确认。', '']
        for uid, name, d in table_units:
            c = conf.get(uid)
            status = ('已确认 ' + c[0] + '（' + c[1] + '）') if c else '待确认'
            lines += ['### ' + uid + ' ' + name, '',
                      '- 模板：理论/图纸/模板/逐个/' + d + '/模板.md',
                      '- 状态：' + status,
                      '- 示例（首表）：', '', table_example(d), '']
        lines += ['## 说明', '', '- 签收行在正本文交付物头；改「未签」为「已签＋日期」后再跑 --report。',
                  '- 不一致：改「正本」或改生成规则；不要手改模板 Mermaid（会掩盖漂移）。',
                  '- D0/D11 已改纯表（表即正本），不在生成范围；D19 已并入 D3（归档）；旧正本归档 正本/history/。', '']
        out.write_text('\n'.join(lines), encoding='utf-8')
        print('报告已写：' + str(out.relative_to(ROOT)))
    sys.exit(0 if all_ok else 1)


if __name__ == '__main__':
    main()
