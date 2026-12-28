#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cocktail-Puppy 标准化建库与扩库管道 v2.1（零外部依赖，仅使用 Python 标准库）

支持：
1. SQLite 酒库（data/cocktails.db）含血统父级（parent_id）、变体差异说明（twist_note）与批次（batch）
2. 跨批次三种去重策略：
   - --on-conflict merge（默认推荐）：保留已有高质量核心中文文案，合并新批次的别名与大赛/名店溯源
   - --on-conflict update：用新记录完整更新同 ID 条目
   - --on-conflict skip：跳过已有同 ID 或命中别名的条目
3. --check-duplicates：入库前进行精确重名/别名冲突检测 + 核心原料 Jaccard 指纹相似度体检（默认阈值 0.75）
4. --rebuild：从 data/sources/*.jsonl 按批次顺序一键全量重建数据库
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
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
    batch TEXT NOT NULL DEFAULT 'batch1_core',
    parent_id TEXT NOT NULL DEFAULT '',
    twist_note TEXT NOT NULL DEFAULT '',
    codex_template TEXT NOT NULL DEFAULT '',
    quality_tier TEXT NOT NULL DEFAULT 'A' CHECK(quality_tier IN ('S', 'A', 'B', 'C')),
    palate_review TEXT NOT NULL DEFAULT '',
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
"""

INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_cocktails_scores
    ON cocktails(sweet, sour, bitter, boozy, crisp);
CREATE INDEX IF NOT EXISTS idx_cocktails_flags
    ON cocktails(is_mocktail, is_warm, abv_tier, home_tier, source_tier, batch, quality_tier);
CREATE INDEX IF NOT EXISTS idx_cocktails_lineage
    ON cocktails(parent_id, batch, codex_template);
CREATE INDEX IF NOT EXISTS idx_cocktails_name
    ON cocktails(name COLLATE NOCASE, name_zh);
CREATE INDEX IF NOT EXISTS idx_cocktail_tags_lookup
    ON cocktail_tags(tag_type, tag_value, cocktail_id);
"""

SPIRIT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("whiskey", ["威士忌", "波本", "黑麦", "苏格兰", "爱尔兰", "艾雷岛", "whiskey", "whisky", "bourbon", "rye", "scotch"]),
    ("gin", ["金酒", "琴酒", "gin"]),
    ("rum", ["朗姆", "rum", "卡莎萨", "cachaça", "cachaca"]),
    ("vodka", ["伏特加", "vodka"]),
    ("tequila", ["龙舌兰", "tequila"]),
    ("mezcal", ["梅斯卡尔", "mezcal"]),
    ("brandy", ["白兰地", "干邑", "雅文邑", "苹果白兰地", "皮斯科", "brandy", "cognac", "armagnac", "applejack", "calvados", "pisco"]),
    ("sake_shochu", ["清酒", "烧酒", "梅酒", "白酒", "sake", "shochu", "umeshu", "baijiu"]),
    ("wine", ["红葡萄酒", "白葡萄酒", "起泡酒", "香槟", "prosecco", "cava", "雪莉酒", "味美思", "波特", "利莱", "vermouth", "sherry", "lillet", "wine", "port"]),
    ("liqueur", ["aperol", "阿佩罗", "campari", "金巴利", "利口酒", "杏仁利口酒", "amaretto", "接骨木花", "amaro", "chartreuse", "查特酒", "suze", "fernet", "苦精", "angostura", "licor 43", "pimm", "midori", "蜜多丽"]),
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

# Normalization map for ingredient fingerprint comparison across batches
FINGERPRINT_SYNONYMS: list[tuple[str, list[str]]] = [
    ("gin", ["金酒", "琴酒", "伦敦干金", "gin"]),
    ("bourbon", ["波本", "bourbon"]),
    ("rye", ["黑麦威士忌", "rye"]),
    ("scotch", ["苏格兰威士忌", "艾雷岛", "scotch", "islay"]),
    ("irish_whiskey", ["爱尔兰威士忌", "irish whiskey"]),
    ("whiskey", ["威士忌", "whiskey", "whisky"]),
    ("white_rum", ["白朗姆", "white rum", "light rum"]),
    ("aged_rum", ["陈年朗姆", "黑朗姆", "牙买加朗姆", "金朗姆", "aged rum", "dark rum"]),
    ("cachaca", ["卡莎萨", "cachaça", "cachaca"]),
    ("vodka", ["伏特加", "vodka"]),
    ("tequila", ["龙舌兰", "tequila"]),
    ("mezcal", ["梅斯卡尔", "mezcal"]),
    ("cognac", ["干邑", "白兰地", "cognac", "brandy"]),
    ("pisco", ["皮斯科", "pisco"]),
    ("sake_shochu", ["清酒", "烧酒", "sake", "shochu"]),
    ("campari", ["金巴利", "campari"]),
    ("aperol", ["阿佩罗", "aperol"]),
    ("sweet_vermouth", ["甜味美思", "红味美思", "sweet vermouth"]),
    ("dry_vermouth", ["干味美思", "白味美思", "dry vermouth"]),
    ("lillet", ["利莱", "lillet"]),
    ("suze", ["苏滋", "龙胆利口酒", "suze"]),
    ("chartreuse", ["查特酒", "chartreuse"]),
    ("maraschino", ["黑樱桃利口酒", "maraschino"]),
    ("triple_sec", ["君度", "橙味利口酒", "库拉索", "cointreau", "curaçao", "triple sec"]),
    ("amaro", ["阿玛罗", "amaro", "averna", "fernet", "nonino"]),
    ("sherry", ["雪莉酒", "sherry", "px"]),
    ("coffee_liqueur", ["咖啡利口酒", "kahlúa", "kahlua"]),
    ("espresso", ["浓缩咖啡", "黑咖啡", "espresso", "coffee"]),
    ("lime", ["青柠", "lime"]),
    ("lemon", ["柠檬", "lemon"]),
    ("grapefruit", ["西柚", "葡萄柚", "grapefruit"]),
    ("orange", ["鲜橙", "橙汁", "橙子", "orange"]),
    ("pineapple", ["菠萝", "pineapple"]),
    ("ginger", ["姜汁", "生姜", "老姜", "ginger"]),
    ("mint", ["薄荷", "mint"]),
    ("basil", ["罗勒", "basil"]),
    ("cucumber", ["黄瓜", "cucumber"]),
    ("tea_matcha", ["抹茶", "乌龙", "伯爵茶", "红茶", "茉莉", "matcha", "earl grey", "oolong", "tea"]),
    ("honey", ["蜂蜜", "honey"]),
    ("agave", ["龙舌兰蜜", "agave"]),
    ("orgeat", ["杏仁糖浆", "orgeat"]),
    ("simple_syrup", ["糖浆", "白糖", "方糖", "红糖", "枫糖", "syrup", "sugar"]),
    ("soda", ["苏打水", "气泡水", "soda"]),
    ("tonic", ["汤力水", "tonic"]),
    ("prosecco_champagne", ["香槟", "起泡酒", "prosecco", "champagne", "cava"]),
    ("angostura", ["安高天娜", "芳香苦精", "angostura"]),
    ("absinthe", ["苦艾酒", "absinthe"]),
    ("egg_white", ["蛋清", "蛋白", "aquafaba", "egg white"]),
    ("cream_dairy", ["淡奶油", "鲜奶油", "牛奶", "黄油", "炼乳", "cream", "milk", "butter"]),
    ("coconut", ["椰浆", "椰子", "coconut"]),
    ("amaretto", ["杏仁利口酒", "amaretto", "disaronno"]),
    ("berry_liqueur", ["黑莓利口酒", "黑加仑利口酒", "覆盆子", "树莓", "樱桃白兰地", "cassis", "chambord", "mûre", "heering"]),
    ("peach", ["白桃", "peach"]),
    ("grenadine", ["石榴糖浆", "grenadine"]),
    ("osmanthus", ["桂花", "osmanthus"]),
    ("yuzu", ["香柚", "柚子", "yuzu"]),
    ("red_wine", ["红葡萄酒", "干红", "red wine"]),
    ("white_wine", ["干白葡萄酒", "white wine"]),
    ("cocoa", ["可可", "巧克力", "cacao", "chocolate"]),
    ("midori", ["蜜多丽", "哈密瓜", "midori"]),
    ("licor_43", ["licor 43", "43号"]),
    ("elderflower", ["接骨木花", "st-germain", "elderflower"]),
    ("lychee", ["荔枝", "lychee"]),
    ("plum", ["乌梅", "梅酒", "umeshu", "plum"]),
    ("olive_oil", ["橄榄油", "olive oil"]),
]


def slugify(name: str) -> str:
    # Transliterate Latin accents cleanly (e.g. Piña -> pina, Vieux Carré -> vieux-carre)
    norm = unicodedata.normalize("NFKD", name)
    stripped = "".join(ch for ch in norm if not unicodedata.combining(ch))
    slug = stripped.lower().strip()
    slug = slug.replace("'", "").replace("’", "").replace("&", " and ").replace("#", " ")
    slug = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug or "unnamed-cocktail"


def compute_fingerprint(rec: dict[str, Any]) -> set[str]:
    """Compute normalized canonical ingredient set for cross-batch similarity checks."""
    hay = f"{rec.get('base_spirit', '')} {rec.get('ingredients_text', '')}".lower()
    fp: set[str] = set()
    for token, kws in FINGERPRINT_SYNONYMS:
        if any(kw in hay for kw in kws):
            fp.add(token)
    return fp


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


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
    cleaned = re.sub(r"\*\*[^*]+\*\*[:：]?", "", ingredients_text)
    cleaned = re.sub(r"（[^）]*）|\([^)]*\)", "", cleaned)
    parts = re.split(r"[/+、,，]", cleaned)
    tokens: list[str] = []
    for part in parts:
        item = part.strip()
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
    if any(k in s for k in ["world class", "legacy", "championship", "perfectionists", "大赛", "冠军", "获奖", "competition"]):
        return "competition"
    if any(k in s for k in ["50 best", "death & co", "pdt", "milk & honey", "pegu club", "bar leone", "coa", "hope & sesame", "bar trench", "connaught", "dante", "dead rabbit", "le lion", "savoy", "raffles", "soggy dollar", "bar basso", "la capilla", "smuggler", "harry's", "门店", "名店"]):
        return "bar_signature"
    if "iba" in s:
        return "iba"
    if any(k in s for k in ["地区", "国民", "传统", "巴西", "秘鲁", "墨西哥", "古巴", "日本", "中式", "英伦", "意大利", "regional"]):
        return "regional"
    if any(k in s for k in ["savoy", "18", "19世纪", "历史", "historical"]):
        return "historical"
    if is_mocktail:
        return "mocktail_core"
    return "classic"


def validate_record(rec: dict[str, Any], default_batch: str = "batch1_core") -> dict[str, Any]:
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
    out["batch"] = str(out.get("batch") or default_batch).strip()
    out["parent_id"] = str(out.get("parent_id") or "").strip()
    out["twist_note"] = str(out.get("twist_note") or "").strip()
    out["codex_template"] = str(out.get("codex_template") or "").strip()
    default_q = "S" if out["batch"] in ("batch1_core", "batch2_awards_bars") else "A"
    out["quality_tier"] = str(out.get("quality_tier") or default_q).strip().upper()
    if out["quality_tier"] not in ("S", "A", "B", "C"):
        raise ValueError(f"Record '{out['name']}' invalid quality_tier={out['quality_tier']}")
    out["palate_review"] = str(out.get("palate_review") or "").strip()
    out["region"] = str(out.get("region") or "").strip()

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
    if not out.get("avoid_note"):
        out["avoid_note"] = " ".join(f"`#{t}`" for t in out["avoid_tags"]) if out["avoid_tags"] else "无明显雷区"

    return out


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_SQL)
    # Seamless migration for existing v2.0 DBs lacking new columns
    cols = {row[1] for row in conn.execute("PRAGMA table_info(cocktails)").fetchall()}
    for col, ddl in [
        ("batch", "ALTER TABLE cocktails ADD COLUMN batch TEXT NOT NULL DEFAULT 'batch1_core'"),
        ("parent_id", "ALTER TABLE cocktails ADD COLUMN parent_id TEXT NOT NULL DEFAULT ''"),
        ("twist_note", "ALTER TABLE cocktails ADD COLUMN twist_note TEXT NOT NULL DEFAULT ''"),
        ("codex_template", "ALTER TABLE cocktails ADD COLUMN codex_template TEXT NOT NULL DEFAULT ''"),
        ("quality_tier", "ALTER TABLE cocktails ADD COLUMN quality_tier TEXT NOT NULL DEFAULT 'S'"),
        ("palate_review", "ALTER TABLE cocktails ADD COLUMN palate_review TEXT NOT NULL DEFAULT ''"),
    ]:
        if col not in cols:
            conn.execute(ddl)
    conn.executescript(INDEX_SQL)
    conn.commit()


def find_existing_id(conn: sqlite3.Connection, rec: dict[str, Any]) -> str | None:
    """Match existing record by exact id, case-insensitive name, or alias."""
    row = conn.execute("SELECT id FROM cocktails WHERE id = ?", (rec["id"],)).fetchone()
    if row:
        return row[0]
    row = conn.execute(
        "SELECT id FROM cocktails WHERE LOWER(name) = LOWER(?) OR (name_zh != '' AND name_zh = ?)",
        (rec["name"], rec["name_zh"]),
    ).fetchone()
    if row:
        return row[0]
    # Check aliases in DB
    target_names = {rec["name"].lower(), rec["id"]} | {a.lower() for a in rec["aliases"]}
    for cid, alias_json in conn.execute("SELECT id, aliases FROM cocktails").fetchall():
        db_aliases = {a.lower() for a in json.loads(alias_json)}
        if db_aliases & target_names:
            return cid
    return None


def check_duplicates(
    conn: sqlite3.Connection,
    records: list[dict[str, Any]],
    threshold: float = 0.75,
) -> dict[str, list[dict[str, Any]]]:
    """Audit candidate records against DB and against each other for exact & fingerprint similarity."""
    existing_rows = conn.execute(
        "SELECT id, name, name_zh, aliases, base_spirit, ingredients_text, parent_id FROM cocktails"
    ).fetchall()
    existing_pool = []
    for cid, name, name_zh, aliases, base_sp, ing_txt, pid in existing_rows:
        existing_pool.append({
            "id": cid,
            "name": name,
            "name_zh": name_zh,
            "aliases": [a.lower() for a in json.loads(aliases)],
            "fp": compute_fingerprint({"base_spirit": base_sp, "ingredients_text": ing_txt}),
            "parent_id": pid,
        })

    report: dict[str, list[dict[str, Any]]] = {"exact_conflicts": [], "high_similarity": [], "lineage_variants": []}
    seen_in_batch: list[dict[str, Any]] = []

    for raw in records:
        rec = validate_record(raw)
        rec_fp = compute_fingerprint(rec)
        all_compare = existing_pool + seen_in_batch

        exact_hit = None
        for other in all_compare:
            if (
                other["id"] == rec["id"]
                or other["name"].lower() == rec["name"].lower()
                or rec["name"].lower() in other["aliases"]
            ):
                exact_hit = other
                break
        if exact_hit:
            report["exact_conflicts"].append({"candidate": rec["name"], "matches": exact_hit["name"], "id": exact_hit["id"]})
        else:
            for other in all_compare:
                sim = jaccard(rec_fp, other["fp"])
                if sim >= threshold:
                    entry = {
                        "candidate": rec["name"],
                        "similar_to": other["name"],
                        "similarity": round(sim, 2),
                        "parent_id": rec["parent_id"],
                        "has_twist_note": bool(rec["twist_note"]),
                    }
                    if rec["parent_id"]:
                        report["lineage_variants"].append(entry)
                    else:
                        report["high_similarity"].append(entry)
                    break

        seen_in_batch.append({
            "id": rec["id"],
            "name": rec["name"],
            "name_zh": rec["name_zh"],
            "aliases": [a.lower() for a in rec["aliases"]],
            "fp": rec_fp,
            "parent_id": rec["parent_id"],
        })

    return report


def merge_provenance(conn: sqlite3.Connection, existing_id: str, rec: dict[str, Any]) -> None:
    """Preserve core curated copy while merging new source provenance, aliases, region, and lineage."""
    row = conn.execute(
        "SELECT aliases, source, parent_id, twist_note, region FROM cocktails WHERE id = ?",
        (existing_id,),
    ).fetchone()
    old_aliases = json.loads(row[0])
    new_aliases = list(dict.fromkeys(old_aliases + rec["aliases"] + ([rec["name"]] if rec["name"].lower() != existing_id else [])))
    old_source = row[1] or ""
    new_source = old_source
    if rec.get("source") and rec["source"] not in old_source:
        new_source = f"{old_source}｜{rec['source']}" if old_source else rec["source"]

    parent_id = row[2] or rec.get("parent_id", "")
    twist_note = row[3] or rec.get("twist_note", "")
    region = row[4] or rec.get("region", "")

    conn.execute(
        """
        UPDATE cocktails
        SET aliases = ?, source = ?, parent_id = ?, twist_note = ?, region = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (json.dumps(new_aliases, ensure_ascii=False), new_source, parent_id, twist_note, region, existing_id),
    )


def upsert_records(
    conn: sqlite3.Connection,
    records: list[dict[str, Any]],
    on_conflict: str = "merge",
    default_batch: str = "batch1_core",
) -> dict[str, int]:
    stats = {"inserted": 0, "updated": 0, "merged": 0, "skipped": 0, "errors": 0}
    cur = conn.cursor()

    for raw in records:
        try:
            rec = validate_record(raw, default_batch=default_batch)
        except Exception as exc:
            stats["errors"] += 1
            print(f"[ERROR] {exc}", file=sys.stderr)
            continue

        existing_id = find_existing_id(conn, rec)
        if existing_id:
            if on_conflict == "skip":
                stats["skipped"] += 1
                continue
            if on_conflict == "merge":
                merge_provenance(conn, existing_id, rec)
                stats["merged"] += 1
                continue
            # update mode overwrites existing_id
            rec["id"] = existing_id

        cur.execute(
            """
            INSERT INTO cocktails (
                id, name, name_zh, aliases, category, is_mocktail, is_warm,
                base_spirit, spirit_tags, source, source_tier, batch, parent_id, twist_note,
                codex_template, quality_tier, palate_review,
                ingredients_text, ingredients_list, method_and_glass,
                flavor_tags, sweet, sour, bitter, boozy, crisp,
                avoid_tags, avoid_note, abv_tier, home_tier, abv_and_tier_text,
                mood_and_season, tasting_imagery, story, mocktail_sub, region, updated_at
            ) VALUES (
                :id, :name, :name_zh, :aliases, :category, :is_mocktail, :is_warm,
                :base_spirit, :spirit_tags, :source, :source_tier, :batch, :parent_id, :twist_note,
                :codex_template, :quality_tier, :palate_review,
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
                batch = excluded.batch,
                parent_id = excluded.parent_id,
                twist_note = excluded.twist_note,
                codex_template = excluded.codex_template,
                quality_tier = excluded.quality_tier,
                palate_review = excluded.palate_review,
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
                "batch": rec["batch"],
                "parent_id": rec["parent_id"],
                "twist_note": rec["twist_note"],
                "codex_template": rec["codex_template"],
                "quality_tier": rec["quality_tier"],
                "palate_review": rec["palate_review"],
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

        if existing_id:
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
    parser = argparse.ArgumentParser(description="Cocktail-Puppy SQLite 酒库建库、查重与批量扩库工具")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite 数据库路径（默认 data/cocktails.db）")
    parser.add_argument("--from-jsonl", type=Path, action="append", help="从 JSONL 文件导入（可多次指定）")
    parser.add_argument("--from-json", type=Path, action="append", help="从 JSON 文件导入")
    parser.add_argument("--batch", type=str, default="batch1_core", help="未标注 batch 字段时的默认批次名")
    parser.add_argument("--rebuild", action="store_true", help="清空并从 data/sources/*.jsonl 按顺序全量重建数据库")
    parser.add_argument("--check-duplicates", action="store_true", help="仅做重名与原料指纹相似度体检，不写入数据库")
    parser.add_argument("--sim-threshold", type=float, default=0.75, help="指纹高相似度告警阈值（默认 0.75）")
    parser.add_argument(
        "--on-conflict",
        choices=["merge", "update", "skip"],
        default="merge",
        help="遇到同 ID/重名时的策略：merge=保留核心文案合并溯源(默认) / update=覆盖 / skip=跳过",
    )
    args = parser.parse_args()

    batch_inputs: list[tuple[str, list[dict[str, Any]]]] = []

    if args.rebuild:
        if args.db.exists() and not args.check_duplicates:
            args.db.unlink()
        source_files = sorted(SOURCES_DIR.glob("*.jsonl"))
        if not source_files:
            print(f"[ERROR] 未在 {SOURCES_DIR} 找到任何 .jsonl 源文件", file=sys.stderr)
            return 1
        # Ensure core_65 loads first so Batch 1 always wins merge priority
        source_files.sort(key=lambda p: (0 if "core" in p.name else 1, p.name))
        for sf in source_files:
            inferred = "batch1_core" if "core" in sf.name else sf.stem
            batch_inputs.append((inferred, load_jsonl(sf)))

    if args.from_jsonl:
        for jp in args.from_jsonl:
            batch_inputs.append((args.batch if args.batch != "batch1_core" else jp.stem, load_jsonl(jp)))

    if args.from_json:
        for jp in args.from_json:
            payload = json.loads(jp.read_text(encoding="utf-8"))
            recs = payload if isinstance(payload, list) else payload.get("cocktails", [])
            batch_inputs.append((args.batch, recs))

    args.db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(args.db)
    try:
        init_db(conn)
        if args.check_duplicates:
            flat = [r for _, recs in batch_inputs for r in recs]
            report = check_duplicates(conn, flat, threshold=args.sim_threshold)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            print(
                f"[DEDUP CHECK] exact_conflicts={len(report['exact_conflicts'])} "
                f"high_similarity_unlinked={len(report['high_similarity'])} "
                f"documented_lineage_variants={len(report['lineage_variants'])}"
            )
            return 0

        tot_stats = {"inserted": 0, "updated": 0, "merged": 0, "skipped": 0, "errors": 0}
        for bname, recs in batch_inputs:
            st = upsert_records(conn, recs, on_conflict=args.on_conflict, default_batch=bname)
            for k in tot_stats:
                tot_stats[k] += st[k]

        total = conn.execute("SELECT COUNT(*) FROM cocktails").fetchone()[0]
        if batch_inputs:
            print(
                f"[IMPORT] inserted={tot_stats['inserted']} merged={tot_stats['merged']} "
                f"updated={tot_stats['updated']} skipped={tot_stats['skipped']} "
                f"errors={tot_stats['errors']} | DB total={total}"
            )
            return 1 if tot_stats["errors"] else 0
        print(f"[INIT] Database ready at {args.db} (total={total})")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
