#!/usr/bin/env python3
"""行话清单生成器：读 data.json（和同目录的 figs/），写出同名的 .md 和 .html。

用法：python3 build.py <清单文件夹>/data.json
data.json 的结构见 SKILL.md「数据格式」。网页是单文件，配图会被内嵌进去。
"""
import base64, json, mimetypes, re, sys
from pathlib import Path

FIG_LEVELS = ("无", "重点词", "更多动图", "看情况")
# 单独打开 svg（比如在 .md 里）时没有网页的主题色，给它一份默认值；嵌进网页时去掉
STANDALONE = "<style>svg{--accent:#2b67c5;--accent-soft:#e3ebf8;--mark:#ea8b6f;--line:#dcd8cc;--card:#fbfaf6;--bg:#f4f2ec;--on:#fff;color:#22262e}</style>"

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"


def check(data, folder):
    """errs 是硬检查，不过就退出；warns 只提醒。"""
    errs, warns, seen, stars, total = [], [], set(), 0, 0
    for c in data["categories"]:
        for s in c["subs"]:
            if len(s["terms"]) < 2:
                errs.append(f"「{c['name']} / {s.get('name','')}」只有 {len(s['terms'])} 个词，并进别的类")
            if len(s["terms"]) > 8:
                warns.append(f"「{c['name']} / {s.get('name','')}」有 {len(s['terms'])} 个词，超过 8 个，可以再分")
            if "基础" in s.get("name", "") and any(t.get("level") == "进阶" for t in s["terms"]):
                warns.append(f"「{c['name']} / {s['name']}」叫基础，里面却有进阶词")
            for t in s["terms"]:
                total += 1
                stars += 1 if t.get("star") else 0
                for k in ("zh", "plain", "use"):
                    if not t.get(k):
                        errs.append(f"「{t.get('zh','?')}」缺 {k}")
                if not t.get("zh"):
                    continue
                if t.get("fig") and not (folder / "figs" / t["fig"]).exists():
                    errs.append(f"「{t['zh']}」找不到配图 figs/{t['fig']}")
                if t["zh"] in seen:
                    errs.append(f"重复的词：{t['zh']}")
                seen.add(t["zh"])
                if t.get("level") not in (None, "基础", "进阶"):
                    errs.append(f"「{t['zh']}」的 level 只能是 基础 或 进阶")
                if t.get("level") == "进阶" and t.get("star"):
                    errs.append(f"「{t['zh']}」是进阶词，不标 ★")
                if "“" not in t.get("use", "") and not t.get("copy"):
                    errs.append(f"「{t['zh']}」的用法里没有带引号的可复制句子")
    if total >= 40 and not 10 <= stars <= 15:
        errs.append(f"★ 有 {stars} 个，应在 10–15 之间")
    if not data.get("mindmap"):
        errs.append("缺思维导图 mindmap")
    names = {t["zh"] for c in data["categories"] for s in c["subs"] for t in s["terms"] if t.get("zh")}
    for s in data.get("starter", []):
        if s["term"] not in names:
            errs.append(f"「先学」里的 {s['term']} 不在清单里")
    figs = data.get("options", {}).get("figs")
    if figs and figs not in FIG_LEVELS:
        warns.append(f"options.figs 写的是“{figs}”，应为 {'、'.join(FIG_LEVELS)} 之一")
    return errs, warns, total, stars


def outline(node, depth=0):
    line = "  " * depth + "- " + ("**" + node["name"] + "**" if depth < 2 else node["name"])
    if node.get("note"):
        line += "：" + node["note"]
    out = [line]
    for c in node.get("children", []):
        out += outline(c, depth + 1)
    return out


def cell(s):
    return s.replace("|", "\\|").replace("\n", " ")


