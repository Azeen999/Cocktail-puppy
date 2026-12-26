#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cocktail-Puppy 标准化建库与扩库管道（零外部依赖，仅使用 Python 标准库）

支持：
1. 初始化 SQLite 数据库（data/cocktails.db）与标签倒排表
2. 从 Markdown 迁移（--from-markdown）并导出可 Git Diff 的 JSONL 源文件（--export-jsonl）
3. 从 JSONL / JSON 批量导入新酒款（--from-jsonl / --from-json），自动校验五维坐标、标准化 ID、去重更新
4. 从 data/sources/*.jsonl 全量重建数据库（--rebuild）
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = SKILL_ROOT / "data" / "cocktails.db"
SOURCES_DIR = SKILL_ROOT / "data" / "sources"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS cocktails (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    name_zh TEXT NOT NULL DEFAULT '',
    aliases TEXT NOT NULL DEFAULT '[]',
    category TEXT NOT NULL,
    is_mocktail INTEGER NOT NULL DEFAULT 0 CHECK(is_mocktail IN (0, 1)),
    is_warm INTEGER NOT NULL DEFAULT 0 CHECK(is_warm IN (0, 1)),
    base_spirit TEXT NOT NULL DEFAULT '',
    spirit_tags TEXT NOT NULL DEFAULT '[]',
    source TEXT NOT NULL DEFAULT '',
    source_tier TEXT NOT NULL DEFAULT 'classic',
    ingredients_text TEXT NOT NULL,
    ingredients_list TEXT NOT NULL DEFAULT '[]',
    method_and_glass TEXT NOT NULL,
    flavor_tags TEXT NOT NULL DEFAULT '[]',
    sweet INTEGER NOT NULL CHECK(sweet BETWEEN 0 AND 5),
    sour INTEGER NOT NULL CHECK(sour BETWEEN 0 AND 5),
    bitter INTEGER NOT NULL CHECK(bitter BETWEEN 0 AND 5),
    boozy INTEGER NOT NULL CHECK(boozy BETWEEN 0 AND 5),
    crisp INTEGER NOT NULL CHECK(crisp BETWEEN 0 AND 5),
    avoid_tags TEXT NOT NULL DEFAULT '[]',
    avoid_note TEXT NOT NULL DEFAULT '',
    abv_tier TEXT NOT NULL DEFAULT '',
    home_tier TEXT NOT NULL DEFAULT '',
    abv_and_tier_text TEXT NOT NULL DEFAULT '',
    mood_and_season TEXT NOT NULL DEFAULT '',
    tasting_imagery TEXT NOT NULL DEFAULT '',
    story TEXT NOT NULL DEFAULT '',
    mocktail_sub TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cocktail_tags (
    cocktail_id TEXT NOT NULL,
    tag_type TEXT NOT NULL CHECK(tag_type IN ('flavor', 'avoid', 'spirit', 'ingredient')),
    tag_value TEXT NOT NULL,
    PRIMARY KEY (cocktail_id, tag_type, tag_value),
    FOREIGN KEY (cocktail_id) REFERENCES cocktails(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cocktails_scores
    ON cocktails(sweet, sour, bitter, boozy, crisp);
CREATE INDEX IF NOT EXISTS idx_cocktails_flags
    ON cocktails(is_mocktail, is_warm, abv_tier, home_tier, source_tier);
CREATE INDEX IF NOT EXISTS idx_cocktails_name
    ON cocktails(name COLLATE NOCASE, name_zh);
CREATE INDEX IF NOT EXISTS idx_cocktail_tags_lookup
    ON cocktail_tags(tag_type, tag_value, cocktail_id);
"""

SPIRIT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("whiskey", ["威士忌", "波本", "黑麦", "苏格兰", "爱尔兰", "艾雷岛", "whiskey", "whisky", "bourbon", "rye", "scotch"]),
    ("gin", ["金酒", "琴酒", "gin"]),
    ("rum", ["朗姆", "rum"]),
    ("vodka", ["伏特加", "vodka"]),
    ("tequila", ["龙舌兰", "tequila"]),
    ("mezcal", ["梅斯卡尔", "mezcal"]),
    ("brandy", ["白兰地", "干邑", "苹果白兰地", "brandy", "cognac", "applejack", "calvados", "pisco"]),
    ("wine", ["红葡萄酒", "白葡萄酒", "起泡酒", "香槟", "prosecco", "雪莉酒", "味美思", "vermouth", "sherry", "wine"]),
    ("liqueur", ["aperol", "阿佩罗", "campari", "金巴利", "利口酒", "杏仁利口酒", "amaretto", "接骨木花", "amaro", "chartreuse"]),
]

CANONICAL_AVOID_TAGS = [
    "含生蛋清",
    "含乳制品",
    "含椰浆",
    "含咖啡因",
    "强药草苦",
    "强烟熏",
    "强茴香香料",
    "暖香料肉桂八角",
    "高气泡",
    "偏甜",
    "高烈度",
    "含坚果/杏仁",
    "含辛辣",
]


def slugify(name: str) -> str:
    slug = name.lower().strip()
    slug = slug.replace("'", "").replace("’", "").replace("&", " and ")
    slug = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug or "unnamed-cocktail"


def detect_spirit_tags(base_spirit: str, category: str, is_mocktail: int) -> list[str]:
    if is_mocktail:
        return ["none"]
    hay = f"{base_spirit} {category}".lower()
    tags: list[str] = []
    for canonical, kws in SPIRIT_KEYWORDS:
        if any(kw in hay for kw in kws):
            tags.append(canonical)
    return tags or ["other"]


def extract_ingredients_list(ingredients_text: str) -> list[str]:
    """Extract normalized searchable ingredient tokens from ratio string."""
    cleaned = re.sub(r"\*\*[^*]+\*\*[:：]?", "", ingredients_text)
    cleaned = re.sub(r"（[^）]*）|\([^)]*\)", "", cleaned)
    parts = re.split(r"[/+、,，]", cleaned)
    tokens: list[str] = []
    for part in parts:
        item = part.strip()
        # Strip leading numeric quantities and units
        item = re.sub(
            r"^(?:各\s*)?[\d./–—-]+\s*(?:ml|oz|g|dashes?|dash|tsp|tbsp|颗|片|根|块|滴|撮|茶匙|汤勺|半颗|少许|一撮|一小撮|适量|加满)?\s*",
            "",
            item,
            flags=re.IGNORECASE,
        )
        item = re.sub(r"(?:加满|浮顶|涮杯|可选|装饰|挤汁|切块|切片|切丁)$", "", item).strip()
        if item and len(item) >= 2 and item not in tokens:
            tokens.append(item)
    return tokens


def extract_avoid_tags(raw_avoid: str) -> list[str]:
    tags: list[str] = []
    for m in re.findall(r"#([^\s`（()）]+)", raw_avoid):
        tag = m.strip()
        if tag and tag not in tags:
            tags.append(tag)
    # Fallback substring check against canonical list
    for canon in CANONICAL_AVOID_TAGS:
        if canon in raw_avoid and canon not in tags:
            tags.append(canon)
    return tags


def normalize_abv_tier(raw: str, is_mocktail: int) -> str:
    if is_mocktail or "0%" in raw or "零酒精" in raw:
        return "零酒精"
    for tier in ["极高", "中高", "中低", "低中", "低–中", "高", "中", "低"]:
        if raw.startswith(tier) or tier in raw:
            return tier
    return "中"


def normalize_home_tier(raw: str) -> str:
    if "便利店" in raw or "超市" in raw:
        return "便利店/超市可得"
    if "专业酒吧" in raw:
        return "专业酒吧向"
    if "基础家吧" in raw:
        return "基础家吧"
    return "基础家吧"


def normalize_source_tier(source: str, is_mocktail: int) -> str:
    s = source.lower()
    if "iba" in s:
        return "iba"
    if any(k in s for k in ["world class", "legacy", "championship", "大赛", "冠军", "获奖"]):
        return "competition"
    if any(k in s for k in ["50 best", "bar ", "门店", "酒吧"]):
        return "bar_signature"
    if any(k in s for k in ["savoy", "18", "19世纪", "历史"]):
        return "historical"
    if is_mocktail:
        return "mocktail_core"
    return "classic"


def parse_classic_recipes_markdown(md_path: Path) -> list[dict[str, Any]]:
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    records: list[dict[str, Any]] = []
    current_category = ""
    current_block: list[str] = []
    current_heading = ""

    def flush() -> None:
        nonlocal current_heading, current_block
        if not current_heading:
            return
        fields: dict[str, str] = {}
        for ln in current_block:
            m = re.match(r"^\*\s+\*\*([^*]+)\*\*[^：:]*[：:]\s*(.+)$", ln.strip())
            if m:
                key = m.group(1).strip()
                val = m.group(2).strip()
                fields[key] = val

        hm = re.match(r"^(.+?)（(.+?)）$", current_heading.strip())
        if hm:
            name_en = hm.group(1).strip()
            name_zh = hm.group(2).strip()
        else:
            name_en = current_heading.strip()
            name_zh = ""

        is_mocktail = 1 if ("无酒精" in current_category or "Mocktail" in current_category) else 0

        base_and_cert = fields.get("基酒与认证") or fields.get("核心风味基底") or ""
        parts = [p.strip() for p in base_and_cert.split("｜")]
        base_spirit = parts[0] if parts else ""
        source = parts[1].replace("**", "").strip() if len(parts) > 1 else ""

        flavor_raw = fields.get("风味标签", "")
        flavor_tags = [t.strip() for t in re.findall(r"#([^\s`]+)", flavor_raw)]

        coord_raw = fields.get("五维坐标", "")
        cm = re.search(
            r"甜\s*([0-5])/5｜酸\s*([0-5])/5｜苦\s*([0-5])/5｜烈\s*([0-5])/5｜清爽\s*([0-5])/5",
            coord_raw,
        )
        if not cm:
            raise ValueError(f"Missing/invalid 5D coordinates for {current_heading}: {coord_raw}")
        sweet, sour, bitter, boozy, crisp = [int(cm.group(i)) for i in range(1, 6)]

        avoid_raw = fields.get("避雷标签", "")
        avoid_tags = extract_avoid_tags(avoid_raw)

        abv_line = fields.get("酒精度与门槛", "")
        abv_parts = [p.strip() for p in abv_line.split("｜")]
        abv_tier = normalize_abv_tier(abv_parts[0] if abv_parts else "", is_mocktail)
        home_tier = normalize_home_tier(abv_parts[1] if len(abv_parts) > 1 else abv_line)

        mood_season = fields.get("情绪与时令") or fields.get("适用场景") or ""
        method_glass = fields.get("手法与杯具", "")
        ingredients_text = fields.get("标准配比", "")

        is_warm = 1 if (
            "温热香料" in flavor_tags
            or "冬日暖饮" in flavor_tags
            or "Simmer" in method_glass
            or "滚烫" in ingredients_text
            or "暖饮" in current_category
            and "Sangria" not in name_en
        ) else 0

        mocktail_sub = fields.get("Mocktail 替补", "").replace("`", "").strip()
        aliases: list[str] = []
        if "/" in name_zh:
            zh_parts = [p.strip() for p in name_zh.split("/")]
            name_zh = zh_parts[0]
            aliases.extend(zh_parts[1:])

        rec: dict[str, Any] = {
            "id": slugify(name_en),
            "name": name_en,
            "name_zh": name_zh,
            "aliases": aliases,
            "category": current_category,
            "is_mocktail": is_mocktail,
            "is_warm": is_warm,
            "base_spirit": base_spirit,
            "spirit_tags": detect_spirit_tags(base_spirit, current_category, is_mocktail),
            "source": source,
            "source_tier": normalize_source_tier(source, is_mocktail),
            "ingredients_text": ingredients_text,
            "ingredients_list": extract_ingredients_list(ingredients_text),
            "method_and_glass": method_glass,
            "flavor_tags": flavor_tags,
            "sweet": sweet,
            "sour": sour,
            "bitter": bitter,
            "boozy": boozy,
            "crisp": crisp,
            "avoid_tags": avoid_tags,
            "avoid_note": avoid_raw,
            "abv_tier": abv_tier,
            "home_tier": home_tier,
            "abv_and_tier_text": abv_line,
            "mood_and_season": mood_season,
            "tasting_imagery": fields.get("入口画面感", ""),
            "story": fields.get("一句话故事", ""),
            "mocktail_sub": mocktail_sub,
            "region": "",
        }
        records.append(rec)
        current_heading = ""
        current_block = []

    for ln in lines:
        cat_m = re.match(r"^##\s+[一二三四五六七八九十]+、(.+?)(?:（\d+款）)?$", ln.strip())
        if cat_m:
            flush()
            raw_cat = cat_m.group(1).strip()
            current_category = re.sub(r"\s+[A-Za-z&/\s-]+$", "", raw_cat).strip()
            continue

        h_m = re.match(r"^###\s+(.+)$", ln.strip())
        if h_m:
            flush()
            current_heading = h_m.group(1).strip()
            current_block = []
            continue

        if current_heading:
            current_block.append(ln)

    flush()
    return records


def validate_record(rec: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a cocktail record before DB insertion."""
    if not rec.get("name"):
        raise ValueError("Record missing required field 'name'")
    if not rec.get("ingredients_text"):
        raise ValueError(f"Record '{rec['name']}' missing 'ingredients_text'")
    if not rec.get("method_and_glass"):
        raise ValueError(f"Record '{rec['name']}' missing 'method_and_glass'")

    out = dict(rec)
    out["id"] = str(out.get("id") or slugify(out["name"])).strip()
    out["name"] = str(out["name"]).strip()
    out["name_zh"] = str(out.get("name_zh", "")).strip()
    out["category"] = str(out.get("category", "未分类")).strip()
    out["is_mocktail"] = 1 if int(out.get("is_mocktail", 0)) else 0
    out["is_warm"] = 1 if int(out.get("is_warm", 0)) else 0

    for dim in ("sweet", "sour", "bitter", "boozy", "crisp"):
        if dim not in out:
            raise ValueError(f"Record '{out['name']}' missing 5D score '{dim}'")
        val = int(out[dim])
        if not (0 <= val <= 5):
            raise ValueError(f"Record '{out['name']}' score '{dim}'={val} out of range 0..5")
        out[dim] = val

    for list_field in ("aliases", "spirit_tags", "ingredients_list", "flavor_tags", "avoid_tags"):
        val = out.get(list_field, [])
        if isinstance(val, str):
            val = [x.strip().lstrip("#") for x in re.split(r"[,，]", val) if x.strip()]
        elif isinstance(val, list):
            val = [str(x).strip().lstrip("#") for x in val if str(x).strip()]
        else:
            val = []
        # Preserve order while deduplicating
        out[list_field] = list(dict.fromkeys(val))

    if not out["spirit_tags"]:
        out["spirit_tags"] = detect_spirit_tags(out.get("base_spirit", ""), out["category"], out["is_mocktail"])
    if not out["ingredients_list"]:
        out["ingredients_list"] = extract_ingredients_list(out["ingredients_text"])
    if not out.get("abv_tier"):
        out["abv_tier"] = normalize_abv_tier(out.get("abv_and_tier_text", ""), out["is_mocktail"])
    if not out.get("home_tier"):
        out["home_tier"] = normalize_home_tier(out.get("abv_and_tier_text", ""))
    if not out.get("source_tier"):
        out["source_tier"] = normalize_source_tier(out.get("source", ""), out["is_mocktail"])

    return out


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def upsert_records(
    conn: sqlite3.Connection,
    records: list[dict[str, Any]],
    on_conflict: str = "update",
) -> dict[str, int]:
    stats = {"inserted": 0, "updated": 0, "skipped": 0, "errors": 0}
    cur = conn.cursor()

    for raw in records:
        try:
            rec = validate_record(raw)
        except Exception as exc:
            stats["errors"] += 1
            print(f"[ERROR] {exc}", file=sys.stderr)
            continue

        exists = cur.execute("SELECT 1 FROM cocktails WHERE id = ?", (rec["id"],)).fetchone() is not None
        if exists and on_conflict == "skip":
            stats["skipped"] += 1
            continue

        cur.execute(
            """
            INSERT INTO cocktails (
                id, name, name_zh, aliases, category, is_mocktail, is_warm,
                base_spirit, spirit_tags, source, source_tier,
                ingredients_text, ingredients_list, method_and_glass,
                flavor_tags, sweet, sour, bitter, boozy, crisp,
                avoid_tags, avoid_note, abv_tier, home_tier, abv_and_tier_text,
                mood_and_season, tasting_imagery, story, mocktail_sub, region, updated_at
            ) VALUES (
                :id, :name, :name_zh, :aliases, :category, :is_mocktail, :is_warm,
                :base_spirit, :spirit_tags, :source, :source_tier,
                :ingredients_text, :ingredients_list, :method_and_glass,
                :flavor_tags, :sweet, :sour, :bitter, :boozy, :crisp,
                :avoid_tags, :avoid_note, :abv_tier, :home_tier, :abv_and_tier_text,
                :mood_and_season, :tasting_imagery, :story, :mocktail_sub, :region, datetime('now')
            )
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                name_zh = excluded.name_zh,
                aliases = excluded.aliases,
                category = excluded.category,
                is_mocktail = excluded.is_mocktail,
                is_warm = excluded.is_warm,
                base_spirit = excluded.base_spirit,
                spirit_tags = excluded.spirit_tags,
                source = excluded.source,
                source_tier = excluded.source_tier,
                ingredients_text = excluded.ingredients_text,
                ingredients_list = excluded.ingredients_list,
                method_and_glass = excluded.method_and_glass,
                flavor_tags = excluded.flavor_tags,
                sweet = excluded.sweet,
                sour = excluded.sour,
                bitter = excluded.bitter,
                boozy = excluded.boozy,
                crisp = excluded.crisp,
                avoid_tags = excluded.avoid_tags,
                avoid_note = excluded.avoid_note,
                abv_tier = excluded.abv_tier,
                home_tier = excluded.home_tier,
                abv_and_tier_text = excluded.abv_and_tier_text,
                mood_and_season = excluded.mood_and_season,
                tasting_imagery = excluded.tasting_imagery,
                story = excluded.story,
                mocktail_sub = excluded.mocktail_sub,
                region = excluded.region,
                updated_at = datetime('now')
            """,
            {
                "id": rec["id"],
                "name": rec["name"],
                "name_zh": rec["name_zh"],
                "aliases": json.dumps(rec["aliases"], ensure_ascii=False),
                "category": rec["category"],
                "is_mocktail": rec["is_mocktail"],
                "is_warm": rec["is_warm"],
                "base_spirit": rec.get("base_spirit", ""),
                "spirit_tags": json.dumps(rec["spirit_tags"], ensure_ascii=False),
                "source": rec.get("source", ""),
                "source_tier": rec.get("source_tier", "classic"),
                "ingredients_text": rec["ingredients_text"],
                "ingredients_list": json.dumps(rec["ingredients_list"], ensure_ascii=False),
                "method_and_glass": rec["method_and_glass"],
                "flavor_tags": json.dumps(rec["flavor_tags"], ensure_ascii=False),
                "sweet": rec["sweet"],
                "sour": rec["sour"],
                "bitter": rec["bitter"],
                "boozy": rec["boozy"],
                "crisp": rec["crisp"],
                "avoid_tags": json.dumps(rec["avoid_tags"], ensure_ascii=False),
                "avoid_note": rec.get("avoid_note", ""),
                "abv_tier": rec.get("abv_tier", ""),
                "home_tier": rec.get("home_tier", ""),
                "abv_and_tier_text": rec.get("abv_and_tier_text", ""),
                "mood_and_season": rec.get("mood_and_season", ""),
                "tasting_imagery": rec.get("tasting_imagery", ""),
                "story": rec.get("story", ""),
                "mocktail_sub": rec.get("mocktail_sub", ""),
                "region": rec.get("region", ""),
            },
        )

        # Refresh normalized tag index rows
        cur.execute("DELETE FROM cocktail_tags WHERE cocktail_id = ?", (rec["id"],))
        tag_rows: list[tuple[str, str, str]] = []
        for t in rec["flavor_tags"]:
            tag_rows.append((rec["id"], "flavor", t.lower()))
        for t in rec["avoid_tags"]:
            tag_rows.append((rec["id"], "avoid", t.lower()))
        for t in rec["spirit_tags"]:
            tag_rows.append((rec["id"], "spirit", t.lower()))
        for t in rec["ingredients_list"]:
            tag_rows.append((rec["id"], "ingredient", t.lower()))
        cur.executemany(
            "INSERT OR IGNORE INTO cocktail_tags(cocktail_id, tag_type, tag_value) VALUES (?, ?, ?)",
            tag_rows,
        )

        if exists:
            stats["updated"] += 1
        else:
            stats["inserted"] += 1

    conn.commit()
    return stats


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        try:
            records.append(json.loads(s))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name}:{lineno} JSON decode error: {exc}") from exc
    return records


def save_jsonl(records: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Cocktail-Puppy SQLite 酒库建库与批量导入工具")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite 数据库路径（默认 data/cocktails.db）")
    parser.add_argument("--from-markdown", type=Path, help="从旧版 classic_recipes.md 解析迁移")
    parser.add_argument("--from-jsonl", type=Path, action="append", help="从 JSONL 文件导入（可多次指定）")
    parser.add_argument("--from-json", type=Path, action="append", help="从 JSON 文件导入（数组或 {cocktails:[...]}）")
    parser.add_argument("--export-jsonl", type=Path, help="把解析结果同步导出为标准化 JSONL 源文件")
    parser.add_argument("--rebuild", action="store_true", help="清空并从 data/sources/*.jsonl 全量重建数据库")
    parser.add_argument(
        "--on-conflict",
        choices=["update", "skip"],
        default="update",
        help="遇到相同 id 时的策略（默认 update）",
    )
    args = parser.parse_args()

    records: list[dict[str, Any]] = []

    if args.rebuild:
        if args.db.exists():
            args.db.unlink()
        source_files = sorted(SOURCES_DIR.glob("*.jsonl"))
        if not source_files:
            print(f"[ERROR] 未在 {SOURCES_DIR} 找到任何 .jsonl 源文件", file=sys.stderr)
            return 1
        for sf in source_files:
            records.extend(load_jsonl(sf))

    if args.from_markdown:
        records.extend(parse_classic_recipes_markdown(args.from_markdown))

    if args.from_jsonl:
        for jp in args.from_jsonl:
            records.extend(load_jsonl(jp))

    if args.from_json:
        for jp in args.from_json:
            payload = json.loads(jp.read_text(encoding="utf-8"))
            if isinstance(payload, list):
                records.extend(payload)
            elif isinstance(payload, dict) and isinstance(payload.get("cocktails"), list):
                records.extend(payload["cocktails"])
            else:
                raise ValueError(f"Unsupported JSON format in {jp}")

    if args.export_jsonl:
        normalized = [validate_record(r) for r in records]
        save_jsonl(normalized, args.export_jsonl)
        print(f"[EXPORT] 已导出 {len(normalized)} 条标准化记录至 {args.export_jsonl}")

    args.db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(args.db)
    try:
        init_db(conn)
        if records:
            stats = upsert_records(conn, records, on_conflict=args.on_conflict)
            total = conn.execute("SELECT COUNT(*) FROM cocktails").fetchone()[0]
            print(
                f"[IMPORT] inserted={stats['inserted']} updated={stats['updated']} "
                f"skipped={stats['skipped']} errors={stats['errors']} | DB total={total}"
            )
            return 1 if stats["errors"] else 0
        else:
            total = conn.execute("SELECT COUNT(*) FROM cocktails").fetchone()[0]
            print(f"[INIT] Database ready at {args.db} (total={total})")
            return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
