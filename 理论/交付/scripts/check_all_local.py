#!/usr/bin/env python3
"""本地全检查链：模板＋图纸＋画像＋词法＋镜像漂移（方案 E）。"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE
for q in [HERE] + list(HERE.parents):
    if (q / '理论/约束').is_dir():
        ROOT = q
        break

SCRIPTS = [
    ('模板结构', ROOT / '理论/交付/scripts/check_templates.py'),
    ('图纸全检', ROOT / '理论/图纸/scripts/check_all.py'),
    ('方案分级', ROOT / '理论/交付/scripts/check_profiles.py'),
    ('词法', ROOT / '理论/约束/词法检查.py'),
    ('镜像漂移', ROOT / 'release/aisoftwarefactroy/scripts/export.py'),
]

fails = []
for name, script in SCRIPTS:
    if not script.exists():
        print('[SKIP] ' + name + ' (missing)')
        continue
    args = [sys.executable, str(script)]
    if name == '镜像漂移':
        args.append('--check')
    r = subprocess.run(args, capture_output=True, text=True)
    tail = (r.stdout or '').strip().splitlines()[-1] if (r.stdout or '').strip() else ''
    if r.returncode != 0:
        fails.append(name)
        print('[FAIL] ' + name + ' ｜ ' + tail)
    else:
        print('[PASS] ' + name + ' ｜ ' + tail)

if fails:
    print('FAIL: ' + ', '.join(fails))
    sys.exit(1)
print('OK: 全检查链通过（含镜像漂移）')
