#!/usr/bin/env python3
"""行话地图增量深挖合并脚本：把 patch.json 无损合并进已有 data.json，并默认重建 .md 和 .html。

用法：
    python scripts/merge.py <已有目录>/data.json <patch.json> [--no-build] [--no-backup]

支持合并：
- categories：按分类名称递归合并 1–3 级分支与词条（同名词条做字段补充与 detail 去重追加）
- term_updates：按词条中文名直接补充 detail / tech / fig / use 等字段，无需重复写分类树
- mindmap_additions：按现有节点名称向导图指定枝干追加子节点
- mapping / stack / starter / guides / keys / next：去重追加
"""
from __future__ import annotations

import argparse
import copy
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as builder


def _ensure_list(obj: dict, key: str) -> list:
    if not isinstance(obj.get(key), list):
        obj[key] = []
    return obj[key]


def _ensure_dict(obj: dict, key: str) -> dict:
    if not isinstance(obj.get(key), dict):
        obj[key] = {}
    return obj[key]


def _dedupe_dict_list(base: list[dict], extra: list[dict], key: str) -> int:
    seen = {str(item.get(key, "")).strip() for item in base if isinstance(item, dict) and item.get(key)}
    added = 0
    for item in extra:
        if not isinstance(item, dict):
            raise SystemExit(f"patch 字段格式错误：预期对象数组项，收到 {type(item).__name__}")
        k = str(item.get(key, "")).strip()
        if k and k in seen:
            continue
        base.append(copy.deepcopy(item))
        if k:
            seen.add(k)
        added += 1
    return added


def _dedupe_str_list(base: list[str], extra: list[str]) -> int:
    seen = {s.strip() for s in base if isinstance(s, str)}
    added = 0
    for s in extra:
        if not isinstance(s, str):
            raise SystemExit(f"patch 字段格式错误：预期字符串数组项，收到 {type(s).__name__}")
        if not s.strip() or s.strip() in seen:
            continue
        base.append(s)
        seen.add(s.strip())
        added += 1
    return added


def merge_detail(target_detail: dict, patch_detail: dict) -> bool:
    if not isinstance(patch_detail, dict):
        raise SystemExit("patch 中的 detail 必须是对象")
    changed = False
    for list_key in ("subterms", "params"):
        val = patch_detail.get(list_key)
        if val is not None:
            if not isinstance(val, list):
                raise SystemExit(f"patch 中的 detail.{list_key} 必须是对象数组")
            if _dedupe_dict_list(_ensure_list(target_detail, list_key), val, "name"):
                changed = True
    for str_key in ("pitfalls", "pairs"):
        val = patch_detail.get(str_key)
        if val is not None:
            if not isinstance(val, list):
                raise SystemExit(f"patch 中的 detail.{str_key} 必须是字符串数组")
            if _dedupe_str_list(_ensure_list(target_detail, str_key), val):
                changed = True
    if patch_detail.get("followup") is not None:
        if not isinstance(patch_detail["followup"], str):
            raise SystemExit("patch 中的 detail.followup 必须是字符串")
        if target_detail.get("followup") != patch_detail["followup"]:
            target_detail["followup"] = patch_detail["followup"]
            changed = True
    return changed


def merge_term_fields(existing: dict, patch_term: dict) -> bool:
    if not isinstance(patch_term, dict):
        raise SystemExit("patch 中的词条更新项必须是对象")
    changed = False
    for k, v in patch_term.items():
        if k == "zh" or v is None:
            continue
        if k == "detail":
            if merge_detail(_ensure_dict(existing, "detail"), v):
                changed = True
        elif k == "highlights" and isinstance(v, list):
            if existing.get("highlights") != v:
                existing["highlights"] = copy.deepcopy(v)
                changed = True
        else:
            if existing.get(k) != v:
                existing[k] = copy.deepcopy(v)
                changed = True
    return changed


def index_terms(data: dict) -> dict[str, dict]:
    return {t["zh"]: t for t, _ in builder.iter_terms(data) if t.get("zh")}


def merge_category_list(
    target_nodes: list[dict],
    patch_nodes: list[dict],
    term_index: dict[str, dict],
    stats: dict[str, int],
) -> None:
    by_name = {(n.get("name") or "").strip(): n for n in target_nodes}
    for raw_pnode in patch_nodes:
        pnode = builder.normalize_node(raw_pnode)
        pname = (pnode.get("name") or "").strip()
        if pname in by_name:
            tnode = by_name[pname]
            if pnode.get("note") and not tnode.get("note"):
                tnode["note"] = pnode["note"]
        else:
            tnode = {"name": pnode["name"], "terms": [], "children": []}
            if pnode.get("note"):
                tnode["note"] = pnode["note"]
            target_nodes.append(tnode)
            by_name[pname] = tnode
            stats["new_groups"] += 1

        for pterm in pnode.get("terms") or []:
            zh = pterm.get("zh")
            if not zh:
                continue
            if zh in term_index:
                if merge_term_fields(term_index[zh], pterm):
                    stats["updated_terms"] += 1
            else:
                new_t = copy.deepcopy(pterm)
                tnode.setdefault("terms", []).append(new_t)
                term_index[zh] = new_t
                stats["added_terms"] += 1

        if pnode.get("children"):
            tnode.setdefault("children", [])
            merge_category_list(tnode["children"], pnode["children"], term_index, stats)


def _find_mindmap_node(node: dict, target_name: str) -> dict | None:
    if (node.get("name") or "").strip() == target_name.strip():
        return node
    for child in node.get("children") or []:
        found = _find_mindmap_node(child, target_name)
        if found is not None:
            return found
    return None


