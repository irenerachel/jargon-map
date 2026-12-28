# 数据格式、脚本生成与增量深挖合并

生成标准行话地图（`data.json` / `make.py`）或对已有地图执行增量深挖合并（`patch.json`）时读取本参考。

---

## 一、`data.json` 完整结构

分类支持 **1–3 级弹性嵌套**（兼容旧版 `subs` 键名，新版统一推荐 `children`），`mindmap` 与大多数辅助区块均为可选。

```json
{
  "title": "行话地图：<领域>",
  "file": "行话地图_<领域>",
  "scope": "这份地图管哪一块，面向什么目标（一句话）",
  "updated": "2026-12-28",
  "options": {
    "level": "基础+进阶",
    "figs": "看情况",
    "tech": true
  },
  "mindmap": {
    "name": "领域中心名",
    "children": [
      {
        "name": "大枝",
        "note": "可选简注",
        "children": [
          {
            "name": "子枝或叶节点",
            "note": "十几个字的白话说明",
            "children": [
              { "name": "更细一层（可选）", "note": "深挖后的细化点" }
            ]
          }
        ]
      }
    ]
  },
  "categories": [
    {
      "name": "一、大类（用大白话）",
      "terms": [],
      "children": [
        {
          "name": "小类（可省略；1 级分类时直接把词放上一级 terms）",
          "terms": [
            {
              "zh": "缓动",
              "en": "easing",
              "star": true,
              "level": "基础",
              "plain": "东西动起来不是匀速的：起步、中间、停下节奏有变化，看着才自然。",
              "use": "不说“动得自然点”，说“这张卡片滑入用 ease-out，快进慢停，时长 0.35 秒”",
              "tech": "CSS cubic-bezier()、GSAP ease、Framer Motion transition",
              "fig": "easing.svg",
              "figcap": "匀速与快进慢停对比",
              "from": "动画（仅借词时写）",
              "copy": "可选：用法里没中文双引号时指定复制句",
              "highlights": ["可选：原句未直接含词名时填 1-3 个连续短语"],
              "detail": {
                "subterms": [
                  { "name": "ease-out（快进慢停）", "note": "适合元素入场，响应干脆、落点稳" },
                  { "name": "spring（弹簧物理）", "note": "带轻微回弹感，适合手势拖拽和微交互" }
                ],
                "params": [
                  { "name": "时长 duration", "options": "微交互 0.15–0.25s / 页面转场 0.3–0.5s", "effect": "越短越利落，过长会显得拖沓" },
                  { "name": "阻尼 damping", "options": "低阻尼（弹性明显）→ 高阻尼（稳重无回弹）", "effect": "决定停下时是否轻微过冲回弹" }
                ],
                "pitfalls": [
                  "把入场和退场都写成线性 linear，会让界面像幻灯片一样生硬",
                  "在信息密集的工具页里滥用大幅弹簧回弹，会干扰视觉聚焦"
                ],
                "pairs": ["微交互", "视差"],
                "followup": "请帮我对比 ease-out 和 spring 在移动端抽屉弹窗上的具体参数方案，给 2 组可直接复制的 CSS/动效配置。"
              }
            }
          ],
          "children": [
            {
              "name": "第三级细分（可选，适合深挖某一枝）",
              "terms": []
            }
          ]
        }
      ]
    }
  ],
  "labels": {
    "use": "怎么用",
    "tech": "怎么实现",
    "stack": "常用技术和工具",
    "guides": "跟着做一遍",
    "readme": "开头提示语",
    "mapping": ["你的说法 → 行话", "平时会说", "行话", "可以这样提"]
  },
  "guides": [
    { "name": "小任务名", "goal": "做完得到什么", "steps": ["按 `Tab` 切换模式"] }
  ],
  "keys": [
    { "group": "视图", "what": "旋转视角", "mac": "双指拖动", "win": "中键拖动" }
  ],
  "stack": [
    { "group": "哪一环", "name": "工具名", "what": "是什么", "when": "什么时候用" }
  ],
  "starter": [
    { "term": "缓动", "why": "为什么先学" }
  ],
  "mapping": [
    { "say": "动得自然点", "terms": "缓动", "ask": "“卡片滑入用 ease-out，0.35 秒快进慢停”" }
  ],
  "next": [
    "挑「动效与反馈」分支继续往下拆细到具体时长和曲线参数",
    "把我现在的页面截图或草稿贴给你，用这份地图里的行话帮我重写一份优化需求"
  ]
}
```

