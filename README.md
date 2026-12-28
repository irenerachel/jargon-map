# 行话地图 · jargon-map

想让画面有纵深感，却只会跟 AI 说「再立体一点」？想把模糊想法拆到具体参数，却不知道怎么一步步细化表达？

> 做一个横向移动的镜头。用**视差**拉开层次，近处的树快速掠过，远处的山慢慢移动。

把想做的事告诉 AI，**jargon-map** 会按你的需求轻重自动分档：轻需求直接在对话里帮你快速锚定行话；系统学习或沉淀时，生成一份 **Markdown 文档** 和一个**可离线打开的单文件交互网页**——支持全景思维导图、1–3 级弹性分类、词卡原地精细下钻、动态图解、多词勾选「表达篮」，以及后续针对任意词或分支的**增量深挖合并**。

## 核心能力（v2.0 升级亮点）

- **3 档弹性切入，不再一刀切走重流程**：对话速锚（轻档）/ 标准行话地图（常规档）/ 存量增量深挖（续作档），按需推进。
- **1–3 级弹性分类 + 词卡原地精细下钻**：不再被锁死在固定两级；词卡支持折叠展开细分概念、可调参数旋钮、避坑反例与常见搭配。
- **底部「表达篮」工作台**：在网页里跨分类勾选多个词、顺手补一句当前场景，一键生成可直接贴回 AI 的**「精准需求句」**或**「定向深挖追问句」**。
- **无损增量深挖合并**：后续想把某一枝或几个词拆得更细，通过 `scripts/merge.py` 把新拆出的层级和精细维度安全并入原 `data.json`（自动备份原文件）并重建网页，不推翻重做。

## [在线体验 12 个基础示例](https://irenerachel.github.io/jargon-map/)

| 创作与开发 | 设计与工具 | 更多场景 |
| --- | --- | --- |
| [代码转视频](https://irenerachel.github.io/jargon-map/code-video.html) | [AI 优化产品 UI](https://irenerachel.github.io/jargon-map/ui.html) | [多模态产品交流会](https://irenerachel.github.io/jargon-map/multimodal.html) |
| [AI 做 3D 游戏](https://irenerachel.github.io/jargon-map/games.html) | [体验设计师](https://irenerachel.github.io/jargon-map/ux.html) | [园林设计](https://irenerachel.github.io/jargon-map/garden.html) |
| [AI 写小说](https://irenerachel.github.io/jargon-map/fiction.html) | [Figma 操作](https://irenerachel.github.io/jargon-map/figma.html) | [Cosplay](https://irenerachel.github.io/jargon-map/cosplay.html) |
| [前端开发](https://irenerachel.github.io/jargon-map/frontend.html) | [Blender 操作](https://irenerachel.github.io/jargon-map/blender.html) | [虚幻引擎操作](https://irenerachel.github.io/jargon-map/unreal.html) |

## 安装

将包含 `SKILL.md`、`references/`、`assets/` 和 `scripts/` 的 `jargon-map` 文件夹放入你的 Agent 技能目录即可使用。脚本仅依赖 **Python 3.9+ 标准库**，无需额外安装包。

## 怎么用

- **快速摸清某个模糊效果**：`我想让界面加载时先出现淡色轮廓，这种效果和相关行话叫什么？`
- **做一份完整行话地图**：`帮我做一份 AI 优化产品 UI 的行话地图，重点词带可调参数和避坑。`
- **从网页回到对话继续深挖**：在生成的 HTML 里勾选几个想细化的词，点「打开表达工作台 → 定向深挖追问 → 复制」，贴回给 AI，即可把更细一层直接增量合并进同一份网页。

## 脚本命令

生成或重新生成网页与 Markdown：

```sh
python scripts/build.py <目录>/data.json
```

增量深挖合并（自动备份原 `data.json` 并重建 `.md` 与 `.html`）：

```sh
python scripts/merge.py <目录>/data.json <patch.json>
```

---

[技能主指令](./SKILL.md) · [数据格式与增量合并](./references/schema-and-merge.md) · [图解规范](./references/visual-diagrams.md) · [场景变体](./references/scene-presets.md) · [网页模板](./assets/template.html) · [SVG 辅助库](./scripts/figlib.py)
