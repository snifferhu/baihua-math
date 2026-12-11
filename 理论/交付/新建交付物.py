#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""新建交付物：读正本 schema，从模板生成，并自动登记交付物索引。"""
import argparse
import datetime
import pathlib
import re
import sys

DELIV = pathlib.Path(__file__).resolve().parent
ROOT = DELIV.parent
SCHEMA = DELIV / '正本/模板结构.md'
INDEX = DELIV / '索引.md'


def parse_table(text):
    lines = [l.strip() for l in text.splitlines() if l.strip().startswith('|')]
    header = None
    rows = []
    for s in lines:
        cells = [c.strip() for c in s.strip('|').split('|')]
        if all(set(c) <= set('-: ') for c in cells):
            continue
        if header is None:
            header = cells
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def _conf(r):
    return {
        'prefix': r['前缀'],
        'owner': r['owner'],
        'next': r['next'],
        'folder': r['目录'],
        'template': r['模板文件'],
        'status': r['状态链'].split('→')[0].strip(),
        'naming': r['命名规则'],
        'level': r.get('等级', '—'),
    }


def load_rows():
    return parse_table(SCHEMA.read_text(encoding='utf-8'))


def load_schema():
    rows = load_rows()
    out = {}
    for r in rows:
        ty = r.get('交付物类型')
        if not ty:
            continue
        if ty == '需求':
            if r.get('等级') == 'L2':
                out[ty] = _conf(r)
        else:
            out[ty] = _conf(r)
    if not out:
        raise SystemExit('正本 schema 为空：' + str(SCHEMA))
    return out


def config_for(ty, level):
    for r in load_rows():
        if r.get('交付物类型') != ty:
            continue
        if r.get('等级') == level:
            return _conf(r)
    raise SystemExit('缺 ' + ty + ' 等级 ' + level + ' 的 schema 行')


def append_index(artifact_id, ty, level, title, conf, relpath):
    if not INDEX.exists():
        INDEX.write_text(
            '# 交付物索引\n\n> 生成器自动登记；一行一个交付物。\n\n'
            '| id | 类型 | 等级 | 状态 | 标题 | owner | next | 文件 |\n|---|---|---|---|---|---|---|---|\n',
            encoding='utf-8')
    text = INDEX.read_text(encoding='utf-8')
    if artifact_id in text:
        print('索引已有该 id，跳过登记：' + artifact_id, file=sys.stderr)
        return
    safe_title = title.replace('|', '/')
    row = '| ' + ' | '.join([artifact_id, ty, level, conf['status'], safe_title,
                              conf['owner'], conf['next'], relpath]) + ' |'
    lines = text.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if cells[:2] == ['id', '类型']:
            header_idx = i
            break
    if header_idx is None:
        raise SystemExit('索引缺少表头：' + str(INDEX))
    insert_at = header_idx + 2
    while insert_at < len(lines) and lines[insert_at].strip().startswith('|'):
        insert_at += 1
    lines.insert(insert_at, row)
    INDEX.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main() -> int:
    schema = load_schema()
    parser = argparse.ArgumentParser(description='新建交付物（读正本 schema，从模板生成，自动登记索引）')
    parser.add_argument('type', choices=list(schema.keys()), help='交付物类型')
    parser.add_argument('title', help='标题')
    parser.add_argument('--domain', default='GEN', help='业务域，默认 GEN')
    parser.add_argument('--source', default='待补', help='来源：上游交付物 id 或原话')
    parser.add_argument('--level', choices=['L1', 'L2', 'L3'], default='L2', help='复杂度（试点：方案按 L1–L3 选模板；L0 并入 L1、L4 并入 L3；验证档按设计规范映射）')
    parser.add_argument('--dry-run', action='store_true', help='只打印路径，不写文件、不登记索引')
    parser.add_argument('--no-index', action='store_true', help='生成但不登记索引')
    args = parser.parse_args()

    conf = schema[args.type]
    folder = DELIV / conf['folder']
    template = DELIV / '模板' / conf['template']
    if args.type == '方案':
        if args.level == 'L1':
            suffix, verify = 'L1', '轻'
        elif args.level == 'L2':
            suffix, verify = 'L2', '中'
        else:
            suffix, verify = 'L3', '重'
        cand = template.with_name('方案交付物模板-' + suffix + '.md')
        if not cand.exists():
            print('缺分级模板：' + str(cand), file=sys.stderr)
            return 1
        template = cand
        level_value = args.level
    elif args.type == '需求':
        conf = config_for('需求', args.level)
        template = DELIV / '模板' / conf['template']
        verify = {'L1': '轻', 'L2': '中', 'L3': '重'}[args.level]
        level_value = args.level
    else:
        if args.level != 'L2':
            print('该类型暂无分级模板；仅支持 --level L2', file=sys.stderr)
            return 1
        verify = '中'
        level_value = '—'
    if not template.exists():
        print('缺模板：' + str(template), file=sys.stderr)
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now().replace(microsecond=0)
    day = now.strftime('%Y%m%d')
    seq = 1
    while True:
        artifact_id = conf['prefix'] + '-' + args.domain + '-' + day + '-' + '%02d' % seq
        path = folder / (artifact_id + '-' + args.type + '.md')
        if not path.exists():
            break
        seq += 1
    text = template.read_text(encoding='utf-8')
    for key, value in {
        '{{ID}}': artifact_id,
        '{{TITLE}}': args.title,
        '{{DATE}}': now.isoformat(),
        '{{SOURCE}}': args.source,
        '{{LEVEL}}': args.level,
        '{{VERIFY}}': verify,
        '{{OWNER}}': conf['owner'],
        '{{NEXT}}': conf['next'],
    }.items():
        text = text.replace(key, value)
    if '{{' in text:
        print('模板还有未替换占位符', file=sys.stderr)
        return 1
    if args.dry_run:
        print(path)
        return 0
    path.write_text(text, encoding='utf-8')
    relpath = path.relative_to(DELIV).as_posix()
    if not args.no_index:
        append_index(artifact_id, args.type, level_value, args.title, conf, relpath)
        print('索引已登记：' + relpath)
    print(path)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
