#!/usr/bin/env python3
"""MOTU-C6-20261228-01 认知幻觉三曲线——matplotlib 真函数版渲染。

为什么不走 mermaid：xychart 只有线性轴、无 fill/area 原语（夹角阴影画不出），
compile.js 也只产 bar。本脚本读动谱 yaml（单一数据源），产 SVG＋PNG 到 渲染/。

数据流：动谱 yaml（meta/elements）→ 本脚本按 series 分组 → 双面板：
  左＝线性轴主图（夹角 A/B 阴影 fill_between）；右＝对数轴副图（指数呈直线）。

用法（baihua-math 仓根目录）：
  MPLCONFIGDIR=/tmp/mpl python3 理论/图纸/动谱/scripts/render-c6-tri-curve.py

依赖：matplotlib ≥3.5、PyYAML；中文字体 Noto Sans CJK SC（脚本内显式注册，防豆腐块）。
"""
from pathlib import Path

import yaml
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.patches import Patch

HERE = Path(__file__).resolve()
DONGPU = HERE.parents[1]                    # …/理论/图纸/动谱
YAML_PATH = DONGPU / "MOTU-C6-20261228-01.yaml"
OUT_DIR = DONGPU / "渲染"

# Okabe-Ito 色盲安全色（与 _motu-c6-theme.json 一致：橙/灰/蓝）
COLORS = {"AI 知识（指数）": "#D55E00", "绝大多数人（对数）": "#8493A6", "持续学习者（线性）": "#0072B2"}
STYLES = {"AI 知识（指数）": "-", "绝大多数人（对数）": "-", "持续学习者（线性）": "--"}


def register_cjk_font():
    """显式注册中文字体；找不到就报错退出，不静默出豆腐块。"""
    candidates = ["Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei", "SimHei"]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    raise SystemExit("缺中文字体（试过 %s），拒绝渲染" % candidates)


def load_series(yaml_path):
    """动谱 yaml → (meta, {series名: [(year, y), ...]})，按 elements 顺序分组。"""
    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    series = {}
    for el in data.get("elements", []):
        series.setdefault(el["label"], []).append((int(el["xy_x"]), float(el["xy_y"])))
    for pts in series.values():
        pts.sort(key=lambda p: p[0])
    return data["meta"], series


def interp(pts, x):
    """在 pts 上对 x 线性插值（对数轴副图平滑用）。"""
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def main():
    font = register_cjk_font()
    meta, series = load_series(YAML_PATH)
    years = sorted({y for pts in series.values() for y, _ in pts})
    dense = [years[0] + i * 0.05 for i in range(int((years[-1] - years[0]) / 0.05) + 1)]

    fig, (ax_lin, ax_log) = plt.subplots(
        1, 2, figsize=(14, 10), dpi=100,
        gridspec_kw={"width_ratios": [3, 2], "wspace": 0.26},
    )
    fig.suptitle(meta["title"].split("：")[0] + "：三条增长曲线与两个夹角", fontsize=16, y=0.985)

    for ax in (ax_lin, ax_log):
        for name, pts in series.items():
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            color = COLORS[name]
            ax.plot(xs, ys, STYLES[name], color=color, lw=2.4, marker="o", ms=4,
                    label=name, zorder=3)
            ax.annotate(name, xy=(xs[-1], ys[-1]), xytext=(7, 0),
                        textcoords="offset points", fontsize=10, color=color,
                        va="center", fontweight="bold")
        ax.set_xticks(years)
        ax.set_xticklabels([str(y) for y in years], fontsize=10)
        ax.grid(True, which="both", alpha=0.25, lw=0.6)
        ax.patch.set_visible(False)
        ax.set_axisbelow(True)

    # 夹角阴影只画在线性轴主图（对数轴上「面积」失去线性意义）
    ai = [p[1] for p in series["AI 知识（指数）"]]
    log = [p[1] for p in series["绝大多数人（对数）"]]
    lin = [p[1] for p in series["持续学习者（线性）"]]
    ax_lin.fill_between(years, ai, log, color="#D55E00", alpha=0.16, zorder=0)
    ax_lin.fill_between(years, ai, lin, color="#0072B2", alpha=0.10, zorder=0)
    ax_lin.text(2028.6, 42, "夹角 A\n（对数 vs 指数）", fontsize=9.5, color="#B34700",
                ha="center", va="center", style="italic")
    ax_lin.text(2028.0, 12, "夹角 B\n（线性 vs 指数）", fontsize=9.5, color="#005A8D",
                ha="center", va="center", style="italic")
    ax_lin.set_ylim(0, 95)
    ax_lin.set_ylabel("知识量（线性轴，示意）", fontsize=11)
    ax_lin.set_title("主图：线性轴——夹角张开形态", fontsize=12)

    ax_log.set_yscale("log")
    ax_log.set_ylim(0.8, 100)
    ax_log.set_ylabel("知识量（对数轴）", fontsize=11)
    ax_log.set_title("副图：对数轴——指数呈直线", fontsize=12)
    ax_log.legend(loc="upper left", fontsize=9, framealpha=0.9)

    fig.legend(handles=[Patch(color=COLORS[n], label=n) for n in COLORS],
               loc="lower center", ncol=3, fontsize=10.5, frameon=False,
               bbox_to_anchor=(0.5, -0.01))
    fig.text(0.5, -0.065,
             "三线同起于 2026＝1；数值为示意（源稿无具体数值）；指数按每 3–4 个月翻番折算。"
             "配色 Okabe-Ito（色盲安全）。阴影＝「认知幻觉」面积（仅主图）。",
             ha="center", fontsize=9.5, color="#52606D")

    out_svg = OUT_DIR / "MOTU-C6-20261228-01.svg"
    out_png = OUT_DIR / "MOTU-C6-20261228-01.png"
    OUT_DIR.mkdir(exist_ok=True)
    fig.savefig(out_svg, bbox_inches="tight", facecolor="white")
    fig.savefig(out_png, bbox_inches="tight", facecolor="white")
    print("字体：%s\n产物：%s、%s" % (font, out_svg, out_png))


if __name__ == "__main__":
    main()