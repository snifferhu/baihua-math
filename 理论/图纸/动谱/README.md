# 动谱（motu 外挂）

> 本目录放 motu 动谱实例与其输出；T23 外挂，不在图规范 v1.6 登记；本项目只消费 ../motu 的输出，不复制其代码。
> 规则：改图**改动谱**，不改编译/渲染输出。

| 文件 | 用途 |
|---|---|
| MOTU-C2a-20261215-01.yaml | 教学卡学习闭环线 动谱源（改图改这里） |
| MOTU-C2a-20261215-01.md | motu compile 输出（Mermaid） |
| 渲染/MOTU-C2a-20261215-01.svg | motu render 输出（矢量；README 链接用） |
| 渲染/MOTU-C2a-20261215-01.png | motu render 输出（位图；README 显示用这个） |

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
