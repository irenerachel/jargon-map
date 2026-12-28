# 行话清单 · jargon-map

想让画面有纵深感，却只会跟 AI 说「再立体一点」？试试换成一句具体的要求。

> 做一个横向移动的镜头。用**视差**拉开层次，近处的树快速掠过，远处的山慢慢移动。

把想做的事告诉 AI，行话清单会整理出专业术语、白话解释、可直接使用的例句和实现方法，生成一份 **Markdown 文档** 和一个**可离线打开的交互网页**。

## [在线体验 12 个示例](https://irenerachel.github.io/jargon-map/)

点击名称直接打开网页，无需安装。可以先试试「代码转视频」，搜「视差」看看远近景怎么动。

| 创作与开发 | 设计与工具 | 更多场景 |
| --- | --- | --- |
| [代码转视频](https://irenerachel.github.io/jargon-map/code-video.html) | [AI 优化产品 UI](https://irenerachel.github.io/jargon-map/ui.html) | [多模态产品交流会](https://irenerachel.github.io/jargon-map/multimodal.html) |
| [AI 做 3D 游戏](https://irenerachel.github.io/jargon-map/games.html) | [体验设计师](https://irenerachel.github.io/jargon-map/ux.html) | [园林设计](https://irenerachel.github.io/jargon-map/garden.html) |
| [AI 写小说](https://irenerachel.github.io/jargon-map/fiction.html) | [Figma 操作](https://irenerachel.github.io/jargon-map/figma.html) | [Cosplay](https://irenerachel.github.io/jargon-map/cosplay.html) |
| [前端开发](https://irenerachel.github.io/jargon-map/frontend.html) | [Blender 操作](https://irenerachel.github.io/jargon-map/blender.html) | [虚幻引擎操作](https://irenerachel.github.io/jargon-map/unreal.html) |

## 安装

把下面这句话发给你常用的 Agent。只要支持安装 Skill，就可以用。

```text
帮我安装这个 Skill：https://github.com/irenerachel/jargon-map
```

也可以点 **Code → Download ZIP**，解压后将包含 SKILL.md、assets 和 scripts 的文件夹命名为 jargon-map，放进助手的技能目录。Codex 用户可放到 `~/.codex/skills/jargon-map/`，重启 Codex 后使用。生成文件需要 Python 3，脚本只用标准库。

## 第一次使用

```text
帮我做一份代码转视频的行话清单。
```

打开生成的 HTML，先看思维导图，再选一个想做的效果。可以搜日常说法、按分类和难度筛选、只看必学词，或重播动态图解。点击「复制行话」或「复制用法句」即可把要求带回对话里。

## 还能怎么用

| 场景 | 可以这样问 | 重点内容 |
| --- | --- | --- |
| 描述效果 | 我想让界面加载时先出现淡色轮廓，这种效果叫什么？帮我整理相关行话。 | 日常说法、术语、示例与实现方式 |
| 学软件 | 我刚开始用 Blender，帮我整理建模行话和操作步骤。 | 练习任务、Mac 和 Windows 快捷键 |
| 参加交流会 | 我要去多模态产品交流会，帮我提前熟悉常用说法。 | 听懂对方、接话和追问 |

## 修改和重新生成

保留助手生成的 `data.json` 和同目录的 `figs/`。在本仓库根目录运行以下命令，将路径换成你的数据文件路径。

```sh
python3 scripts/build.py /path/to/data.json
```

脚本会校验数据，并在数据所在目录生成网页和 Markdown。重新生成会覆盖同名输出，请先保存手工修改。网页内嵌图解，可单独分享。分享 Markdown 时请一并带上引用的图解文件。

[数据格式和写作规则](./SKILL.md) · [网页模板](./assets/template.html) · [SVG 图解工具](./scripts/figlib.py)
