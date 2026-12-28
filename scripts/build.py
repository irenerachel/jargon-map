#!/usr/bin/env python3
"""行话地图生成器：读 data.json（和同目录的 figs/），写出同名的 .md 和单文件 .html。

用法：python scripts/build.py <清单文件夹>/data.json
支持 1–3 级弹性分类（兼容旧版 subs 字段）、词卡精细下钻（detail）、多级思维导图、
网页「表达篮」组合表达与「接着可以做什么」区块。
"""
from __future__ import annotations

import base64
import copy
import json
import mimetypes
import re
import sys
from pathlib import Path

FIG_LEVELS = ("无", "重点词", "更多动图", "看情况")
# 单独打开 svg（比如在 .md 里）时没有网页的主题色，给它一份默认值；嵌进网页时去掉
STANDALONE = (
    "<style>svg{--accent:#2b67c5;--accent-soft:#e3ebf8;--mark:#ea8b6f;"
    "--line:#dcd8cc;--card:#fbfaf6;--bg:#f4f2ec;--on:#fff;color:#22262e}</style>"
)

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"


def normalize_node(node: dict) -> dict:
    """将分类节点统一整理为 {name, terms, children}，向后兼容旧版 subs。"""
    out = {"name": node.get("name", "")}
    if node.get("note"):
        out["note"] = node["note"]
    out["terms"] = list(node.get("terms") or [])
    raw_children = node.get("children")
    if raw_children is None:
        raw_children = node.get("subs") or []
    out["children"] = [normalize_node(c) for c in raw_children]
    return out


def normalize_data(raw: dict) -> dict:
    """深拷贝并标准化 categories，不改动调用方原始对象。"""
    data = copy.deepcopy(raw)
    data["categories"] = [normalize_node(c) for c in (data.get("categories") or [])]
    return data


def iter_nodes(nodes: list[dict], path: tuple[str, ...] = (), depth: int = 1):
    """深度优先遍历所有分类节点，产出 (node, path_tuple, depth_1_indexed)。"""
    for node in nodes:
        name = (node.get("name") or "").strip()
        cur_path = path + ((name,) if name else ())
        yield node, cur_path, depth
        if node.get("children"):
            yield from iter_nodes(node["children"], cur_path, depth + 1)


def iter_terms(data: dict):
    """遍历全部词条，产出 (term, path_tuple)。"""
    for node, cur_path, _ in iter_nodes(data.get("categories") or []):
        for t in node.get("terms") or []:
            yield t, cur_path


def _check_detail(t: dict, errs: list[str]) -> None:
    detail = t.get("detail")
    if detail is None:
        return
    zh = t.get("zh", "?")
    if not isinstance(detail, dict):
        errs.append(f"「{zh}」的 detail 必须是对象")
        return
    for key in ("subterms", "params"):
        val = detail.get(key)
        if val is not None:
            if not isinstance(val, list) or any(not isinstance(x, dict) for x in val):
                errs.append(f"「{zh}」的 detail.{key} 必须是对象数组")
    for key in ("pitfalls", "pairs"):
        val = detail.get(key)
        if val is not None:
            if not isinstance(val, list) or any(not isinstance(x, str) for x in val):
                errs.append(f"「{zh}」的 detail.{key} 必须是字符串数组")
    if detail.get("followup") is not None and not isinstance(detail.get("followup"), str):
        errs.append(f"「{zh}」的 detail.followup 必须是字符串")


