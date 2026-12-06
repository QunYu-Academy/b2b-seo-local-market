"""Read-only field reconciliation for a target site's translation in progress."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from market import ensure, load, safe

Row = dict[str, object]


def obj(value: object) -> Row:
    if not isinstance(value, dict):
        raise ValueError("无效对象")
    return {str(k): v for k, v in value.items()}


def text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少非空文本 {field}")
    return value.strip()


def mapping(value: object) -> dict[str, str]:
    return {text(k, "字段"): text(v, k) for k, v in obj(value).items()}


def keyed(value: object) -> dict[str, Row]:
    if not isinstance(value, list):
        raise ValueError("items 应为列表")
    result: dict[str, Row] = {}
    for raw in value:
        row = obj(raw)
        key = text(row.get("id"), "id")
        ensure(key not in result, f"来源 ID 重复 {key}")
        result[key] = row
    return result


def scope(url: str) -> tuple[str, str, int | None, str]:
    ensure(not re.search(r"%(?:2e|2f|5c|25)|[\s\x00-\x1f]", url, re.I), "网址含不安全的转义或空白")
    u = urlsplit(url)
    ensure(u.scheme in {"https", "http"} and bool(u.hostname) and not u.username and not u.password
           and not u.fragment and not u.query and "\\" not in url and ".." not in u.path.split("/"),
           "请使用去掉身份、参数和片段的完整网址")
    return u.scheme, u.hostname or "", u.port or (443 if u.scheme == "https" else 80), u.path.rstrip("/") + "/"


def within(url: str, base: str) -> bool:
    dest, site = scope(url), scope(base)
    return dest[:3] == site[:3] and dest[3].startswith(site[3])


def signature(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def assess(item: Row, saved: Row | None, fingerprint: str, preview: str,
           fields: dict[str, str], locked: dict[str, str]) -> tuple[str, list[str]]:
    if saved is None:
        return "translate", list(fields)
    for flag in ("write_unknown", "reviewed"):
        ensure(flag not in saved or type(saved[flag]) is bool, f"{flag} 要用布尔值")
    if saved.get("write_unknown") is True:
        return "reconcile_write", list(fields)
    if saved.get("fingerprint") != fingerprint:
        return "source_changed", list(fields)
    values = mapping(saved.get("values", {}))
    backend = mapping(saved.get("backend", {}))
    front = mapping(saved.get("frontend", {}))
    visible = item.get("visible", list(fields))
    if not isinstance(visible, list) or not all(isinstance(k, str) and k in fields for k in visible):
        raise ValueError("visible 中含未知字段")
    ensure(bool(visible) or item.get("kind") == "shared", "页面至少要核对一个可见字段")
    ensure(not (values.keys() - fields.keys()), "译稿中含来源清单外的字段，请复核")
    if saved.get("url"):
        ensure(within(text(saved["url"], "url"), preview), "回读网址不在本项目预览范围")
    if any(saved.get(k) for k in ("record", "url", "backend", "frontend")) and not (
        saved.get("record") and saved.get("url") and backend
    ):
        return "reconcile_write", list(fields)
    issues = [k for k, token in locked.items() if k in values and (
        values[k] != token if token == fields[k] else not re.search(
            r"(?<![\w-])" + re.escape(token) + r"(?![\w-])", values[k]))]
    if issues:
        return "locked_value_changed", issues
    changed = [k for k in fields if k in backend and backend[k] != values.get(k)]
    if changed:
        return "manual_conflict", changed
    missing = [k for k in fields if k not in values]
    if missing:
        return "translate", missing
    if not backend:
        return "save_preview", list(fields)
    absent = [k for k in fields if backend.get(k) != values[k]]
    if absent:
        return "check_backend", absent
    different = [k for k in visible if front.get(k) != values[k]]
    if different:
        return "check_frontend", different
    if saved.get("reviewed") is not True:
        return "check_language_and_facts", list(fields)
    return "checked", []


def inspect(root: Path, source: Row, work: Row, limit: int) -> Row:
    meta = load(root)
    english = Path(meta["english"]).resolve(strict=True)
    handoff = Path(meta["handoff"]).resolve(strict=True)
    ensure(english.is_dir() and handoff.is_file() and handoff.is_relative_to(english)
           and not root.is_relative_to(english) and not english.is_relative_to(root), "请复核英文根、交接清单和目标站边界")
    keys = ("market", "language", "site_url", "preview_url", "english_url", "mode")
    project = {k: text(source.get(k), k) for k in keys}
    ensure(all(project[k] == meta[k] for k in ("market", "language")), "国家或语言与项目登记不同")
    ensure(project["mode"] in {"simulation", "real"}, "请标明 simulation 或 real")
    for dest in (project["site_url"], project["preview_url"]):
        ensure(scope(dest)[:3] != scope(project["english_url"])[:3], "独立站不能写回英文来源")
    terms = mapping(source.get("glossary"))
    ensure(bool(terms), "先整理术语表")
    items = keyed(source.get("items"))
    saved = keyed(work.get("items"))
    ensure(bool(items) and not saved.keys() - items.keys(), "清单为空或进度含未知来源，先核对被移除的记录")
    seen: set[tuple[str, str]] = set()
    report: list[Row] = []
    batch: list[Row] = []
    counts: Counter[str] = Counter()
    for key, row in items.items():
        kind = text(row.get("kind"), "kind")
        ensure(kind in {"page", "shared"}, "kind 使用 page 或 shared")
        address = text(row.get("url"), "url")
        ensure(within(address, project["english_url"]), f"{key} 不属于英文来源")
        result: Row = {"id": key, "kind": kind, "source_url": address}
        if kind == "page":
            address_key = ("source", str(scope(address)))
            ensure(address_key not in seen, f"重复英文页面 {key}")
            seen.add(address_key)
        if row.get("hold_reason"):
            ensure(key not in saved, "已写入项目改为暂缓时，先核实原记录，不能自动移除")
            result.update(status="hold", reason=text(row["hold_reason"], "hold_reason"))
        else:
            fields = mapping(row.get("fields"))
            locked = mapping(row.get("locked", {}))
            ensure(bool(fields) and all(k in fields and v in fields[k] for k, v in locked.items()),
                   f"{key} 缺少原文或锁定内容与原字段不符")
            relevant = {k: v for k, v in terms.items() if any(k.lower() in s.lower() for s in fields.values())}
            stamp = signature([project, row, relevant])
            previous = saved.get(key, {})
            for k in ("record", "url"):
                if not previous.get(k):
                    continue
                value = text(previous[k], k)
                if k == "url":
                    ensure(within(value, project["preview_url"]), "目标页越出预览范围")
                if kind == "page":
                    unique = (k, str(scope(value)) if k == "url" else value)
                    ensure(unique not in seen, f"多个页面共用 {k}，先查重")
                    seen.add(unique)
                result[k] = value
            status, affected = assess(row, saved.get(key), stamp, project["preview_url"], fields, locked)
            result.update(status=status, fingerprint=stamp, fields=affected)
            if status == "translate" and len(batch) < limit:
                batch.append({"id": key, "fingerprint": stamp, "fields": {k: fields[k] for k in affected},
                              "glossary": relevant, "locked": locked})
        counts[str(result["status"])] += 1
        report.append(result)
    ready = (counts["checked"] + counts["hold"] == len(items)
             and any(r["kind"] == "page" and r["status"] == "checked" for r in report)
             and any(r["kind"] == "shared" and r["status"] == "checked" for r in report))
    coverage = {kind: dict(Counter(str(r["status"]) for r in report if r["kind"] == kind))
                for kind in ("page", "shared")}
    return {"schema": "b2b-translation/1", "project": project, "counts": dict(counts),
            "coverage": coverage, "complete": ready and counts["hold"] == 0,
            "held_ids": [r["id"] for r in report if r["status"] == "hold"],
            "inventory_sha256": signature(source), "items": report, "batch": batch, "ready": ready,
            "missing_kinds": [k for k in ("page", "shared")
                              if not any(r["kind"] == k and r["status"] == "checked" for r in report)],
            "verified_live": False, "note": "仅核对提交的字段与回读快照。请另核全站覆盖、语义、可编辑性和实际询盘。"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--progress", type=Path)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    try:
        ensure(args.limit > 0, "每批数量须为正数")
        source = obj(json.loads(safe(root, args.source).read_bytes()))
        work = obj(json.loads(safe(root, args.progress).read_bytes())) if args.progress else {"items": []}
        result = inspect(root, source, work, args.limit)
        output = json.dumps(result, ensure_ascii=False, indent=2)
        if args.out:
            with safe(root, args.out).open("x", encoding="utf-8") as stream:
                stream.write(output + "\n")
            print(json.dumps(result["coverage"], ensure_ascii=False), "可核范围就绪", result["ready"],
                  "清单全部核过", result["complete"], "暂缓", result["held_ids"],
                  "待核类型", result["missing_kinds"])
        else:
            print(output)
        return 0 if result["ready"] else 1
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print(f"核对失败：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
