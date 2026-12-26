"""Prepare an independent site workspace and audit its four raw-data directories."""
from __future__ import annotations

import argparse
import csv
import importlib
import json
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from zipfile import BadZipFile

ROLES = ("产品种子词拓词表", "同行网站名单", "竞品排名关键词", "竞品 Top Pages")
USES = ("每个当地种子的查询原表", "本市场可比企业与官网", "逐词排名及完整网址", "整页词数与估算流量")
TITLE = "### 网站架构资料数据"
STATE = ".b2b-market.json"
MARKER = "### 独立目标站市场"
FIELDS = {
    "word": "keyword|keywords|query|suchbegriff|suchanfrage|suchwort|motcle|palavrachave|关键词|关键字|搜索词|motclé|palabraclave",
    "site": "domain|domainname|website|webseite|dominio|domaine|websiteurl|homepage|companywebsite|competitor|url|site|网址|官网|官网网址|域名|官网域名|网站|网站网址|同行网址|网站域名|同行域名|网址范围",
    "url": "url|rankingurl|landingpage|landingpageurl|pageurl|page|toppage|seite|zielurl|topurl|currenturl|目标网址|排名网址|页面url|页面网址|排名url|落地页|排名页面url|网址",
    "rank": "position|organischeposition|positionaktuell|organicposition|currentorganicposition|rank|ranking|currentposition|当前排名|排名|自然排名|位置|排名位置",
    "count": "keywords|organickeywords|currentorganickeywords|currentkeywords|organischekeywords|topkeywordsanzahl|rankingkeywords|numberofkeywords|排名关键词数量|排名关键词数|关键词数量|关键词数|排名词数|关键词总计|自然关键词|关键词|关键词总数",
    "traffic": "traffic|organischertraffic|trafficaktuell|currenttraffic|currentorganictraffic|organictraffic|estimatedtraffic|估算自然流量|自然搜索流量|流量|自然流量|流量估算",
    "market": "database|datenbank|countrydatabase|targetmarket|market|国家库|数据库|目标市场|市场|countrycode|country|land|国家|国家地区",
    "language": "主语言|pagelanguage|页面语言|language|sprache|langue|idioma|语言",
}
COUNTRIES = {"德国": "de", "deutschland": "de", "germany": "de", "usa": "us", "美国": "us", "united states": "us",
             "france": "fr", "法国": "fr", "墨西哥": "mx", "mexico": "mx", "spain": "es", "西班牙": "es"}
LANGUAGES = {"deutsch": "de", "德语": "de", "german": "de", "english": "en", "英语": "en", "英文": "en",
             "français": "fr", "法语": "fr", "french": "fr", "spanish": "es", "español": "es", "西班牙语": "es"}


