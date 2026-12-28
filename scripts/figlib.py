"""行话地图的小工具：写图解 SVG 和 data.json 时少打字。

用法：清单文件夹里放一个 make.py，留着不删（若后续改用 merge.py 增量演进 data.json，以 data.json 为准）：
    import sys
    sys.path.insert(0, "<本 skill 所在文件夹>/scripts")   # 换成实际路径
    from figlib import *
    go(slug, title, scope, root, 导图文本, 词文本, figs, 工具文本, 先学文本, 对照文本, next列表,
       details=精细下钻字典, labels=…, guides=…, keys=…)
图解一律 viewBox 宽 320；颜色只用 currentColor 和下面几个主题变量，深浅主题都看得清。
GOOD / WARN / BAD 只给“对、警告、错”这类本身就是讲颜色含义的图用。
"""
import datetime
import json
import re
import sys
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as builder

AC, MK, SOFT, LN = "var(--accent)", "var(--mark)", "var(--accent-soft)", "var(--line)"
ON = "var(--on,#fff)"  # 压在 AC / MK 色块上的字，浅色主题白、深色主题深
GOOD, WARN, BAD = "#2e9e6a", "#d99a1c", "#d5524a"
MID, END = 'text-anchor="middle"', 'text-anchor="end"'
R = 'repeatCount="indefinite"'


def H(h=140):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 {h}" font-size="11">'


def T(x, y, s, extra=""):
    """灰一点的说明小字。"""
    return f'<text x="{x}" y="{y}" fill="currentColor" opacity=".65" {extra}>{s}</text>'


def an(attr, vals, kt, dur, extra=""):
    """<animate>：vals 和 kt 用分号隔开，dur 是秒。"""
    return f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}" dur="{dur}s" {extra} {R}/>'


def at(typ, vals, kt, dur, extra=""):
    """<animateTransform>：typ 是 translate / scale / rotate。"""
    return f'<animateTransform attributeName="transform" type="{typ}" values="{vals}" keyTimes="{kt}" dur="{dur}s" {extra} {R}/>'


def sp(ks):
    """缓动曲线：每一段一组 'x1 y1 x2 y2'，用分号隔开。"""
    return f"calcMode='spline' keySplines='{ks}'"


def frame(i, x=10, y=10, w=300, h=100, rx=8):
    """一个画框的裁剪区，配合 clip-path="url(#jm-<i>)"。同一页里 i 不能重复。"""
    return f'<clipPath id="jm-{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'


