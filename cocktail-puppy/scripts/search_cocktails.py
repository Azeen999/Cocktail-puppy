#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cocktail-Puppy 零依赖精准检索引擎 v2.1（仅使用 Python 标准库）

新增能力（面向千款以上多批次酒库）：
- 同血统折叠（默认开启，防止同家族变体刷屏 Top N；--no-collapse 可关闭）
- 血统展开查询（--family negroni / --family old-fashioned 查看原版及全部名店改编与差异说明）
- 按批次（--batch）、来源层级（--source-tier：competition/bar_signature/iba/regional）、地区（--region）精准筛选
"""

from __future__ import annotations

import argparse
import json
import random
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

SPIRIT_ALIASES: dict[str, str] = {
    "whiskey": "whiskey",
    "whisky": "whiskey",
    "bourbon": "whiskey",
    "rye": "whiskey",
    "scotch": "whiskey",
    "威士忌": "whiskey",
    "波本": "whiskey",
    "黑麦": "whiskey",
    "苏威": "whiskey",
    "gin": "gin",
    "金酒": "gin",
    "琴酒": "gin",
    "rum": "rum",
    "朗姆": "rum",
    "朗姆酒": "rum",
    "卡莎萨": "rum",
    "cachaca": "rum",
    "vodka": "vodka",
    "伏特加": "vodka",
    "tequila": "tequila",
    "龙舌兰": "tequila",
    "mezcal": "mezcal",
    "梅斯卡尔": "mezcal",
    "brandy": "brandy",
    "cognac": "brandy",
    "白兰地": "brandy",
    "干邑": "brandy",
    "皮斯科": "brandy",
    "pisco": "brandy",
    "sake": "sake_shochu",
    "shochu": "sake_shochu",
    "清酒": "sake_shochu",
    "烧酒": "sake_shochu",
    "梅酒": "sake_shochu",
    "白酒": "sake_shochu",
    "wine": "wine",
    "红酒": "wine",
    "葡萄酒": "wine",
    "香槟": "wine",
    "起泡酒": "wine",
    "雪莉": "wine",
    "味美思": "wine",
    "liqueur": "liqueur",
    "利口酒": "liqueur",
    "阿佩罗": "liqueur",
    "金巴利": "liqueur",
    "无酒精": "none",
    "mocktail": "none",
    "none": "none",
}

AVOID_ALIASES: dict[str, str] = {
    "蛋清": "含生蛋清",
    "生蛋清": "含生蛋清",
    "鸡蛋": "含生蛋清",
    "奶": "含乳制品",
    "牛奶": "含乳制品",
    "奶油": "含乳制品",
    "乳糖": "含乳制品",
    "乳制品": "含乳制品",
    "椰浆": "含椰浆",
    "椰奶": "含椰浆",
    "咖啡": "含咖啡因",
    "咖啡因": "含咖啡因",
    "苦": "强药草苦",
    "药草苦": "强药草苦",
    "中药": "强药草苦",
    "烟熏": "强烟熏",
    "泥煤": "强烟熏",
    "茴香": "强茴香香料",
    "肉桂": "暖香料肉桂八角",
    "八角": "暖香料肉桂八角",
    "丁香": "暖香料肉桂八角",
    "暖香料": "暖香料肉桂八角",
    "气泡": "高气泡",
    "碳酸": "高气泡",
    "带气": "高气泡",
    "偏甜": "偏甜",
    "甜腻": "偏甜",
    "烈": "高烈度",
    "高度": "高烈度",
    "坚果": "含坚果/杏仁",
    "杏仁": "含坚果/杏仁",
    "辛辣": "含辛辣",
    "辣": "含辛辣",
    "姜": "含辛辣",
}

SAFE_DEFAULT_EXCLUDES = [
    "强药草苦",
    "强烟熏",
    "强茴香香料",
    "含生蛋清",
    "含坚果/杏仁",
    "高烈度",
]


def split_csv(values: list[str] | None) -> list[str]:
    if not values:
        return []
    out: list[str] = []
    for v in values:
        for part in re.split(r"[,，]", v):
            s = part.strip().lstrip("#")
            if s and s not in out:
                out.append(s)
    return out


def normalize_avoid(tag: str) -> str:
    t = tag.strip().lstrip("#")
    return AVOID_ALIASES.get(t, t)


def normalize_spirit(spirit: str) -> str:
    s = spirit.strip().lower()
    return SPIRIT_ALIASES.get(s, s)


def print_stats(conn: sqlite3.Connection) -> None:
    total = conn.execute("SELECT COUNT(*) FROM cocktails").fetchone()[0]
    mocktails = conn.execute("SELECT COUNT(*) FROM cocktails WHERE is_mocktail = 1").fetchone()[0]
    warm = conn.execute("SELECT COUNT(*) FROM cocktails WHERE is_warm = 1").fetchone()[0]
    variants = conn.execute("SELECT COUNT(*) FROM cocktails WHERE parent_id != ''").fetchone()[0]
    families = conn.execute("SELECT COUNT(DISTINCT parent_id) FROM cocktails WHERE parent_id != ''").fetchone()[0]

    print("=== Cocktail-Puppy 酒库统计 ===")
    print(f"总计：{total} 款（含酒精 {total - mocktails} 款｜无酒精 Mocktail {mocktails} 款｜暖饮热调 {warm} 款）")
    print(f"血统变体：{variants} 款改编/名店变体，归属 {families} 个经典父级家族")

    print("\n按品控评级分布（调酒师结构与风味品鉴）：")
    q_labels = {
        "S": "典范/大师名店级（优先主动推荐）",
        "A": "结构平衡耐喝级（可放心日常推荐）",
        "B": "小众/偏科特色级（按特定偏好或清库存推荐）",
        "C": "猎奇/争议/高踩雷风险级（入库可查，日常默认屏蔽）",
    }
    for qt in ("S", "A", "B", "C"):
        cnt = conn.execute("SELECT COUNT(*) FROM cocktails WHERE quality_tier = ?", (qt,)).fetchone()[0]
        if cnt:
            print(f"  - [{qt}级] {cnt} 款 — {q_labels[qt]}")

    print("\n按批次分布：")
    for b, cnt in conn.execute("SELECT batch, COUNT(*) AS c FROM cocktails GROUP BY batch ORDER BY batch ASC"):
        print(f"  - {b}: {cnt} 款")

    print("\n按来源层级分布：")
    for tier, cnt in conn.execute("SELECT source_tier, COUNT(*) AS c FROM cocktails GROUP BY source_tier ORDER BY c DESC"):
        print(f"  - {tier}: {cnt} 款")

    print("\n按分类分布：")
    for cat, cnt in conn.execute(
        "SELECT category, COUNT(*) AS c FROM cocktails GROUP BY category ORDER BY c DESC, category ASC"
    ):
        print(f"  - {cat}: {cnt} 款")

    print("\n按地区分布（已标注地区）：")
    reg_rows = conn.execute(
        "SELECT region, COUNT(*) AS c FROM cocktails WHERE region != '' GROUP BY region ORDER BY c DESC"
    ).fetchall()
    if reg_rows:
        print("  " + " | ".join(f"{r}({c})" for r, c in reg_rows))
    else:
        print("  暂无地区标注")

    print("\n避雷标签覆盖：")
    avoid_rows = conn.execute(
        "SELECT tag_value, COUNT(*) AS c FROM cocktail_tags WHERE tag_type = 'avoid' "
        "GROUP BY tag_value ORDER BY c DESC"
    ).fetchall()
    print("  " + " | ".join(f"#{t}({c})" for t, c in avoid_rows))


def score_home_inventory(row: sqlite3.Row, have_items: list[str]) -> tuple[int, list[str]]:
    hay = f"{row['base_spirit']} {row['ingredients_text']}".lower()
    matched = [item for item in have_items if item.lower() in hay]
    return len(matched), matched


def format_brief(
    row: sqlite3.Row,
    matched_inv: list[str] | None = None,
    folded_count: int = 0,
) -> str:
    title = f"{row['name']}（{row['name_zh']}）" if row["name_zh"] else row["name"]
    flavors = " ".join(f"#{t}" for t in json.loads(row["flavor_tags"]))
    avoid = row["avoid_note"] or "无明显雷区"
    meta_extra = []
    if row["region"]:
        meta_extra.append(row["region"])
    if row["source_tier"] in ("competition", "bar_signature"):
        meta_extra.append("大赛/名店")
    extra_str = ("｜" + "·".join(meta_extra)) if meta_extra else ""
    q_badge = f"[{row['quality_tier']}级]"
    tpl_str = f"｜{row['codex_template']}" if row["codex_template"] else ""
    lineage_line = f"\n  血统变体（源自 `{row['parent_id']}`）：{row['twist_note']}" if row["parent_id"] else ""
    review_line = f"\n  酒保品控评语：{row['palate_review']}" if row["palate_review"] else ""
    fold_line = (
        f"\n  [同血统折叠：该家族还有 {folded_count} 款变体，可用 --family {row['parent_id'] or row['id']} 展开]"
        if folded_count > 0 else ""
    )
    inv_line = f"\n  命中库存：{', '.join(matched_inv)}" if matched_inv else ""
    return (
        f"- {q_badge} [{row['id']}] {title}｜{row['category']}{tpl_str}｜{row['abv_tier']}｜{row['home_tier']}{extra_str}\n"
        f"  五维：甜{row['sweet']} 酸{row['sour']} 苦{row['bitter']} 烈{row['boozy']} 清爽{row['crisp']}｜"
        f"风味：{flavors}｜避雷：{avoid}\n"
        f"  情绪/时令：{row['mood_and_season']}{review_line}{lineage_line}{inv_line}{fold_line}"
    )


def format_full(
    row: sqlite3.Row,
    matched_inv: list[str] | None = None,
    folded_count: int = 0,
) -> str:
    title = f"{row['name']}（{row['name_zh']}）" if row["name_zh"] else row["name"]
    flavors = " ".join(f"`#{t}`" for t in json.loads(row["flavor_tags"]))
    avoid = row["avoid_note"] or "无明显雷区"
    reg = f"｜地区：{row['region']}" if row["region"] else ""
    tpl = f"｜结构模板：{row['codex_template']}" if row["codex_template"] else ""
    lines = [
        f"### [{row['quality_tier']}级] {title}",
        f"* **ID / 分类**：`{row['id']}`｜{row['category']}{tpl}｜来源：{row['source'] or row['source_tier']}{reg}｜批次：{row['batch']}",
        f"* **基底**：{row['base_spirit']}",
    ]
    if row["palate_review"]:
        lines.append(f"* **调酒师品控诊断**：{row['palate_review']}")
    if row["parent_id"]:
        lines.append(f"* **血统变体**：源自 `{row['parent_id']}`｜改动点：{row['twist_note'] or '经典改编变体'}")
    lines.extend([
        f"* **五维坐标**：甜 {row['sweet']}/5｜酸 {row['sour']}/5｜苦 {row['bitter']}/5｜烈 {row['boozy']}/5｜清爽 {row['crisp']}/5",
        f"* **风味标签**：{flavors}",
        f"* **避雷标签**：{avoid}",
        f"* **酒精度与门槛**：{row['abv_and_tier_text'] or (row['abv_tier'] + '｜' + row['home_tier'])}",
        f"* **标准配比**：{row['ingredients_text']}",
        f"* **手法与杯具**：{row['method_and_glass']}",
        f"* **情绪与时令**：{row['mood_and_season']}",
        f"* **入口画面感**：{row['tasting_imagery']}",
        f"* **一句话故事**：{row['story']}",
    ])
    if row["mocktail_sub"]:
        lines.append(f"* **Mocktail 替补**：{row['mocktail_sub']}")
    if matched_inv:
        lines.append(f"* **命中已有材料（{len(matched_inv)}项）**：{', '.join(matched_inv)}")
    if folded_count > 0:
        fam = row["parent_id"] or row["id"]
        lines.append(f"* **同血统变体提示**：该家族还有 {folded_count} 款名店/大赛变体，运行 `--family {fam}` 可全部展开")
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Cocktail-Puppy 精准酒库检索工具 v2.1")
    p.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite 数据库路径")
    p.add_argument("--stats", action="store_true", help="输出酒库统计概览")
    p.add_argument("--name", type=str, help="按酒名（中文或英文）查找")
    p.add_argument("--family", type=str, help="按血统家族展开原版及全部名店/大赛变体（如 negroni / old-fashioned）")
    p.add_argument("-q", "--query", type=str, help="综合关键词搜索（支持空格分隔多个词）")

    p.add_argument("--mocktail", action="store_true", help="仅查无酒精 Mocktail")
    p.add_argument("--alcoholic", action="store_true", help="仅查含酒精酒款")
    p.add_argument("--warm", action="store_true", help="仅查热饮/暖饮")
    p.add_argument("--cold", action="store_true", help="仅查冷饮/冰饮")

    p.add_argument("--spirit", action="append", help="基酒筛选（中英文均可，逗号分隔）")
    p.add_argument("--category", type=str, help="分类关键字筛选")
    p.add_argument("--flavor", action="append", help="风味标签筛选（逗号分隔，默认命中任一）")
    p.add_argument("--flavor-all", action="store_true", help="要求同时命中所有 --flavor 标签")
    p.add_argument("--exclude", action="append", help="避雷标签一票否决（逗号分隔，如 含咖啡因,强药草苦,高气泡）")
    p.add_argument("--abv-tier", action="append", help="酒精度档位筛选")
    p.add_argument("--home-tier", action="append", help="居家门槛筛选（便利店/基础家吧/专业酒吧）")
    p.add_argument("--source", type=str, help="来源/大赛/酒吧名关键字筛选（如 World Class / Death & Co / Bar Leone）")
    p.add_argument("--source-tier", action="append", help="来源层级（competition/bar_signature/iba/regional/classic/mocktail_core）")
    p.add_argument("--batch", type=str, help="按批次筛选（如 batch1_core / batch2_awards_bars / batch3_open_books）")
    p.add_argument("--region", type=str, help="按地区筛选（如 日本/中国/亚洲/意大利/拉美/英国/美国）")
    p.add_argument("--template", type=str, help="按 Cocktail Codex 根模板筛选（Old-Fashioned/Martini/Daiquiri/Sidecar/Highball/Flip/Warm/Mocktail/Punch/Shot）")
    p.add_argument("--quality", action="append", help="按精确品控评级筛选（S/A/B/C，逗号分隔）")
    p.add_argument("--min-quality", choices=["S", "A", "B", "C"], help="最低品控门槛（日常默认 A，清库存默认 B，查酒名/加 --include-all 不限）")
    p.add_argument("--include-all", action="store_true", help="关闭默认品控过滤，包含 B/C 级小众与猎奇争议款")
    p.add_argument("--have", action="append", help="按家里已有材料反查（逗号分隔，如 威士忌,柠檬,蜂蜜）")

    for dim, label in [("sweet", "甜"), ("sour", "酸"), ("bitter", "苦"), ("boozy", "烈"), ("crisp", "清爽")]:
        p.add_argument(f"--{dim}-min", type=int, help=f"{label}度下限 (0-5)")
        p.add_argument(f"--{dim}-max", type=int, help=f"{label}度上限 (0-5)")

    p.add_argument("--late-night", action="store_true", help="深夜护栏：自动排除 #含咖啡因")
    p.add_argument("--empty-stomach", action="store_true", help="空腹护栏：自动排除 #高烈度 且 烈<=3")
    p.add_argument("--safe-default", action="store_true", help="0信息安全牌滤网：排除高争议雷区且 烈<=3, 甜<=4")

    p.add_argument("--no-collapse", action="store_true", help="关闭同血统折叠（允许同一父级家族的多款变体同时出现在结果中）")
    p.add_argument("--sort", choices=["auto", "crisp", "sweet", "sour", "bitter", "boozy", "name", "random"], default="auto", help="排序方式")
    p.add_argument("--random", action="store_true", help="在同等匹配度下随机打散排序")
    p.add_argument("--limit", type=int, default=5, help="返回条数上限（默认 5）")
    p.add_argument("--format", choices=["full", "brief", "json"], default="full", help="输出格式（默认 full）")
    return p


def build_root_map(conn: sqlite3.Connection) -> dict[str, str]:
    """Resolve multi-hop parent_id chains (e.g. left-hand -> boulevardier -> negroni) to ultimate root id."""
    parents = dict(conn.execute("SELECT id, parent_id FROM cocktails").fetchall())
    roots: dict[str, str] = {}
    for cid in parents:
        cur = cid
        seen = {cur}
        while parents.get(cur) and parents[cur] in parents and parents[cur] not in seen:
            cur = parents[cur]
            seen.add(cur)
        roots[cid] = cur
    return roots


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    if not args.db.exists():
        print(f"[ERROR] 数据库不存在：{args.db}，请先运行 import_cocktails.py --rebuild", file=sys.stderr)
        return 1

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    try:
        if args.stats:
            print_stats(conn)
            return 0

        where: list[str] = []
        params: list[Any] = []

        root_map = build_root_map(conn)

        if args.family:
            fam_kw = args.family.strip().lower()
            root_row = conn.execute(
                "SELECT id FROM cocktails WHERE LOWER(id) = ? OR LOWER(name) = ? OR name_zh = ? LIMIT 1",
                (fam_kw, fam_kw, args.family.strip()),
            ).fetchone()
            fam_root = root_map.get(root_row["id"], root_row["id"]) if root_row else fam_kw
            family_ids = [cid for cid, rt in root_map.items() if rt == fam_root]
            if family_ids:
                placeholders = ",".join("?" for _ in family_ids)
                where.append(f"c.id IN ({placeholders})")
                params.extend(family_ids)
            else:
                where.append("1 = 0")
            args.no_collapse = True

        if args.mocktail and not args.alcoholic:
            where.append("c.is_mocktail = 1")
        elif args.alcoholic and not args.mocktail:
            where.append("c.is_mocktail = 0")

        if args.warm and not args.cold:
            where.append("c.is_warm = 1")
        elif args.cold and not args.warm:
            where.append("c.is_warm = 0")

        if args.name:
            kw = f"%{args.name.strip()}%"
            where.append("(c.name LIKE ? OR c.name_zh LIKE ? OR c.aliases LIKE ? OR c.id LIKE ?)")
            params.extend([kw, kw, kw, kw])
            args.no_collapse = True

        if args.query:
            tokens = [t.strip() for t in re.split(r"[\s,，]+", args.query) if t.strip()]
            for tok in tokens:
                kw = f"%{tok}%"
                where.append(
                    "(c.name LIKE ? OR c.name_zh LIKE ? OR c.aliases LIKE ? OR c.category LIKE ? "
                    "OR c.base_spirit LIKE ? OR c.ingredients_text LIKE ? OR c.flavor_tags LIKE ? "
                    "OR c.mood_and_season LIKE ? OR c.tasting_imagery LIKE ? OR c.story LIKE ? "
                    "OR c.source LIKE ? OR c.region LIKE ? OR c.twist_note LIKE ?)"
                )
                params.extend([kw] * 13)

        if args.category:
            where.append("c.category LIKE ?")
            params.append(f"%{args.category.strip()}%")

        if args.source:
            kw = f"%{args.source.strip()}%"
            where.append("(c.source LIKE ? OR c.source_tier LIKE ?)")
            params.extend([kw, kw])

        source_tiers = split_csv(args.source_tier)
        if source_tiers:
            placeholders = ",".join("?" for _ in source_tiers)
            where.append(f"c.source_tier IN ({placeholders})")
            params.extend(source_tiers)

        if args.batch:
            where.append("c.batch LIKE ?")
            params.append(f"%{args.batch.strip()}%")

        if args.region:
            where.append("c.region LIKE ?")
            params.append(f"%{args.region.strip()}%")

        if args.template:
            where.append("c.codex_template LIKE ?")
            params.append(f"%{args.template.strip()}%")

        qualities = [q.upper() for q in split_csv(args.quality)]
        if qualities:
            placeholders = ",".join("?" for _ in qualities)
            where.append(f"c.quality_tier IN ({placeholders})")
            params.extend(qualities)
        elif not args.include_all and not args.name and not args.family:
            # Smart default quality guardrail: S+A for general recs, S+A+B for home-bar --have
            min_q = args.min_quality or ("B" if args.have else "A")
            tier_map = {"S": ["S"], "A": ["S", "A"], "B": ["S", "A", "B"], "C": ["S", "A", "B", "C"]}
            allowed = tier_map[min_q]
            placeholders = ",".join("?" for _ in allowed)
            where.append(f"c.quality_tier IN ({placeholders})")
            params.extend(allowed)

        spirits = [normalize_spirit(s) for s in split_csv(args.spirit)]
        if spirits:
            placeholders = ",".join("?" for _ in spirits)
            where.append(
                f"EXISTS (SELECT 1 FROM cocktail_tags t WHERE t.cocktail_id = c.id "
                f"AND t.tag_type = 'spirit' AND t.tag_value IN ({placeholders}))"
            )
            params.extend(spirits)

        flavors = [f.lower() for f in split_csv(args.flavor)]
        if flavors:
            if args.flavor_all:
                for fl in flavors:
                    where.append(
                        "EXISTS (SELECT 1 FROM cocktail_tags t WHERE t.cocktail_id = c.id "
                        "AND t.tag_type = 'flavor' AND t.tag_value LIKE ?)"
                    )
                    params.append(f"%{fl}%")
            else:
                or_parts = []
                for fl in flavors:
                    or_parts.append(
                        "EXISTS (SELECT 1 FROM cocktail_tags t WHERE t.cocktail_id = c.id "
                        "AND t.tag_type = 'flavor' AND t.tag_value LIKE ?)"
                    )
                    params.append(f"%{fl}%")
                where.append("(" + " OR ".join(or_parts) + ")")

        excludes = [normalize_avoid(e) for e in split_csv(args.exclude)]
        if args.late_night and "含咖啡因" not in excludes:
            excludes.append("含咖啡因")
        if args.empty_stomach and "高烈度" not in excludes:
            excludes.append("高烈度")
        if args.safe_default:
            for item in SAFE_DEFAULT_EXCLUDES:
                if item not in excludes:
                    excludes.append(item)

        if excludes:
            for ex in excludes:
                where.append(
                    "NOT EXISTS (SELECT 1 FROM cocktail_tags t WHERE t.cocktail_id = c.id "
                    "AND t.tag_type = 'avoid' AND t.tag_value = ?)"
                )
                params.append(ex.lower())

        abv_tiers = split_csv(args.abv_tier)
        if abv_tiers:
            placeholders = ",".join("?" for _ in abv_tiers)
            where.append(f"c.abv_tier IN ({placeholders})")
            params.extend(abv_tiers)

        home_tiers = split_csv(args.home_tier)
        if home_tiers:
            or_parts = []
            for ht in home_tiers:
                or_parts.append("c.home_tier LIKE ?")
                params.append(f"%{ht}%")
            where.append("(" + " OR ".join(or_parts) + ")")

        boozy_max = args.boozy_max
        sweet_max = args.sweet_max
        if args.empty_stomach:
            boozy_max = 3 if boozy_max is None else min(boozy_max, 3)
        if args.safe_default:
            boozy_max = 3 if boozy_max is None else min(boozy_max, 3)
            sweet_max = 4 if sweet_max is None else min(sweet_max, 4)

        bounds = [
            ("sweet", args.sweet_min, sweet_max),
            ("sour", args.sour_min, args.sour_max),
            ("bitter", args.bitter_min, args.bitter_max),
            ("boozy", args.boozy_min, boozy_max),
            ("crisp", args.crisp_min, args.crisp_max),
        ]
        for dim, lo, hi in bounds:
            if lo is not None:
                where.append(f"c.{dim} >= ?")
                params.append(lo)
            if hi is not None:
                where.append(f"c.{dim} <= ?")
                params.append(hi)

        sql = "SELECT c.* FROM cocktails c"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY c.id ASC"

        rows = conn.execute(sql, params).fetchall()

        have_items = split_csv(args.have)
        scored_rows: list[tuple[tuple, sqlite3.Row, list[str]]] = []
        if have_items:
            for r in rows:
                cnt, matched = score_home_inventory(r, have_items)
                if cnt > 0:
                    scored_rows.append(((-cnt, r["home_tier"] != "便利店/超市可得", r["id"]), r, matched))
            if args.random or args.sort == "random":
                random.shuffle(scored_rows)
            scored_rows.sort(key=lambda x: x[0])
        else:
            q_tokens = [t.strip().lower() for t in re.split(r"[\s,，]+", args.query or "") if t.strip()]
            for r in rows:
                name_pri = 0
                if args.name:
                    target = args.name.strip().lower()
                    if r["name"].lower() == target or r["name_zh"].lower() == target:
                        name_pri = 2
                    elif target in r["name"].lower() or target in r["name_zh"].lower():
                        name_pri = 1
                elif args.family:
                    # Put canonical parent root first, then variants
                    name_pri = 2 if r["parent_id"] == "" else 1

                q_score = 0
                if q_tokens:
                    hi = f"{r['name']} {r['name_zh']} {r['flavor_tags']} {r['mood_and_season']} {r['source']} {r['region']}".lower()
                    q_score = sum(1 for tok in q_tokens if tok in hi)

                if args.sort == "crisp":
                    key = (-name_pri, -r["crisp"], r["id"])
                elif args.sort == "sweet":
                    key = (-name_pri, -r["sweet"], r["id"])
                elif args.sort == "sour":
                    key = (-name_pri, -r["sour"], r["id"])
                elif args.sort == "bitter":
                    key = (-name_pri, -r["bitter"], r["id"])
                elif args.sort == "boozy":
                    key = (-name_pri, -r["boozy"], r["id"])
                elif args.sort == "name":
                    key = (-name_pri, r["name"].lower(), r["id"])
                elif args.sort == "random" or args.random:
                    key = (-name_pri, -q_score, random.random())
                else:
                    auto_bonus = 0
                    if args.crisp_min is not None:
                        auto_bonus += r["crisp"] * 3
                    if args.bitter_min is not None:
                        auto_bonus += r["bitter"] * 3
                    if args.sour_min is not None:
                        auto_bonus += r["sour"] * 3
                    if args.sweet_min is not None:
                        auto_bonus += r["sweet"] * 3
                    if args.boozy_min is not None:
                        auto_bonus += r["boozy"] * 3
                    if args.sweet_max is not None:
                        auto_bonus += (5 - r["sweet"]) * 2
                    if args.bitter_max is not None:
                        auto_bonus += (5 - r["bitter"]) * 2
                    if args.boozy_max is not None:
                        auto_bonus += (5 - r["boozy"])
                    tier_rank = 0 if r["home_tier"] == "便利店/超市可得" else (1 if r["home_tier"] == "基础家吧" else 2)
                    q_rank = {"S": 0, "A": 1, "B": 2, "C": 3}.get(r["quality_tier"], 2)
                    # Slightly prefer curated S/A classics over unverified long-tail on ties
                    is_variant = 1 if (r["parent_id"] and not args.source and not args.source_tier) else 0
                    key = (-name_pri, -q_score, q_rank, -auto_bonus, is_variant, tier_rank, r["id"])

                scored_rows.append((key, r, []))
            scored_rows.sort(key=lambda x: x[0])

        total_matched = len(scored_rows)

        # Lineage family collapse (uses transitive root_map so 2-hop riffs also collapse under root)
        collapsed_rows: list[tuple[sqlite3.Row, list[str], int]] = []
        if args.no_collapse:
            collapsed_rows = [(r, m, 0) for _, r, m in scored_rows]
        else:
            family_counts: dict[str, int] = {}
            for _, r, _ in scored_rows:
                fam = root_map.get(r["id"], r["parent_id"] or r["id"])
                family_counts[fam] = family_counts.get(fam, 0) + 1
            seen_families: set[str] = set()
            for _, r, m in scored_rows:
                fam = root_map.get(r["id"], r["parent_id"] or r["id"])
                if fam in seen_families:
                    continue
                seen_families.add(fam)
                collapsed_rows.append((r, m, max(0, family_counts[fam] - 1)))

        selected = collapsed_rows[: max(1, args.limit)]

        if args.format == "json":
            payload = {
                "total_matched": total_matched,
                "after_family_collapse": len(collapsed_rows),
                "returned": len(selected),
                "results": [
                    {
                        **{k: r[k] for k in r.keys()},
                        "aliases": json.loads(r["aliases"]),
                        "spirit_tags": json.loads(r["spirit_tags"]),
                        "ingredients_list": json.loads(r["ingredients_list"]),
                        "flavor_tags": json.loads(r["flavor_tags"]),
                        "avoid_tags": json.loads(r["avoid_tags"]),
                        "matched_inventory": matched,
                        "folded_variants": folded,
                    }
                    for r, matched, folded in selected
                ],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0

        if not selected:
            print("未命中符合全部筛选条件的酒款。建议放宽 1 项次要限制或尝试调整风味坐标。")
            return 0

        collapse_note = (
            f"（同血统折叠后 {len(collapsed_rows)} 个独立家族）"
            if (not args.no_collapse and len(collapsed_rows) < total_matched) else ""
        )
        print(f"共命中 {total_matched} 款{collapse_note}，展示前 {len(selected)} 款：\n")
        for r, matched, folded in selected:
            if args.format == "brief":
                print(format_brief(r, matched if have_items else None, folded))
            else:
                print(format_full(r, matched if have_items else None, folded))
            print()
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