### 字段要点

- **1–3 级弹性分类**：每个分类节点可同时或单独拥有 `terms`（本层直接展示的词卡）和 `children`（子分类列表）；旧数据的 `subs` 会被脚本自动识别为 `children`。超过 3 级时脚本会打印可读性提醒，但不会强行中止。
- **精细下钻 `detail`**：全部子字段可选。网页端仅在词条包含 `detail` 时显示「展开精细维度」折叠区；Markdown 会紧跟词条输出精简的展开要点。`pairs` 中若写了同清单里的其他词名，网页会自动变成可点击跳转链接。
- **用法高亮与复制**：网页“复制用法句”默认提取 `use` 中最后一对中文引号 `“...”` 内的文字，没有引号时回退到 `copy` 或整条 `use`。若 `use` 里未原样出现中英文词名，用 `highlights` 指定 1–3 个原句中的连续短语。

---

## 二、脚本校验规则（硬错误 vs 软提醒）

运行构建脚本：

```text
<py> <skill-dir>/scripts/build.py <目标目录>/data.json
```

- **硬错误（阻断生成）**：
  - 缺少 `title` 或 `categories`，或总词数为 0；
  - 词条缺少 `zh`、`plain` 或 `use`；
  - 出现重复的 `zh` 词名（会破坏链接与合并定位）；
  - 引用的 `fig` 文件在 `figs/` 下不存在；
  - `highlights` 格式非法或包含不在 `use` 原文中的短语；
  - `detail` 字段结构类型错误（例如 `subterms`/`params` 不是对象数组）。
- **软提醒（仅提示，不阻断生成）**：
  - 某个分组词数 `< 2` 或 `> 8`；
  - 分类嵌套超过 3 层；
  - 词数 `>= 15` 时未提供 `mindmap`；
  - 词数 `>= 40` 时标星词不在 10–15 之间；
  - `starter` 中某词名未匹配到清单词条；
  - `use` 未包含中文双引号且未设置 `copy`；
  - `use` 未自动命中词名且未提供 `highlights`。

---

## 三、存量增量深挖合并（`scripts/merge.py`）

当用户从网页「表达篮」复制出定向深挖追问句，或直接要求“把某一大类/某几个词继续拆细”时，不要重写整份 `data.json`。改为写一份精简的 `patch.json`，运行：

```text
<py> <skill-dir>/scripts/merge.py <已有目录>/data.json <patch.json>
```

脚本行为：
1. 自动把修改前的 `data.json` 完整备份到 `<已有目录>/.backups/data-<时间戳>.json`；
2. 按路径无损合并新增分支、词条、词条精细维度和导图节点；
3. 打印合并统计（新增词数、深挖补充词数、新增导图节点数、备份路径）；
4. 默认自动调用 `scripts/build.py` 重建同名 `.md` 和 `.html`（传 `--no-build` 可仅合并数据）。

### `patch.json` 支持的增量写法

只需要写**本次新增或补充的部分**，其余字段全部省略：

