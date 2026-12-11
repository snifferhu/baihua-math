from pathlib import Path
import re, sys

ROOT = Path(__file__).resolve()
for _p in [ROOT] + list(ROOT.parents):
    if (_p/'理论/约束').is_dir():
        ROOT = _p
        break
SCAN = [
    ROOT/'理论/约束', ROOT/'理论/交付', ROOT/'理论/图纸', ROOT/'理论/template',
    ROOT/'理论/辅助规划-v0.14.md',
    ROOT/'理论/init规划-v1.1.md', ROOT/'.dsh/skills/init/SKILL.md',
]
EXCLUDE_DIRS = {'history', '理论/template/history', '理论/图纸/history', '理论/约束/history', '理论/交付/history'}
ALLOW_RULE_NAMES = {'术语表-v1.0.md', '元约束-v1.0.md', '评审清单-v1.0.md', '词法检查.py', '词法治理-v1.0.md'}
ALLOW_RULE_PATTERNS = re.compile(r'^(术语表|元约束|评审清单|词法治理)-v\d+\.\d+\.md$')

def is_allowed_rule_file(name):
    return name in ALLOW_RULE_NAMES or bool(ALLOW_RULE_PATTERNS.match(name))
BAD_FIRST = {'做', '转', '补', '退', '准', '驳', '改', '停', '念', '判', '否'}
BANNED = {'否决' + '云', '用户判'}
# 历史/分析文档允许引用旧词（已标历史或属分析底稿）
BANNED_ALLOW_FILES = {'设计分级与测试门-方案-20261201.md', '设计-档位状态与工件依赖-20261122.md'}
VIOLATIONS = []

def rel(p):
    return p.relative_to(ROOT).as_posix()

def scan(path):
    if is_allowed_rule_file(path.name):
        return
    if any(part in EXCLUDE_DIRS for part in path.relative_to(ROOT).parts):
        return
    text = path.read_text(encoding='utf-8', errors='ignore')
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r'^\s*\|\s*([^|]+?)\s*\|', line)
        if m and m.group(1).strip() in BAD_FIRST and path.name not in BANNED_ALLOW_FILES:
            VIOLATIONS.append((rel(path), i, '单字字段键/表头：' + m.group(1).strip()))
        for term in BANNED:
            if term in line and path.name not in BANNED_ALLOW_FILES:
                VIOLATIONS.append((rel(path), i, '对外禁用词：' + term))
        if re.search(r'所有\s*(否(?!决)|转(?!交)|补(?!齐)|退(?!回)|驳(?!回)|停(?!手))', line) and not re.search(r'旧词|历史|废弃', line):
            VIOLATIONS.append((rel(path), i, '旧词枚举未标历史：' + line.strip()))

for item in SCAN:
    if item.is_file():
        scan(item)
    elif item.is_dir():
        for path in item.rglob('*'):
            if path.is_file() and path.suffix in {'.md', '.html'}:
                scan(path)

if VIOLATIONS:
    for f, line, msg in VIOLATIONS:
        print(f + ':' + str(line) + ': ' + msg)
    print('FAIL: ' + str(len(VIOLATIONS)))
    sys.exit(1)
print('OK: 词法检查通过')