def merge_mindmap_additions(data: dict, additions: list[dict], stats: dict[str, int]) -> list[str]:
    notes: list[str] = []
    root = data.get("mindmap")
    if not root:
        notes.append("原数据无 mindmap，已跳过 mindmap_additions")
        return notes
    for item in additions:
        parent_name = (item.get("parent") or "").strip()
        children = item.get("children") or []
        if not parent_name or not children:
            continue
        target = _find_mindmap_node(root, parent_name)
        if target is None:
            notes.append(f"导图中未找到父节点「{parent_name}」，已跳过该条新增")
            continue
        target_children = _ensure_list(target, "children")
        existing_names = {(c.get("name") or "").strip() for c in target_children if isinstance(c, dict)}
        for child in children:
            if not isinstance(child, dict):
                continue
            cname = (child.get("name") or "").strip()
            if cname and cname in existing_names:
                continue
            target_children.append(copy.deepcopy(child))
            if cname:
                existing_names.add(cname)
            stats["mindmap_nodes"] += 1
    return notes


def merge_data(existing_raw: dict, patch: dict) -> tuple[dict, dict[str, int], list[str]]:
    data = builder.normalize_data(existing_raw)
    term_index = index_terms(data)
    stats = {"added_terms": 0, "updated_terms": 0, "new_groups": 0, "mindmap_nodes": 0}
    notes: list[str] = []

    if patch.get("scope"):
        data["scope"] = patch["scope"]
    if isinstance(patch.get("labels"), dict):
        _ensure_dict(data, "labels").update(patch["labels"])

    if patch.get("categories"):
        merge_category_list(data["categories"], patch["categories"], term_index, stats)

    term_updates = patch.get("term_updates")
    if isinstance(term_updates, dict):
        for zh, upd in term_updates.items():
            if zh not in term_index:
                notes.append(f"term_updates 中未找到已有词「{zh}」，已跳过")
                continue
            if merge_term_fields(term_index[zh], upd):
                stats["updated_terms"] += 1
    elif isinstance(term_updates, list):
        for upd in term_updates:
            zh = upd.get("zh")
            if not zh or zh not in term_index:
                notes.append(f"term_updates 中未找到已有词「{zh or '?'}」，已跳过")
                continue
            if merge_term_fields(term_index[zh], upd):
                stats["updated_terms"] += 1

    if patch.get("mindmap") and not data.get("mindmap"):
        data["mindmap"] = copy.deepcopy(patch["mindmap"])
    if patch.get("mindmap_additions"):
        notes += merge_mindmap_additions(data, patch["mindmap_additions"], stats)

    for section, key in (
        ("mapping", "say"),
        ("stack", "name"),
        ("starter", "term"),
        ("guides", "name"),
        ("keys", "what"),
    ):
        if patch.get(section):
            if not isinstance(patch[section], list):
                raise SystemExit(f"patch 中的 {section} 必须是数组")
            _dedupe_dict_list(_ensure_list(data, section), patch[section], key)

    if patch.get("next"):
        if not isinstance(patch["next"], list):
            raise SystemExit("patch 中的 next 必须是字符串数组")
        _dedupe_str_list(_ensure_list(data, "next"), patch["next"])

    data["updated"] = datetime.date.today().isoformat()
    return data, stats, notes


def main() -> None:
    parser = argparse.ArgumentParser(description="将 patch.json 增量合并进已有行话地图 data.json 并重建输出")
    parser.add_argument("data_json", help="已有 data.json 路径")
    parser.add_argument("patch_json", help="增量补丁 patch.json 路径")
    parser.add_argument("--no-build", action="store_true", help="仅合并 data.json，不自动重建 .md/.html")
    parser.add_argument("--no-backup", action="store_true", help="跳过修改前自动备份（不推荐）")
    args = parser.parse_args()

    data_path = Path(args.data_json).resolve()
    patch_path = Path(args.patch_json).resolve()
    if not data_path.is_file():
        raise SystemExit(f"找不到已有数据文件：{data_path}")
    if not patch_path.is_file():
        raise SystemExit(f"找不到增量补丁文件：{patch_path}")

    existing_raw = json.loads(data_path.read_text(encoding="utf-8"))
    patch = json.loads(patch_path.read_text(encoding="utf-8"))
    merged, stats, notes = merge_data(existing_raw, patch)

    # 先校验合并结果是否通过硬检查，避免把损坏结果写进 data.json
    errs, _, _, _ = builder.check(merged, data_path.parent)
    if errs:
        raise SystemExit("合并后校验未通过，未改动原 data.json：\n- " + "\n- ".join(errs))

    backup_path = None
    if not args.no_backup:
        backup_dir = data_path.parent / ".backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup_path = backup_dir / f"{data_path.stem}-{stamp}.json"
        seq = 1
        while backup_path.exists():
            backup_path = backup_dir / f"{data_path.stem}-{stamp}-{seq}.json"
            seq += 1
        backup_path.write_text(data_path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")

    data_path.write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    for n in notes:
        print("说明：" + n)
    print(
        f"合并完成：新增 {stats['added_terms']} 个词、深挖更新 {stats['updated_terms']} 个已有词、"
        f"新增 {stats['new_groups']} 个分类、新增 {stats['mindmap_nodes']} 个导图节点"
        + (f"（原文件已备份至 {backup_path}）" if backup_path else "")
    )

    if not args.no_build:
        builder.build(data_path)


if __name__ == "__main__":
    main()