def check(data: dict, folder: Path):
    """区分硬错误（阻断生成）与软提醒（仅提示，不阻断）。"""
    errs: list[str] = []
    warns: list[str] = []
    seen: set[str] = set()
    stars = 0
    total = 0

    if not data.get("title"):
        errs.append("缺少顶层字段 title")
    if not data.get("categories"):
        errs.append("缺少分类 categories")

    for node, cur_path, depth in iter_nodes(data.get("categories") or []):
        label = " / ".join(cur_path) or "(未命名分组)"
        if depth > 3:
            warns.append(f"「{label}」嵌套已达 {depth} 级，超过 3 级可能降低浏览效率")
        terms = node.get("terms") or []
        if terms and len(terms) < 2 and not node.get("children"):
            warns.append(f"「{label}」当前只有 {len(terms)} 个词，如无独立必要可考虑并入相邻分组")
        if len(terms) > 8:
            warns.append(f"「{label}」有 {len(terms)} 个词（超过 8 个），可按需再细分子类")
        if "基础" in node.get("name", "") and any(t.get("level") == "进阶" for t in terms):
            warns.append(f"「{label}」名称含“基础”，但包含进阶词")

        for t in terms:
            total += 1
            if t.get("star"):
                stars += 1
            for k in ("zh", "plain", "use"):
                if not t.get(k):
                    errs.append(f"「{t.get('zh', '?')}」缺少必填字段 {k}")
            zh = t.get("zh")
            if not zh:
                continue
            if zh in seen:
                errs.append(f"重复的词：{zh}")
            seen.add(zh)
            if t.get("fig") and not (folder / "figs" / t["fig"]).exists():
                errs.append(f"「{zh}」找不到配图 figs/{t['fig']}")

            _check_detail(t, errs)

            use_text = t.get("use", "")
            if use_text and "“" not in use_text and not t.get("copy"):
                warns.append(f"「{zh}」的用法句没有中文引号“”且未设 copy，复制按钮将复制整句")

            chosen = t.get("highlights")
            if chosen is not None:
                if not isinstance(chosen, list) or any(
                    not isinstance(w, str) or not w or w not in use_text for w in chosen
                ):
                    errs.append(f"「{zh}」的 highlights 必须是存在于 use 原文中的非空短语数组")
            elif use_text:
                names = [
                    w
                    for lb in (zh, t.get("en") or "")
                    for w in lb.split(" / ")
                    if w
                ]
                matched = any(
                    re.search(
                        (r"(?<![A-Za-z])" if re.match(r"[A-Za-z]", w) else "")
                        + re.escape(w)
                        + (r"(?![A-Za-z])" if re.match(r"[A-Za-z]", w[-1]) else ""),
                        use_text,
                        re.I,
                    )
                    for w in names
                )
                if not matched:
                    warns.append(f"「{zh}」的用法句未直接命中词名，建议补充 highlights 短语")

    if total == 0:
        errs.append("清单里没有任何词条")
    if total >= 40 and not 10 <= stars <= 15:
        warns.append(f"当前标 ★ 核心词有 {stars} 个（大型清单通常建议 10–15 个以突出重点）")
    if total >= 15 and not data.get("mindmap"):
        warns.append("当前未配置全景思维导图 mindmap（完整地图建议补充以建立全局位置感）")

    for s in data.get("starter") or []:
        if s.get("term") not in seen:
            warns.append(f"「先学这几个」里的「{s.get('term', '')}」不在词条清单中，网页将按普通文本展示")

    figs_opt = (data.get("options") or {}).get("figs")
    if figs_opt and figs_opt not in FIG_LEVELS:
        warns.append(f"options.figs 写的是“{figs_opt}”，常见值为 {'、'.join(FIG_LEVELS)}")

    return errs, warns, total, stars


def outline(node: dict, depth: int = 0) -> list[str]:
    prefix = "  " * depth + "- "
    label = f"**{node['name']}**" if depth < 2 else node["name"]
    line = prefix + label
    if node.get("note"):
        line += "：" + node["note"]
    out = [line]
    for c in node.get("children") or []:
        out += outline(c, depth + 1)
    return out


