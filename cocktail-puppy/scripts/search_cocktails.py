#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cocktail-Puppy 零依赖精准检索引擎（仅使用 Python 标准库）

支持 5,000+ 规模本地 SQLite 酒库的毫秒级多条件检索：
- 按中英文酒名精确/模糊查询（--name）
- 按关键词综合检索（-q / --query）
- 五维风味坐标区间筛选（甜/酸/苦/烈/清爽 0-5）
- 避雷标签一票否决（--exclude）+ 护栏预设（--late-night / --empty-stomach / --safe-default）
- 无酒精/含酒精/热饮/冷饮/基酒/风味标签/居家门槛/来源筛选
- 家庭酒柜库存反查（--have 威士忌,柠檬,蜂蜜）
- 酒库统计总览（--stats）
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

    print(f"=== Cocktail-Puppy 酒库统计 ===")
    print(f"总计：{total} 款（含酒精 {total - mocktails} 款｜无酒精 Mocktail {mocktails} 款｜暖饮热调 {warm} 款）")
    print("\n按分类分布：")
    for cat, cnt in conn.execute(
        "SELECT category, COUNT(*) AS c FROM cocktails GROUP BY category ORDER BY c DESC, category ASC"
    ):
        print(f"  - {cat}: {cnt} 款")

    print("\n按来源层级分布：")
    for tier, cnt in conn.execute(
        "SELECT source_tier, COUNT(*) AS c FROM cocktails GROUP BY source_tier ORDER BY c DESC"
    ):
        print(f"  - {tier}: {cnt} 款")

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


def format_brief(row: sqlite3.Row, matched_inv: list[str] | None = None) -> str:
    title = f"{row['name']}（{row['name_zh']}）" if row["name_zh"] else row["name"]
    flavors = " ".join(f"#{t}" for t in json.loads(row["flavor_tags"]))
    avoid = row["avoid_note"] or "无明显雷区"
    inv_line = f"\n  命中库存：{', '.join(matched_inv)}" if matched_inv else ""
    return (
        f"- [{row['id']}] {title}｜{row['category']}｜{row['abv_tier']}｜{row['home_tier']}\n"
        f"  五维：甜{row['sweet']} 酸{row['sour']} 苦{row['bitter']} 烈{row['boozy']} 清爽{row['crisp']}｜"
        f"风味：{flavors}｜避雷：{avoid}\n"
        f"  情绪/时令：{row['mood_and_season']}{inv_line}"
    )