```json
{
  "categories": [
    {
      "name": "一、大类（与已有名称一致则合并进入，不一致则新增大类）",
      "children": [
        {
          "name": "已有小类",
          "children": [
            {
              "name": "本次新拆出的第 3 级细分",
              "terms": [
                {
                  "zh": "新词名",
                  "en": "new term",
                  "level": "进阶",
                  "plain": "白话解释",
                  "use": "不说“……”，说“……”",
                  "detail": {
                    "params": [{ "name": "参数", "options": "范围", "effect": "效果" }]
                  }
                }
              ]
            }
          ]
        }
      ]
    }
  ],
  "term_updates": {
    "缓动": {
      "detail": {
        "subterms": [{ "name": "steps（逐帧阶梯）", "note": "适合像素风或机械翻页感" }],
        "pitfalls": ["不要把长列表每行都设不同缓动曲线，会显得杂乱"],
        "pairs": ["微交互"]
      }
    }
  },
  "mindmap_additions": [
    {
      "parent": "大枝或现有节点名",
      "children": [
        { "name": "新深挖出的子节点", "note": "十来字白话说明" }
      ]
    }
  ],
  "mapping": [
    { "say": "想让翻页像老式机械牌", "terms": "缓动", "ask": "“切换不要平滑过渡，用 steps 阶梯帧做出机械翻页感”" }
  ],
  "next": [
    "围绕「缓动」里的弹簧参数做一份常见移动端组件速查表"
  ]
}
```

合并规则说明：
- **`term_updates`**：按已有词条的 `zh` 精准定位并补充字段（适合只给已有词补 `detail`、`tech`、`fig`，无需复写分类路径）；其中 `detail` 内的 `subterms`、`params`、`pitfalls`、`pairs` 均做去重追加，不覆盖原有条目。
- **`categories`**：同名分类逐层合并，同名已有词条执行字段补充与 `detail` 去重追加，新词条追加到对应层级末尾。
- **`mindmap_additions`**：在已有导图中按 `parent` 名称查找节点并去重追加子节点（未找到时给出清晰提示并跳过，不破坏原导图）。

---

## 四、使用 `scripts/figlib.py` 快速编写（可选）

词条与 SVG 动图较多时，可在输出目录中创建并保留 `make.py`（注意：若后续改用 `merge.py` 直接演进 `data.json`，应明确以 `data.json` 为单一事实源，不要两边同时改）：

```python
import sys
from pathlib import Path

sys.path.insert(0, "<skill-dir>/scripts")  # 替换为实际 Skill 路径
from figlib import *

TERMS = """
# 一、大类
## 小类
### 第三级细分（可选）
* 必学词 | English | 大白话 | 不说“……”，说“……” | 怎么实现 | 来自（可省）
- 普通词 | English | 大白话 | 不说“……”，说“……” |
^ 进阶词 | English | 大白话 | 不说“……”，说“……” | 怎么实现
"""

DETAILS = {
    "必学词": {
        "subterms": [{"name": "子概念", "note": "解决什么细分问题"}],
        "params": [{"name": "关键旋钮", "options": "低 / 中 / 高", "effect": "变化效果"}],
        "pitfalls": ["容易踩的坑"],
        "pairs": ["关联词"],
    }
}

FIGS = {
    "必学词": F("example-fig", "图里在演什么", box(20, 20, 80, 40, AC) + T(60, 110, "说明", MID))
}

go(
    "domain-slug",
    "领域标题",
    "这份地图管哪一块",
    "导图中心",
    """
    大枝 > 叶子=说明; 叶子=说明
    """,
    TERMS,
    FIGS,
    """
    [哪一环]
    工具名 | 是什么 | 什么时候用
    """,
    """
    必学词 | 为什么先学
    """,
    """
    平时会说 | 必学词 | 可以这样提
    """,
    ["接着可以做什么"],
    details=DETAILS,
)
```

`map_from()` 同时支持两套语法：
- 单行快写：`大枝 > 叶子=说明; 叶子=说明`
- 多级缩进大纲（适合 3–4 层导图，每层缩进 2 个空格）：
  ```text
  - 大枝：可选说明
    - 中枝：说明
      - 叶子：说明
  ```