def cell(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")


def _render_terms_md(terms: list[dict], use_label: str, tech_label: str, group_name: str) -> list[str]:
    if not terms:
        return []
    lines: list[str] = []
    has_from = any(t.get("from") for t in terms)
    has_tech = any(t.get("tech") for t in terms)
    header = (
        "| 词 | "
        + ("来自 | " if has_from else "")
        + f"大白话 | {use_label} |"
        + (f" {tech_label} |" if has_tech else "")
    )
    sep = (
        "|---|"
        + ("---|" if has_from else "")
        + "---|---|"
        + ("---|" if has_tech else "")
    )
    lines += [header, sep]
    for t in terms:
        name = ("★ " if t.get("star") else "") + t["zh"]
        if t.get("en") and t["en"] != t["zh"]:
            name += " " + t["en"]
        lvl = t.get("level")
        if lvl and lvl != "基础" and lvl not in group_name:
            name += f"〔{lvl}〕"
        row = (
            [cell(name)]
            + ([cell(t.get("from", ""))] if has_from else [])
            + [cell(t["plain"]), cell(t["use"])]
        )
        if has_tech:
            row.append(cell(t.get("tech", "")))
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # 输出精细下钻与图解
    for t in terms:
        detail = t.get("detail")
        if detail and any(detail.get(k) for k in ("subterms", "params", "pitfalls", "pairs", "followup")):
            lines.append(f"**{t['zh']} · 精细维度**")
            if detail.get("subterms"):
                subs = "；".join(
                    f"`{x.get('name', '')}`（{x.get('note', '')}）" if x.get("note") else f"`{x.get('name', '')}`"
                    for x in detail["subterms"]
                )
                lines.append(f"- 细分概念：{subs}")
            if detail.get("params"):
                ps = "；".join(
                    f"{x.get('name', '')}（{x.get('options', '')}"
                    + (f" → {x['effect']}" if x.get("effect") else "")
                    + "）"
                    for x in detail["params"]
                )
                lines.append(f"- 可调参数：{ps}")
            if detail.get("pitfalls"):
                lines.append("- 避坑反例：" + "；".join(detail["pitfalls"]))
            if detail.get("pairs"):
                lines.append("- 常见搭配：" + "、".join(detail["pairs"]))
            if detail.get("followup"):
                lines.append(f"- 继续深挖：`{detail['followup']}`")
            lines.append("")
        if t.get("fig"):
            lines += [f"![{t['zh']}：{t.get('figcap', '')}](figs/{t['fig']})", ""]
    return lines


def _render_category_md(node: dict, depth: int, use_label: str, tech_label: str) -> list[str]:
    lines: list[str] = []
    name = (node.get("name") or "").strip()
    if name:
        hashes = "#" * min(depth + 1, 6)
        lines += [f"{hashes} {name}", ""]
    if node.get("note"):
        lines += [f"> {node['note']}", ""]
    if node.get("terms"):
        lines += _render_terms_md(node["terms"], use_label, tech_label, name)
    for child in node.get("children") or []:
        lines += _render_category_md(child, depth + 1, use_label, tech_label)
    if depth == 1:
        lines += ["---", ""]
    return lines


def to_md(data: dict, total: int, stars: int) -> str:
    all_terms = [t for t, _ in iter_terms(data)]
    adv = sum(t.get("level") and t.get("level") != "基础" for t in all_terms)
    detailed = sum(bool(t.get("detail")) for t in all_terms)
    labels = data.get("labels") or {}
    tech_label = labels.get("tech", "怎么实现")
    readme = labels.get("readme", "每个词的“怎么用”可直接对 AI 说；网页版支持词卡精细下钻与「表达篮」多词组合。")
    use_label = labels.get("use", "怎么用")

    lines = [f"# {data['title']}", ""]
    if data.get("updated"):
        lines.append(f"- **整理日期**：{data['updated']}")
    if data.get("scope"):
        lines.append(f"- **适用范围**：{data['scope']}")
    lines.append(f"- **怎么读**：先看全景图，再看带 ★ 的 {stars} 个核心词。{readme}")
    summary = f"- **规模**：共 {total} 个词"
    extras = []
    if adv:
        extras.append(f"{adv} 个进阶/细分词")
    if detailed:
        extras.append(f"{detailed} 个含精细下钻")
    if extras:
        summary += "（" + "，".join(extras) + "）"
    summary += f"，分 {len(data['categories'])} 大类。同名网页版支持搜索、下钻展开、表达篮组合与一键复制。"
    lines += [summary, "", "---", ""]

    if data.get("mindmap"):
        lines += ["## 先看全景", ""] + outline(data["mindmap"]) + ["", "---", ""]

    if data.get("starter"):
        lines += ["## 先学这几个", ""]
        lines += [f"{i}. **{s['term']}**：{s['why']}" for i, s in enumerate(data["starter"], 1)]
        lines += ["", "---", ""]

    if data.get("mapping"):
        m0 = labels.get("mapping", ["你的说法 → 行话", "平时会说", "行话", "可以这样提"])
        lines += [f"## {m0[0]}", "", f"| {m0[1]} | {m0[2]} | {m0[3]} |", "|---|---|---|"]
        lines += [f"| {cell(m['say'])} | {cell(m['terms'])} | {cell(m['ask'])} |" for m in data["mapping"]]
        lines += ["", "---", ""]

    if data.get("guides"):
        lines += ["## " + labels.get("guides", "跟着做一遍"), ""]
        for g in data["guides"]:
            lines += [f"### {g['name']}", "", g.get("goal", ""), ""]
            lines += [f"{i}. {x}" for i, x in enumerate(g.get("steps") or [], 1)]
            lines.append("")
        lines += ["---", ""]

    for c in data["categories"]:
        lines += _render_category_md(c, 1, use_label, tech_label)

    if data.get("keys"):
        lines += ["## 快捷键", "", "| 哪一类 | 做什么 | Mac | Windows |", "|---|---|---|---|"]
        lines += [
            f"| {cell(k.get('group', ''))} | {cell(k['what'])} | {cell(k['mac'])} | {cell(k.get('win') or k['mac'])} |"
            for k in data["keys"]
        ]
        lines += ["", "---", ""]

    if data.get("stack"):
        lines += ["## " + labels.get("stack", "常用技术和工具"), "", "| 名字 | 哪一环 | 是什么 | 什么时候用 |", "|---|---|---|---|"]
        lines += [
            f"| **{cell(s['name'])}** | {cell(s.get('group', ''))} | {cell(s['what'])} | {cell(s['when'])} |"
            for s in data["stack"]
        ]
        lines += ["", "---", ""]

    if data.get("next"):
        lines += ["## 接着可以做什么", ""] + [f"- {n}" for n in data["next"]] + [""]

    return "\n".join(lines)


def to_html(data: dict, folder: Path, total: int) -> str:
    html_data = copy.deepcopy(data)
    for t, _ in iter_terms(html_data):
        if not t.get("fig"):
            continue
        p = folder / "figs" / t["fig"]
        if p.suffix.lower() == ".svg":
            raw = p.read_text(encoding="utf-8")
            if STANDALONE not in raw:
                p.write_text(
                    re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + STANDALONE, raw, count=1),
                    encoding="utf-8",
                    newline="\n",
                )
            t["figsvg"] = raw.replace(STANDALONE, "")
        else:
            mime = mimetypes.guess_type(p.name)[0] or "image/png"
            t["figimg"] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

    search = (
        f"{html_data['title']}：{total} 个专业术语的交互查询页。"
        "支持全景思维导图、多级分类、词卡精细下钻（子概念/参数/避坑）、搜索筛选与「表达篮」多词组合复制。"
    )
    blob = json.dumps(html_data, ensure_ascii=False).replace("</", "<\\/")
    return (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("__TITLE__", html_data["title"])
        .replace("__SEARCH__", search.replace('"', "'"))
        .replace("/*__DATA__*/null", blob)
    )


def build(src_path: str | Path) -> tuple[Path, Path, int, int]:
    """校验 data.json 并生成同名 .md 和 .html，返回 (md_path, html_path, total, stars)。"""
    src = Path(src_path).resolve()
    raw = json.loads(src.read_text(encoding="utf-8"))
    data = normalize_data(raw)
    errs, warns, total, stars = check(data, src.parent)
    if errs:
        raise SystemExit("检查未通过（硬错误）：\n- " + "\n- ".join(errs))
    for w in warns:
        print("提醒：" + w)

    stem = data.get("file") or data["title"]
    md_path = src.parent / f"{stem}.md"
    html_path = src.parent / f"{stem}.html"
    md_path.write_text(to_md(data, total, stars), encoding="utf-8", newline="\n")
    html_path.write_text(to_html(data, src.parent, total), encoding="utf-8", newline="\n")
    print(f"完成：{total} 个词，{stars} 个 ★ → {md_path} 和 {html_path}")
    return md_path, html_path, total, stars


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(sys.argv[1])


if __name__ == "__main__":
    main()