def border(x=10, y=10, w=300, h=100, rx=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{LN}" stroke-width="1.5"/>'


def track(y, x1=56, x2=300):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{LN}" stroke-width="2"/>'


def box(x, y, w, h, fill="currentColor", op=1, rx=4, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" opacity="{op}" {extra}/>'


def term(zh, en, plain, use, tech=None, star=False, adv=False, frm=None, highlights=None, detail=None, level=None):
    t = {
        "zh": zh,
        "en": en,
        "star": star,
        "level": level or ("进阶" if adv else "基础"),
        "plain": plain,
        "use": use,
    }
    if highlights:
        t["highlights"] = highlights
    if tech:
        t["tech"] = tech
    if frm:
        t["from"] = frm
    if detail:
        t["detail"] = detail
    return t


def leaf(name, note=""):
    d = {"name": name}
    if note:
        d["note"] = note
    return d


def write(folder, data, figs):
    """figs: {词的中文名: (文件名不带后缀, 图注, svg 字符串)}。校验后写 figs/ 和 data.json。"""
    folder = Path(folder)
    (folder / "figs").mkdir(parents=True, exist_ok=True)
    norm = builder.normalize_data(data)
    names = {t["zh"]: t for t, _ in builder.iter_terms(norm) if t.get("zh")}
    for zh, (fn, cap, svg) in (figs or {}).items():
        if zh not in names:
            raise SystemExit(f"图解对应的词不在清单里：{zh}")
        try:
            xml.dom.minidom.parseString(svg)
        except Exception as e:
            raise SystemExit(f"{fn}.svg 不是合法的 SVG：{e}")
        if re.search(r'<text[^>]*fill="#fff"', svg):
            print(f"提醒：{fn} 有写死的白字，压在主色上请改用 ON")
        (folder / "figs" / f"{fn}.svg").write_text(svg, encoding="utf-8", newline="\n")
        names[zh]["fig"], names[zh]["figcap"] = f"{fn}.svg", cap
    norm.setdefault("updated", datetime.date.today().isoformat())
    (folder / "data.json").write_text(json.dumps(norm, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    adv_cnt = sum(t.get("level") and t.get("level") != "基础" for t in names.values())
    print(f"{len(names)} 个词，{adv_cnt} 个进阶/细分，{len(figs or {})} 张图解 → {folder}/data.json")


# ---------- 画图小件 ----------
INK = "currentColor"
DISC = 'calcMode="discrete"'
def tx(x, y, s, size=11, fill=INK, w=500, a="", op=1): return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" opacity="{op}" {a}>{s}</text>'
def cir(x, y, r, fill=AC, op=1, inner=""): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" opacity="{op}">{inner}</circle>'
def ell(x, y, rx, ry, fill=AC, op=1, inner=""): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{op}">{inner}</ellipse>'
def poly(pts, fill=AC, op=1, extra=""): return f'<polygon points="{pts}" fill="{fill}" opacity="{op}" {extra}/>'
def shape(d, fill=AC, op=1, extra=""): return f'<path d="{d}" fill="{fill}" opacity="{op}" {extra}/>'
def line(x1, y1, x2, y2, c=INK, w=2, op=.5, extra=""): return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" opacity="{op}" {extra}/>'
def path(d, c=AC, w=2.5, extra=""): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" {extra}/>'
def dash(d, c=INK): return path(d, c, 1.5, 'stroke-dasharray="4 4" opacity=".6"')
def ring(x, y, w, h, c=MK, rx=6, dashed=False): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{c}" stroke-width="2" ' + ('stroke-dasharray="4 4"/>' if dashed else "/>")
def card(x, y, w, h, rx=8): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="var(--card)" stroke="{LN}" stroke-width="1.5"/>'
def bar(x, y, w, h=6, op=.35, f=INK): return box(x, y, w, h, f, op, 3)
def btn(x, y, s, w=60, h=22, f=AC, c=ON): return box(x, y, w, h, f, 1, 6) + tx(x + w/2, y + h/2 + 4, s, 11, c, 600, MID)
def node(x, y, s, w=56, f=SOFT): return box(x - w/2, y - 12, w, 24, f, 1, 6) + tx(x, y + 4, s, 11, ON if f in (AC, MK) else INK, 500, MID)
def arrow(x, y, l=30): return path(f"M{x} {y} H{x+l} M{x+l-7} {y-6} L{x+l} {y} L{x+l-7} {y+6}", MK)
def lab2(a, b, y=124): return T(80, y, a, MID) + T(240, y, b, MID)
def ground(y=100): return line(10, y, 310, y)
def cursor(x, y): return f'<path d="M{x} {y} l0 16 l4 -4 l4 8 l3 -1.5 l-4 -7.5 l6 0 Z" fill="{INK}" stroke="var(--card)" stroke-width="1"/>'
def man(x, y, f=AC, op=1, k=1): return cir(x, y - 34*k, 8*k, f, op) + box(x - 8*k, y - 25*k, 16*k, 25*k, f, op, 6*k)
def tree(x, y, k=1, f=AC, op=.8): return box(x - 2*k, y - 22*k, 4*k, 22*k, INK, .5, 1) + cir(x, y - 34*k, 17*k, f, op)
def bush(x, y, k=1, f=AC, op=.55): return shape(f"M{x-14*k} {y} a{14*k} {12*k} 0 0 1 {28*k} 0 Z", f, op)
def cube(x, y, s, f=AC, a=1, b=.7, c=.45):
    """等距小方块：x,y 是中心顶点，a/b/c 是右、左、上三个面的不透明度。"""
    h = s / 2
    return poly(f"{x},{y-s} {x+s},{y-h} {x},{y} {x-s},{y-h}", f, c) + poly(f"{x-s},{y-h} {x},{y} {x},{y+s} {x-s},{y+h}", f, b) + poly(f"{x+s},{y-h} {x},{y} {x},{y+s} {x+s},{y+h}", f, a)
def show(v, kt, dur, body): return f'<g>{an("opacity", v, kt, dur, DISC)}{body}</g>'
def fade(v, kt, dur, body): return f'<g>{an("opacity", v, kt, dur)}{body}</g>'
def move(v, kt, dur, body, ks=None): return f'<g>{at("translate", v, kt, dur, sp(ks) if ks else "")}{body}</g>'
def spin(v, kt, dur, body): return f'<g>{at("rotate", v, kt, dur)}{body}</g>'


# ---------- 用纯文本写整份清单 ----------
def _cols(line, n):
    c = [x.strip() for x in line.split(" | ")]
    return c + [""] * (n - len(c))


def terms_from(text, details=None):
    """支持 1–3 级弹性分类：
    # 大类 / ## 二级子类 / ### 三级细分
    `* 词 | 英文 | 大白话 | 用法 | 怎么实现 | 来自`，行首 * 必学、^ 进阶、- 普通；后两列可省。
    """
    details = details or {}
    cats = []
    cur_l1 = cur_l2 = cur_l3 = None
    for ln in filter(None, (l.strip() for l in text.splitlines())):
        if ln.startswith("### "):
            if not cur_l1:
                raise SystemExit("三级分类前面要先有一行 # 大类")
            if not cur_l2:
                cur_l2 = {"name": "", "terms": [], "children": []}
                cur_l1["children"].append(cur_l2)
            cur_l3 = {"name": ln[4:].strip(), "terms": [], "children": []}
            cur_l2["children"].append(cur_l3)
        elif ln.startswith("## "):
            if not cur_l1:
                raise SystemExit("二级分类前面要先有一行 # 大类")
            cur_l2 = {"name": ln[3:].strip(), "terms": [], "children": []}
            cur_l1["children"].append(cur_l2)
            cur_l3 = None
        elif ln.startswith("# "):
            cur_l1 = {"name": ln[2:].strip(), "terms": [], "children": []}
            cats.append(cur_l1)
            cur_l2 = cur_l3 = None
        elif ln[:3] in ("*^ ", "^* ") or ln[:2] in ("* ", "^ ", "- "):
            is_both = ln[:3] in ("*^ ", "^* ")
            body = ln[3:] if is_both else ln[2:]
            c = _cols(body, 6)
            if not (c[2] and c[3]):
                raise SystemExit(f"这行列数不够：{ln[:40]}")
            if not cur_l1:
                raise SystemExit("词前面要先有一行 # 大类")
            target = cur_l3 or cur_l2 or cur_l1
            target["terms"].append(
                term(
                    c[0],
                    c[1],
                    c[2],
                    c[3],
                    c[4] or None,
                    is_both or ln[0] == "*",
                    is_both or ln[0] == "^",
                    c[5] or None,
                    detail=details.get(c[0]),
                )
            )
        else:
            raise SystemExit(f"看不懂这一行：{ln[:40]}")
    return cats


def map_from(name, text):
    """支持两种导图写法：
    1) 单行快写：`枝名 > 叶=说明; 叶=说明`
    2) 多级缩进大纲（2 空格缩进）：`- 节点：说明` 或 `- 节点=说明`
    """
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    if not lines:
        return {"name": name, "children": []}
    if any(l.lstrip().startswith("- ") for l in lines):
        root = {"name": name, "children": []}
        stack = [(-1, root)]
        for raw in lines:
            indent = len(raw) - len(raw.lstrip(" "))
            body = raw.lstrip(" ")
            if body.startswith("- "):
                body = body[2:].strip()
            if "：" in body:
                n_name, note = body.split("：", 1)
            elif "=" in body:
                n_name, note = body.split("=", 1)
            else:
                n_name, note = body, ""
            node_obj = leaf(n_name.strip(), note.strip())
            while len(stack) > 1 and stack[-1][0] >= indent:
                stack.pop()
            stack[-1][1].setdefault("children", []).append(node_obj)
            stack.append((indent, node_obj))
        return root

    kids = []
    for ln in (l.strip() for l in lines):
        b, rest = ln.split(" > ", 1)
        leaves = []
        for x in rest.split(";"):
            x = x.strip()
            if not x:
                continue
            if "=" in x:
                k, v = map(str.strip, x.split("=", 1))
                leaves.append(leaf(k, v))
            else:
                leaves.append(leaf(x))
        kids.append({"name": b.strip(), "children": leaves})
    return {"name": name, "children": kids}


def rows(text, *keys):
    """每行一条，列用 ` | ` 隔开，按 keys 变成字典；`[组名]` 单独一行表示下面的都属于这一组。"""
    out, g = [], None
    for ln in filter(None, (l.strip() for l in (text or "").splitlines())):
        if ln.startswith("[") and ln.endswith("]"):
            g = ln[1:-1]
            continue
        d = dict(zip(keys, _cols(ln, len(keys))))
        if g:
            d["group"] = g
        out.append(d)
    return out


def guides_from(text):
    """`# 任务名 | 做完得到什么`，下面每行一步；按键用反引号包起来。"""
    out = []
    for ln in filter(None, (l.strip() for l in (text or "").splitlines())):
        if ln.startswith("# "):
            n, g = _cols(ln[2:], 2)
            out.append({"name": n, "goal": g, "steps": []})
        else:
            out[-1]["steps"].append(ln)
    return out


def F(fn, cap, body, h=130):
    """一张图：文件名、图注、画的内容。"""
    return (fn, cap, H(h) + body + "</svg>")


def go(
    slug,
    title,
    scope,
    root,
    mp,
    terms,
    figs,
    stack,
    starter,
    mapping,
    nxt,
    figs_level="看情况",
    tech=True,
    details=None,
    **extra,
):
    """纯文本 → data.json、figs/、.md、.html，写在 make.py 所在的文件夹。extra 放 labels / guides / keys。"""
    folder = Path(sys.argv[0]).resolve().parent
    cats = terms_from(terms, details=details)
    adv = any(t.get("level") and t.get("level") != "基础" for t, _ in builder.iter_terms({"categories": cats}))
    d = {
        "title": "行话地图：" + title,
        "file": "行话地图_" + slug,
        "scope": scope,
        "options": {"level": "基础+进阶" if adv else "基础", "figs": figs_level, "tech": tech},
        "categories": cats,
    }
    if root and mp:
        d["mindmap"] = map_from(root, mp)
    if stack:
        d["stack"] = rows(stack, "name", "what", "when")
    if starter:
        d["starter"] = rows(starter, "term", "why")
    if mapping:
        d["mapping"] = rows(mapping, "say", "terms", "ask")
        for m in d["mapping"]:
            m["ask"] = "“" + m["ask"].strip("“”") + "”"
    if nxt:
        d["next"] = nxt
    d.update(extra)
    write(folder, d, figs)
    sys.stdout.flush()
    builder.build(folder / "data.json")
