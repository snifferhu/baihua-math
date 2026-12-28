# 动谱（motu 外挂）

> 本目录放 motu 动谱实例与其输出；T23 外挂，不在图规范 v1.6 登记；本项目只消费 ../motu 的输出，不复制其代码。
> 规则：改图**改动谱**，不改编译/渲染输出。

| 文件 | 用途 |
|---|---|
| MOTU-C2a-20261215-01.yaml | 教学卡学习闭环线 动谱源（改图改这里） |
| MOTU-C2a-20261215-01.md | motu compile 输出（Mermaid） |
| 渲染/MOTU-C2a-20261215-01.svg | motu render 输出（矢量；README 链接用） |
| 渲染/MOTU-C2a-20261215-01.png | motu render 输出（位图；README 显示用这个） |
| MOTU-C6-20261228-01.yaml | 认知幻觉三曲线 动谱源（设计导论 1.1 配图；改图改这里） |
| MOTU-C6-20261228-01.md | 指针件（v0.4 起渲染走 matplotlib 脚本；**v0.5 已签收**，2026-12-28 用户，见 yaml meta.signoff） |
| scripts/render-c6-tri-curve.py | 三曲线渲染脚本（matplotlib；读 yaml 产 SVG＋PNG；v0.4 起替代 mermaid 链） |
| 渲染/_motu-c6-theme.json | （历史）mermaid 折线配色主题；v0.4 起 matplotlib 脚本内置同款 Okabe-Ito 色，此文件仅存档 |
| 渲染/MOTU-C6-20261228-01.svg | matplotlib 输出（矢量；线性轴主图＋对数轴副图；v0.5 已签收版本） |
| 渲染/MOTU-C6-20261228-01.png | matplotlib 输出（位图；docs/设计导论.md 1.1 嵌这个；v0.5 已签收版本） |

> Gitee 的 raw 把 `.svg` 以 `text/plain` 返回，Markdown 图片标签不把它当图显示；README 里嵌 PNG，SVG 只作矢量链接。

## 许可

本目录下的 motu 产物——动谱源 `MOTU-*.yaml`、编译输出 `MOTU-*.md`、渲染输出 `渲染/MOTU-*.svg` 与 `渲染/MOTU-*.png`、渲染主题 `渲染/_colorblind.json`——按 **GNU GPL v3.0（仅 v3.0，GPL-3.0-only）** 授权，全文见 [LICENSE](LICENSE) 与 [motu 仓库](https://gitee.com/sniffhu/motu)；GPL 允许商业使用。对应源码：上游 motu 仓库（https://gitee.com/sniffhu/motu）＋本目录动谱 YAML。本 README 与根目录文本仍按本仓 CC BY-NC-SA 4.0（见根目录 [LICENSE](../../../LICENSE)）。SVG 内嵌的 Recursive 字体 © The Recursive Project Authors，按 SIL OFL 1.1 授权。

## 重生成（以下命令在 baihua-math 仓库根目录执行）

```bash
cd ../motu
node tools/compile.js ../baihua-math/理论/图纸/动谱/MOTU-C2a-20261215-01.yaml ../baihua-math/理论/图纸/动谱
node tools/render.js ../baihua-math/理论/图纸/动谱
```

> 编译输出 Mermaid 到同目录；渲染输出 SVG/PNG 到 渲染/。渲染依赖 motu 的 node_modules 与系统 Chrome。

认知幻觉三曲线（MOTU-C6-20261228-01）自 v0.4 起走 matplotlib 链（mermaid xychart 无对数轴、无 fill 原语，夹角阴影画不出；2026-12-28 用户裁 1A）：

```bash
cd ../baihua-math/理论/图纸/动谱
MPLCONFIGDIR=/tmp/mpl python3 scripts/render-c6-tri-curve.py
# 读同目录 MOTU-C6-20261228-01.yaml（数据源），写 渲染/MOTU-C6-20261228-01.svg＋.png
```

> 依赖：matplotlib ≥3.5、PyYAML、中文字体 Noto Sans CJK SC（脚本显式注册，缺字体拒绝渲染）。
> 旧 mermaid 链（mmdc ＋ _motu-c6-theme.json 手工注入）已停用，主题文件仅存档。