def ensure(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def safe(root: Path, path: Path) -> Path:
    item = (root / path).absolute()
    ensure(item.is_relative_to(root) and ".." not in item.parts and item.resolve() == item and item != root,
           f"路径越界或链接，先核对实际项目：{path}")
    return item


def atomic(path: Path, value: str, old: str | None) -> None:
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as f:
        f.write(value)
    tmp = Path(f.name)
    try:
        ensure((path.read_text(encoding="utf-8") if path.exists() else None) == old, f"{path} 已变化，请重新核对")
        if path.exists():
            tmp.chmod(path.stat().st_mode & 0o777)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def load(root: Path) -> dict[str, str]:
    path = safe(root, Path(STATE))
    ensure(path.is_file(), "未登记目标市场，先核对当前网站项目")
    data = json.loads(path.read_text(encoding="utf-8"))
    ensure(isinstance(data, dict) and all(isinstance(v, str) for v in data.values()), "市场登记格式异常")
    return dict(data)


def locations(root: Path, raw: str, given: list[str] | None) -> list[Path]:
    base = safe(root, Path("网站架构资料"))
    section = raw.split(TITLE, 1)[1] if TITLE in raw else ""
    section = re.split(r"\n#{1,3} ", section)[0]
    if TITLE not in raw and not given:
        ensure(not any(re.search(r"(?:0[1-4]\s*)?(?:拓词|同行名单|竞品排名|Top\s*Pages)", line, re.I)
                       and ("/" in line or "`" in line) for line in raw.splitlines()),
               "已有非标准路径说明，请先核实四个用途和实际位置，再用 --folders 登记")
        for child in base.glob("*"):
            if child.is_dir() and re.search(r"^0[1-4]|拓词|同行|排名|top\s*pages", child.name, re.I):
                ensure(any(r.lower() in child.name.lower() for r in ROLES),
                       f"发现非标准目录 {child.name}，先按用途核实，再用 --folders 复用，避免重复建目录")
    folders: list[Path] = []
    for i, role in enumerate(ROLES, 1):
        matches = {safe(root, Path(m)) for line in section.splitlines() if role.lower() in line.lower()
                   for m in re.findall(r"`([^`]+)`", line) if "/" in m or (root / m).is_dir()}
        if given:
            path = safe(root, Path(given[i - 1]))
            ensure(not matches or matches == {path}, f"登记与指定位置冲突：{role}")
        elif matches:
            ensure(len(matches) == 1, f"有多处登记：{role}")
            path = matches.pop()
        else:
            ensure(not section.strip(), f"请核对已有登记并用 --folders 指定四条实际路径：{role}")
            candidates = [p for p in base.glob("*") if role.lower() in p.name.lower() and p.is_dir()]
            ensure(len(candidates) <= 1, f"有多个同用途目录：{role}")
            path = safe(root, candidates[0] if candidates else base / f"{i:02d} {role}")
        ensure(not path.exists() or path.is_dir(), f"目标位置并非目录：{path}")
        ensure("`" not in str(path) and "\n" not in str(path), "目录名会影响登记，请核对")
        ensure(all(not p.is_relative_to(path) and not path.is_relative_to(p) for p in folders), "四项资料必须分开放置")
        folders.append(path)
    return folders


def initialize(args: argparse.Namespace, root: Path) -> None:
    english, handoff = args.english_root.resolve(strict=True), args.handoff.resolve(strict=True)
    ensure(english.is_dir() and not root.is_relative_to(english) and not english.is_relative_to(root),
           "请把英文站和小语种站分别作为两个独立的 Codex 项目打开，不能互相嵌套")
    ensure(handoff.is_file() and handoff.is_relative_to(english) and handoff.stat().st_size > 0,
           "请核实英文站的实际交接清单和项目位置")
    ensure(bool(re.fullmatch("[A-Za-z]{2}", args.market)) and
           bool(re.fullmatch("[a-zA-Z]{2,3}(?:[-_][a-zA-Z0-9]{2,8})*", args.language)),
           "国家库和语言分开填写，例如 DE 和 de")
    meta = {"market": args.market.upper(), "language": args.language.lower().replace("_", "-"),
            "buyer": args.buyer, "product": args.product, "goal": args.goal, "english": str(english),
            "handoff": str(handoff)}
    ensure(all(v.strip() and "\n" not in v and "\r" not in v for v in meta.values()), "登记项须为非空单行文字")
    entry, state = safe(root, Path("AGENTS.md")), safe(root, Path(STATE))
    old = entry.read_text(encoding="utf-8") if entry.exists() else None
    raw = old or ""
    if not state.exists():
        ensure(not any((root / x).exists() for x in ("project.json", "wp-config.php", ".deploy-state.json"))
               and "<!-- b2b-seo:architecture:start -->" not in raw, "已有网站或工作台，请核实站点后按原登记续做")
    for section in ("b2b-seo:architecture", "wordpress-builder:project"):
        ensure(raw.count(f"<!-- {section}:start -->") == raw.count(f"<!-- {section}:end -->"), "自动维护区不完整，先核对 AGENTS.md")
    ensure(raw.count(TITLE) <= 1, "发现多处资料登记，请核对归属")
    folders = locations(root, raw, args.folders)
    meta.update({r: p.relative_to(root).as_posix() for r, p in zip(ROLES, folders, strict=True)})
    summary = (f"{MARKER}\n\n- 国家库 {meta['market']} · 前台单一语言 {meta['language']} · 买家 {args.buyer}\n"
               f"- 产品与业务范围 {args.product} · 询盘目标 {args.goal}\n- 英文站只读交接 `{handoff}`")
    if state.exists():
        ensure(load(root) == meta and summary in raw and TITLE in raw, "与已有项目登记不一致，请核对市场、路径和业务范围")
    else:
        ensure(MARKER not in raw, "已有目标站登记，请核实后续做")
    extra = ""
    if TITLE not in raw:
        extra = TITLE + "\n\n" + "\n".join(
            f"- {i:02d} {r} — {USES[i-1]} `{meta[r]}/`" for i, r in enumerate(ROLES, 1)) + "\n\n"
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    if not state.exists():
        atomic(state, json.dumps(meta, ensure_ascii=False, indent=2) + "\n", None)
        try:
            atomic(entry, raw + ("\n\n" if raw else "") + extra + summary + "\n", old)
        except Exception:
            state.unlink(missing_ok=True)
            raise
    print(f"{meta['market']} · {meta['language']} · {args.buyer}　已登记目录，原表另行核对")
    for role in ROLES:
        print(root / load(root)[role])
    print("第 2 步 · 目录可暂时留空。若尚未译好，先在独立预览站完成整站翻译。已译好就核对现有成果。")


def tables(path: Path) -> Iterator[tuple[str, Iterable[list[str]]]]:
    if path.suffix.lower() == ".xlsx":
        lib = importlib.import_module("openpyxl")
        book = lib.load_workbook(path, read_only=True, data_only=True, keep_links=False)
        try:
            for sheet in book:
                yield sheet.title, ([str(x).strip() if x is not None else "" for x in row]
                                    for row in sheet.iter_rows(values_only=True))
        finally:
            book.close()
        return
    ensure(path.suffix.lower() in {".csv", ".tsv", ".txt"}, "保留原件，需人工核表或导出 CSV")
    with path.open("rb") as stream:
        start = stream.read(4)
    encoding = "utf-16" if start[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    with path.open(encoding=encoding, newline="") as src:
        sample = src.read(8192)
        src.seek(0)
        if path.suffix.lower() == ".txt":
            yield "", iter([["domain"], *[[s.strip()] for s in src if s.strip()]])
            return
        try:
            delim = csv.Sniffer().sniff(sample, delimiters=",\t;").delimiter
        except csv.Error:
            delim = "\t" if path.suffix.lower() == ".tsv" else ","
        yield "", csv.reader(src, delimiter=delim)


def domain(value: str, full: bool) -> str:
    try:
        url = urlsplit(value if "://" in value else "//" + value)
        host = (url.hostname or "").lower().removeprefix("www.").rstrip(".")
        if full and url.scheme not in {"https", "http"}:
            return ""
        return host if "." in host and not re.search(r"\s", value) and not url.username else ""
    except ValueError:
        return ""


def scan(rows: Iterable[list[str]], role: int, meta: dict[str, str]) -> tuple[int, set[str], list[str], set[str]]:
    stream = iter(rows)
    header = next((row for row in stream if any(x.strip() for x in row)), [])
    names = [re.sub(r"[\s._\-()/]+", "", x.strip().lower()) for x in header]
    fields = {k: next((names.index(alias) for alias in options.split("|") if alias in names), -1)
              for k, options in FIELDS.items()}
    needed = (("word",), ("site",), ("word", "rank", "url"), ("url", "count"))[role]
    labels = {"word": "关键词", "site": "同行域名", "url": "完整网址", "rank": "自然排名", "count": "整页词数"}
    missing = [labels[k] for k in needed if fields[k] < 0]
    ensure(not missing, "缺列 " + "、".join(missing))
    ensure(role != 0 or (fields["rank"] < 0 and not (fields["url"] >= 0 and fields["traffic"] >= 0)),
           "疑似同行报告，先核对是否为种子词拓词表")
    ensure(role != 3 or fields["rank"] < 0, "疑似逐词排名表，请核对整页报告")
    if role in (2, 3) and "currenturl" in names:
        fields["url"] = names.index("currenturl")
    if role == 1:
        # A competitor's home country can differ from its sales market.
        if fields["market"] >= 0 and names[fields["market"]] in {"country", "countrycode", "land", "国家", "国家地区"}:
            fields["market"] = -1
    count, bad, mismatched, unknown, no_traffic = 0, 0, 0, False, 0
    peers: set[str] = set()
    warnings: list[str] = []
    pending: set[str] = set()
    for row in stream:
        if not any(x.strip() for x in row):
            continue
        values = {k: (row[i].strip() if 0 <= i < len(row) else "") for k, i in fields.items()}
        market = values["market"].lower()
        lang = values["language"].lower().replace("_", "-")
        market = COUNTRIES.get(market, market)
        lang = LANGUAGES.get(lang, lang)
        if ((market and market != meta["market"].lower()) or (lang and not compatible(lang, meta["language"]))):
            mismatched += 1
            continue
        unknown |= (not market and role != 1) or not lang
        host = domain(values["site"] if role == 1 else values["url"], role > 1)
        if (not all(values[k] for k in needed) or (role > 0 and not host)
                or (role == 2 and not re.fullmatch(r"[1-9]\d*(?:\.0+)?", values["rank"]))
                or (role == 3 and not re.fullmatch(r"\d[\d.,\s]*", values["count"]))):
            bad += 1
            continue
        if role:
            peers.add(host)
            if role == 3 and not values["traffic"]:
                no_traffic += 1
            if (not market and role != 1) or not lang or (role == 3 and not values["traffic"]):
                pending.add(host)
        count += 1
    if unknown:
        warnings.append("请打开企业官网核对主语言" if role == 1 else "国家库或页面语言待核，请对照导出设置和实际内容。")
    if bad:
        warnings.append(f"{bad} 行缺字段或格式异常")
    if mismatched:
        warnings.append(f"{mismatched} 行市场或语言不符，已排除")
    if role == 3 and fields["traffic"] < 0:
        warnings.append("缺整页流量列，按未知处理")
    elif no_traffic:
        warnings.append(f"{no_traffic} 行缺整页流量，按未知处理")
    if not count:
        warnings.append("无可用行，零结果需导出或截图证明")
    return count, peers, warnings, pending


def compatible(first: str, second: str) -> bool:
    a, b = (s.lower().replace("_", "-") for s in (first, second))
    return a == b or (a.split("-")[0] == b.split("-")[0] and ("-" not in a or "-" not in b))


def guide(index: int, meta: dict[str, str]) -> str:
    """Return one action using the actual country, language and registered folder."""
    market, language = meta["market"], meta["language"]
    action = (
        f"第 3 步 · 在 Keyword Magic Tool 选 {market} 库，查 {language} 的本地产品名及别名，逐词导出",
        f"第 4 步 · 核实主营、目标市场和主语言 {language}，保存可比同行的官网和依据",
        f"第 5 步 · 查同行在 {market} 库的 Positions（排名），导出原词、自然排名和完整网址",
        f"第 5 步 · 查同一同行在 {market} 库的 Top Pages（主要页面），导出完整网址、整页词数和自然流量",
    )[index]
    return f"{action}。存入 {meta[ROLES[index]]}。"


def check(root: Path) -> int:
    meta = load(root)
    raw = safe(root, Path("AGENTS.md")).read_text(encoding="utf-8")
    ensure(raw.count(TITLE) == 1 and raw.count(MARKER) == 1 and
           f"国家库 {meta['market']} · 前台单一语言 {meta['language']} · 买家 {meta['buyer']}" in raw and
           f"产品与业务范围 {meta['product']} · 询盘目标 {meta['goal']}" in raw and
           f"英文站只读交接 `{meta['handoff']}`" in raw, "市场登记与 AGENTS.md 不一致，先核对项目")
    reg = raw.split(TITLE, 1)[1].split("\n#", 1)[0]
    for role in ROLES:
        ensure(meta[role] in reg, f"AGENTS.md 路径已变化：{role}")
    locations(root, raw, [meta[r] for r in ROLES])
    print(f"{meta['market']} · {meta['language']}　{meta['buyer']}　｜　原表结构检查")
    issues = False
    peer_sets: list[set[str]] = []
    pending_sets: list[set[str]] = []
    gaps: set[int] = set()
    for i, role in enumerate(ROLES):
        folder = safe(root, Path(meta[role]))
        print(f"{i+1:02d} {role}　{folder.relative_to(root)}")
        total = 0
        peers: set[str] = set()
        pending: set[str] = set()
        for file in sorted(folder.rglob("*")):
            if not file.is_file() or file.name.startswith((".", "~$")):
                continue
            try:
                safe(root, file)
                for sheet, rows in tables(file):
                    count, hosts, warnings, unverified = scan(rows, i, meta)
                    pending |= unverified
                    print(f"  {file.relative_to(folder)} {sheet}　{count} 行", "　".join(warnings))
                    total += count
                    peers |= hosts
                    issues |= bool(warnings)
            except (ValueError, OSError, ImportError, csv.Error, BadZipFile, KeyError) as exc:
                print(f"  {file.name}　待核 {exc}")
                issues = True
        if not total:
            print("  待补原表或零结果证据")
            gaps.add(i)
            issues = True
        peer_sets.append(peers)
        pending_sets.append(pending)
    for site in sorted(peer_sets[1]):
        missing_ids = [i for i in (2, 3) if not any(x == site or x.endswith("." + site) for x in peer_sets[i])]
        gaps.update(missing_ids)
        missing = [ROLES[i] for i in missing_ids]
        todo = [ROLES[i] for i in (1, 2, 3) if any(x == site or x.endswith("." + site) for x in pending_sets[i])]
        issues |= bool(missing or todo)
        notes = (["待补 " + "、".join(missing)] if missing else []) + (["待核 " + "、".join(todo)] if todo else [])
        print(f"{site}　" + ("　".join(notes) if notes else "两张表均有可用行"))
    for i in (2, 3):
        for host in sorted(peer_sets[i]):
            if not any(host == site or host.endswith("." + site) for site in peer_sets[1]):
                print(f"{ROLES[i]}　名单外域名 {host}，待确认")
                issues = True
    print("有待核或待补项" if issues else "四类原表结构已核")
    print("继续核对种子覆盖、导出日期、同一网址范围、真实页面语言与业务可比性。")
    if gaps:
        print("先查已有导出和筛选记录。只补确认缺少的资料，未知数据留空。")
        for index in sorted(gaps):
            if index < 2 or peer_sets[1]:
                print(guide(index, meta))
        if not peer_sets[1]:
            print("先确认同行名单，再按域名核对两份报告。")
    elif issues:
        print("先核对上面标出的文件、字段和同行。已有可用行可先分析，无需重下整批。")
    else:
        print("核实来源后，第 6 步交给 $b2b-seo-site-architecture 按当地搜索意图分组。已有清单时先核变化。")
    return 1 if issues else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init")
    for command in (init, sub.add_parser("check")):
        command.add_argument("--project-root", type=Path, required=True)
    for field in ("english-root", "handoff"):
        init.add_argument("--" + field, required=True, type=Path)
    for field in ("market", "language", "buyer", "product", "goal"):
        init.add_argument("--" + field, required=True)
    init.add_argument("--folders", nargs=4)
    args = parser.parse_args()
    try:
        root = args.project_root.resolve(strict=True)
        ensure(root == Path.cwd().resolve(), "请先在 Codex 打开目标网站根目录，再从该目录运行")
        if args.action == "init":
            initialize(args, root)
            return 0
        return check(root)
    except (ValueError, OSError, KeyError) as exc:
        print(f"请核对项目：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