def to_md(data, total, stars):
    adv = sum(t.get("level") == "进阶" for c in data["categories"] for s in c["subs"] for t in s["terms"])
    tech_label = data.get("labels", {}).get("tech", "怎么实现")
    readme = data.get("labels", {}).get("readme", "每个词的“怎么用”可以直接抄去对 AI 说。")
    use_label = data.get("labels", {}).get("use", "怎么用")
    L = [f"# {data['title']}", ""]
    if data.get("updated"):
        L += [f"- **整理日期**：{data['updated']}"]
    if data.get("scope"):
        L += [f"- **管哪一块**：{data['scope']}"]
    L += [f"- **怎么读**：先看全景图，再看带 ★ 的 {stars} 个词。{readme}",
          f"- **一共 {total} 个词**（其中 {adv} 个进阶词），分 {len(data['categories'])} 类。同名的网页版可以搜索、筛选、一键复制。", "", "---", "",
          "## 先看全景", ""]
    L += outline(data["mindmap"]) + ["", "---", ""]
    if data.get("starter"):
        L += ["## 先学这几个", ""]
        L += [f"{i}. **{s['term']}**：{s['why']}" for i, s in enumerate(data["starter"], 1)] + ["", "---", ""]
    if data.get("mapping"):
        m0 = data.get("labels", {}).get("mapping", ["你的说法 → 行话", "平时会说", "行话", "可以这样提"])
        L += [f"## {m0[0]}", "", f"| {m0[1]} | {m0[2]} | {m0[3]} |", "|---|---|---|"]
        L += [f"| {cell(m['say'])} | {cell(m['terms'])} | {cell(m['ask'])} |" for m in data["mapping"]] + ["", "---", ""]
    if data.get("guides"):
        L += ["## " + data.get("labels", {}).get("guides", "跟着做一遍"), ""]
        for g in data["guides"]:
            L += [f"### {g['name']}", "", g["goal"], ""] + [f"{i}. {x}" for i, x in enumerate(g["steps"], 1)] + [""]
        L += ["---", ""]
    for c in data["categories"]:
        L += [f"## {c['name']}", ""]
        for s in c["subs"]:
            if s.get("name"):
                L += [f"### {s['name']}", ""]
            has_from = any(t.get("from") for t in s["terms"])
            has_tech = any(t.get("tech") for t in s["terms"])
            L += ["| 词 | " + ("来自 | " if has_from else "") + f"大白话 | {use_label} |" + (f" {tech_label} |" if has_tech else ""),
                  "|---|" + ("---|" if has_from else "") + "---|---|" + ("---|" if has_tech else "")]
            for t in s["terms"]:
                name = ("★ " if t.get("star") else "") + t["zh"] + (" " + t["en"] if t.get("en") and t["en"] != t["zh"] else "")
                name += "〔进阶〕" if t.get("level") == "进阶" and s.get("name") != "进阶" else ""
                row = [cell(name)] + ([cell(t.get("from", ""))] if has_from else []) + [cell(t["plain"]), cell(t["use"])]
                row += [cell(t.get("tech", ""))] if has_tech else []
                L.append("| " + " | ".join(row) + " |")
            L.append("")
            for t in s["terms"]:
                if t.get("fig"):
                    L += [f"![{t['zh']}：{t.get('figcap','')}](figs/{t['fig']})", ""]
        L += ["---", ""]
    if data.get("keys"):
        L += ["## 快捷键", "", "| 哪一类 | 做什么 | Mac | Windows |", "|---|---|---|---|"]
        L += [f"| {cell(k.get('group',''))} | {cell(k['what'])} | {cell(k['mac'])} | {cell(k.get('win') or k['mac'])} |" for k in data["keys"]] + ["", "---", ""]
    if data.get("stack"):
        L += ["## " + data.get("labels", {}).get("stack", "常用技术和工具"), "", "| 名字 | 哪一环 | 是什么 | 什么时候用 |", "|---|---|---|---|"]
        L += [f"| **{cell(s['name'])}** | {cell(s.get('group',''))} | {cell(s['what'])} | {cell(s['when'])} |" for s in data["stack"]] + ["", "---", ""]
    if data.get("next"):
        L += ["## 接着可以做什么", ""] + [f"- {n}" for n in data["next"]] + [""]
    return "\n".join(L)


def to_html(data, folder, total):
    for c in data["categories"]:
        for s in c["subs"]:
            for t in s["terms"]:
                if not t.get("fig"):
                    continue
                p = folder / "figs" / t["fig"]
                if p.suffix == ".svg":
                    raw = p.read_text(encoding="utf-8")
                    if STANDALONE not in raw:
                        p.write_text(re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + STANDALONE, raw, count=1), encoding="utf-8")
                    t["figsvg"] = raw.replace(STANDALONE, "")
                else:
                    mime = mimetypes.guess_type(p.name)[0] or "image/png"
                    t["figimg"] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
    search = (f"{data['title']}：{total} 个专业术语的查询页。开头是这个领域的全景思维导图，下面每个词有一句大白话解释和一句可以直接照着说的用法。"
              "可以搜索、按分类筛选、只看必学的词，点按钮复制行话或用法句。也叫术语表、行话清单、glossary。")
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (TEMPLATE.read_text(encoding="utf-8")
            .replace("__TITLE__", data["title"]).replace("__SEARCH__", search.replace('"', "'"))
            .replace("/*__DATA__*/null", blob))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]).resolve()
    data = json.loads(src.read_text(encoding="utf-8"))
    errs, warns, total, stars = check(data, src.parent)
    if errs:
        sys.exit("检查没过：\n- " + "\n- ".join(errs))
    for w in warns:
        print("提醒：" + w)
    stem = data.get("file") or data["title"]
    for c in data["categories"]:
        for sub in c["subs"]:
            for t in sub["terms"]:
                u = t["use"]
                chosen = t.get("highlights", [])
                if not isinstance(chosen, list) or any(not isinstance(w,str) or not w or w not in u for w in chosen):
                    raise SystemExit("highlights 请使用用法原句中的短语数组：" + t["zh"])
                names = [w for label in (t["zh"], t.get("en") or "") for w in label.split(" / ") if w]
                if not chosen and not any(re.search((r"(?<![A-Za-z])" if re.match("[A-Za-z]",w) else "")+re.escape(w)+(r"(?![A-Za-z])" if re.match("[A-Za-z]",w[-1]) else ""),u,re.I) for w in names):
                    print("提醒：请为用法补充 highlights 关键短语：" + t["zh"])
    md = to_md(data, total, stars)
    (src.parent / f"{stem}.html").write_text(to_html(data, src.parent, total), encoding="utf-8")
    (src.parent / f"{stem}.md").write_text(md, encoding="utf-8")
    print(f"完成：{total} 个词，{stars} 个 ★ → {src.parent}/{stem}.md 和 .html")


if __name__ == "__main__":
    main()