def format_full(row: sqlite3.Row, matched_inv: list[str] | None = None) -> str:
    title = f"{row['name']}（{row['name_zh']}）" if row["name_zh"] else row["name"]
    flavors = " ".join(f"`#{t}`" for t in json.loads(row["flavor_tags"]))
    avoid = row["avoid_note"] or "无明显雷区"
    lines = [
        f"### {title}",
        f"* **ID / 分类**：`{row['id']}`｜{row['category']}｜来源：{row['source'] or row['source_tier']}",
        f"* **基底**：{row['base_spirit']}",
        f"* **五维坐标**：甜 {row['sweet']}/5｜酸 {row['sour']}/5｜苦 {row['bitter']}/5｜烈 {row['boozy']}/5｜清爽 {row['crisp']}/5",
        f"* **风味标签**：{flavors}",
        f"* **避雷标签**：{avoid}",
        f"* **酒精度与门槛**：{row['abv_and_tier_text'] or (row['abv_tier'] + '｜' + row['home_tier'])}",
        f"* **标准配比**：{row['ingredients_text']}",
        f"* **手法与杯具**：{row['method_and_glass']}",
        f"* **情绪与时令**：{row['mood_and_season']}",
        f"* **入口画面感**：{row['tasting_imagery']}",
        f"* **一句话故事**：{row['story']}",
    ]
    if row["mocktail_sub"]:
        lines.append(f"* **Mocktail 替补**：{row['mocktail_sub']}")
    if matched_inv:
        lines.append(f"* **命中已有材料（{len(matched_inv)}项）**：{', '.join(matched_inv)}")
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Cocktail-Puppy 精准酒库检索工具")
    p.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite 数据库路径")
    p.add_argument("--stats", action="store_true", help="输出酒库统计概览")
    p.add_argument("--name", type=str, help="按酒名（中文或英文）查找")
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
    p.add_argument("--abv-tier", action="append", help="酒精度档位筛选（零酒精/低/中低/中/中高/高/极高）")
    p.add_argument("--home-tier", action="append", help="居家门槛筛选（便利店/基础家吧/专业酒吧）")
    p.add_argument("--source", type=str, help="来源/大赛/酒吧名关键字筛选（如 IBA / World Class）")
    p.add_argument("--have", action="append", help="按家里已有材料反查（逗号分隔，如 威士忌,柠檬,蜂蜜）")

    # 5D coordinates
    for dim, label in [("sweet", "甜"), ("sour", "酸"), ("bitter", "苦"), ("boozy", "烈"), ("crisp", "清爽")]:
        p.add_argument(f"--{dim}-min", type=int, help=f"{label}度下限 (0-5)")
        p.add_argument(f"--{dim}-max", type=int, help=f"{label}度上限 (0-5)")

    # Built-in guardrail presets
    p.add_argument("--late-night", action="store_true", help="深夜护栏：自动排除 #含咖啡因")
    p.add_argument("--empty-stomach", action="store_true", help="空腹护栏：自动排除 #高烈度 且 烈<=3")
    p.add_argument("--safe-default", action="store_true", help="0信息安全牌滤网：排除高争议雷区且 烈<=3, 甜<=4")

    p.add_argument("--sort", choices=["auto", "crisp", "sweet", "sour", "bitter", "boozy", "name", "random"], default="auto", help="排序方式（默认 auto 按条件相关性）")
    p.add_argument("--random", action="store_true", help="在同等匹配度下随机打散排序")
    p.add_argument("--limit", type=int, default=5, help="返回条数上限（默认 5）")
    p.add_argument("--format", choices=["full", "brief", "json"], default="full", help="输出格式（默认 full）")
    return p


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

        if args.query:
            tokens = [t.strip() for t in re.split(r"[\s,，]+", args.query) if t.strip()]
            for tok in tokens:
                kw = f"%{tok}%"
                where.append(
                    "(c.name LIKE ? OR c.name_zh LIKE ? OR c.aliases LIKE ? OR c.category LIKE ? "
                    "OR c.base_spirit LIKE ? OR c.ingredients_text LIKE ? OR c.flavor_tags LIKE ? "
                    "OR c.mood_and_season LIKE ? OR c.tasting_imagery LIKE ? OR c.story LIKE ? OR c.source LIKE ?)"
                )
                params.extend([kw] * 11)

        if args.category:
            where.append("c.category LIKE ?")
            params.append(f"%{args.category.strip()}%")

        if args.source:
            kw = f"%{args.source.strip()}%"
            where.append("(c.source LIKE ? OR c.source_tier LIKE ?)")
            params.extend([kw, kw])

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

        # Combine explicit excludes with guardrail presets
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

        # 5D coordinate bounds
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

                q_score = 0
                if q_tokens:
                    hi = f"{r['name']} {r['name_zh']} {r['flavor_tags']} {r['mood_and_season']}".lower()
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
                    # Auto relevance: reward explicitly requested high-priority flavor axes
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
                    key = (-name_pri, -q_score, -auto_bonus, tier_rank, r["id"])

                scored_rows.append((key, r, []))
            scored_rows.sort(key=lambda x: x[0])

        total_matched = len(scored_rows)
        selected = scored_rows[: max(1, args.limit)]

        if args.format == "json":
            payload = {
                "total_matched": total_matched,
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
                    }
                    for _, r, matched in selected
                ],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0

        if not selected:
            print("未命中符合全部筛选条件的酒款。建议放宽 1 项次要限制或尝试调整风味坐标。")
            return 0

        print(f"共命中 {total_matched} 款，展示前 {len(selected)} 款：\n")
        for _, r, matched in selected:
            if args.format == "brief":
                print(format_brief(r, matched if have_items else None))
            else:
                print(format_full(r, matched if have_items else None))
            print()
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
