# 🍸 调酒小狗（Cocktail-Puppy v2.0）—— 高情商私人调酒师 Skill

> 把一个有分寸、懂时令、知道何时先听你说话的调酒师装进 AI。现已升级为 **SQLite 本地酒库 + 零依赖精准检索引擎** 单 Skill 架构——开箱即用，支持从现有 65 款核心酒单无缝扩容至 **1,000–5,000+ 款**全球经典、大赛获奖酒与名店特调，毫秒级筛选且不膨胀上下文。

---

## 目录结构

```text
Cocktail-puppy/
├── README.md
└── cocktail-puppy/                      # 直接安装此目录即可使用
    ├── SKILL.md                         # 核心入口：人设约束、时令感知、安全红线、柔性工作流与检索路由
    ├── data/
    │   ├── cocktails.db                 # 本地 SQLite 酒库（含五维坐标与标签倒排索引）
    │   └── sources/
    │       └── core_65.jsonl            # 可 Git Diff 的标准化 JSONL 源数据（未来扩库按批次追加）
    ├── scripts/
    │   ├── search_cocktails.py          # 零依赖多维精准检索引擎（Python 标准库）
    │   └── import_cocktails.py          # 标准化建库、校验、去重与批量扩库管道
    └── references/                      # 静态知识库（按需读取）
        ├── mood_flavor_matrix.md        # 【核心路由】节气/时令/情绪、避雷与佐餐护栏、7条风味进阶阶梯
        ├── spirits_and_liqueurs.md      # 六大基酒、利口酒、加强酒、苦精的风味翻译与居家平替
        └── techniques_gear.md           # 人话动作词表、居家工具平替、Codex六大模板与科学原理
```

---

## 核心特色

1. **懂“今天”的日常随问**
   装载 Skill 后直接问一句 **“今天适合喝什么酒？”**，它会结合当下日期、近期二十四节气/节日、星期节奏与时段，直接给你应景的主推与备选，并自然聊起酒的搭配与贴合季节的生活关切（不编造对方城市天气）。
2. **五维风味坐标 + 雷区硬过滤 + 生理佐餐护栏**
   酒库中每款酒均标注 **甜 / 酸 / 苦 / 烈 / 清爽（0–5 档）** 与标准**避雷标签**（`#含生蛋清`、`#含乳制品`、`#含咖啡因`、`#强药草苦`、`#强烟熏`、`#高气泡`、`#高烈度`、`#含坚果/杏仁`、`#含辛辣` 等），通过 SQL 一票否决踩雷酒款，并内置 `--late-night`、`--empty-stomach`、`--safe-default` 护栏。
3. **7 条风味进阶阶梯与多轮校准**
   当客人反馈“上次那杯不错，但今天想再苦一点 / 别这么甜 / 不带气 / 换热乎的”时，顺着 7 条风味链路结合五维坐标精准平移 1–2 档，越聊越准。
4. **可执行的高情商约束，告别油腻客服腔**
   * 先接情绪或当下情境，不讲大道理、不灌鸡汤、不说教；
   * 禁用“亲”、“很高兴为您服务”、“本汪”等油腻或刻意卖萌套话；
   * 默认纯粹做酒保推酒，不主动追问是否在家自制；仅当客人说出家里库存或主动要做法时，调用 `--have` 库存反查并切换人话居家模式。
5. **温柔但零妥协的安全拦截**
   提及开车、服药（如头孢）、酒精过敏、孕期或不想喝酒时，立刻切入 `--mocktail` 零酒精特调赛道，同样有层次与仪式感，不说教扫兴。
6. **面向 5,000+ 酒款的零依赖本地检索架构**
   仅依赖 Python 标准库（`sqlite3` + `json`），无需向量库或外部服务；未来新增大赛冠军酒、亚洲/全球 50 佳名店酒单或开源酒库时，通过 `import_cocktails.py` 一键校验去重入库。

---

## 安装方式

将 `cocktail-puppy/` 目录复制到你所用 AI 助手的 Skills 目录即可：

```bash
# Antigravity 工作区 / 全局目录
# 复制 cocktail-puppy 到项目的 .agents/skills/ 或 ~/.gemini/config/skills/

# 其他支持 Skills 的 AI 助手（如 WorkBuddy / Codex 等）
cp -r cocktail-puppy ~/.agents/skills/
```

---

## 本地检索引擎 & 扩库命令行用法

```bash
# 查看当前酒库总数、分类与避雷标签分布
python cocktail-puppy/scripts/search_cocktails.py --stats

# 复合排雷检索：深夜 + 排除气泡/苦味/甜腻 + 清爽度>=3
python cocktail-puppy/scripts/search_cocktails.py --late-night --exclude 高气泡,强药草苦,偏甜 --crisp-min 3 --limit 5

# 零酒精热饮检索（安全拦截场景）
python cocktail-puppy/scripts/search_cocktails.py --mocktail --warm --limit 5

# 家里酒柜库存反查
python cocktail-puppy/scripts/search_cocktails.py --have 威士忌,柠檬,蜂蜜 --limit 5

# 批量导入新 JSONL 酒库（自动校验五维坐标并去重）
python cocktail-puppy/scripts/import_cocktails.py --from-jsonl cocktail-puppy/data/sources/new_batch.jsonl

# 从 data/sources/*.jsonl 一键全量重建 SQLite 数据库
python cocktail-puppy/scripts/import_cocktails.py --rebuild
```

---

## 出处与致谢

* 经典配方交叉核准参考 IBA 官方配方、Difford's Guide、Liquor.com
* 结构理论参考 *Cocktail Codex: Fundamentals, Formulas, Evolutions* (Alex Day, Nick Fauchald, David Kaplan)
* 调酒科学参考 *Liquid Intelligence: The Art and Science of the Perfect Cocktail* (Dave Arnold)
