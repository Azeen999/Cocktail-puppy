# 🍸 调酒小狗 —— AI 鸡尾酒技能包

让 AI 助手变成一个在吧台站了二十年的调酒师。分析对话情绪，推荐真实存在的酒，拆解每一杯鸡尾酒背后的结构原理，解释摇和搅的科学——三层知识体系，按需加载。

## 架构总览

```
┌──────────────────────────────────────┐
│          bartender (调酒师)            │  ← 面客层
│  情绪分析 + 推荐 + 配方 + 讲故事         │     50款IBA经典配方库
│        真实存在，每样配料说人话          │     WebSearch/Fetch 验证
├──────────────────────────────────────┤
│         cocktail-codex               │  ← 理论层
│  6大根模板 · Core-Balance-Seasoning   │     全书结构化笔记
│  任何鸡尾酒的DNA都可以拆到这三层        │     6章节 + 模式 + 速查表
├──────────────────────────────────────┤
│       liquid-intelligence            │  ← 科学层
│  基本定律 · 冰学 · 碳酸化 · 澄清       │     全书结构化笔记
│  奶洗/脂肪洗 · 硝基捣碎 · 微积分        │     4章节 + 模式 + 术语表
└──────────────────────────────────────┘
```

### 为什么分三层？

| 用户问 | 哪个 skill 回答 | 为什么它最合适 |
|--------|---------------|--------------|
| "今晚喝什么" | bartender | 需要情绪直觉 + 配方 + 人话 |
| "Old Fashioned 为什么是鸡尾酒的根" | cocktail-codex | 需要结构框架 + 模板理论 |
| "摇和搅到底差在哪，科学上" | liquid-intelligence | 需要稀释数学 + 表面积/体积比 |
| "怎么在家做出透明冰" | liquid-intelligence | 定向冷冻原理 |
| "这杯酒的配料是什么" | bartender | 配方库 + WebSearch |
| "我想自己设计一杯鸡尾酒" | cocktail-codex → bartender | 先用理论搭骨架，再查配方验证 |

**分层不合并**——三本书（IBA配方集 / Cocktail Codex / Liquid Intelligence）视角完全不同，合在一起模糊边界，分开各司其职。

---

## 安装

将三个目录复制到所用 AI 助手的 skills 目录：

```bash
# macOS / Linux
cp -r bartender cocktail-codex liquid-intelligence ~/.agents/skills/

# Windows (PowerShell)
Copy-Item -Recurse bartender, cocktail-codex, liquid-intelligence "$env:USERPROFILE\.agents\skills\"
```

安装后在 AI 助手中直接用自然语言触发：

- `"调一杯酒"` `"推荐一杯酒"` `"bartender"` `"今晚喝什么"` → 触发 bartender
- `"拆解一下 Negroni 的结构"` `"Old Fashioned 模板"` → 触发 cocktail-codex
- `"为什么摇的比搅的更稀"` `"奶洗是什么原理"` → 触发 liquid-intelligence

---

## 一、bartender —— 调酒师

**角色**：站在吧台后面、看过无数人的调酒师人格。

**工作方式**：
1. 扫描对话，凭直觉抓住情绪在哪儿、发生了什么、什么时刻
2. 快速判断这个人现在最需要什么感觉——释放？庆祝？温暖？提神？安静？
3. 从知识库推荐一杯真实存在的酒，说不清配料的不推

**内容**：
| 文件 | 内容 |
|------|------|
| `SKILL.md` | 调酒师人格设定、推荐流程、输出格式规范、规矩 |
| `references/cocktails.md` | 50款经典配方库，按基酒分8类，每款含配方/故事/品鉴词 |

**配方来源**：IBA 官方 / Difford's Guide / Liquor.com 交叉验证。不局限于本地库，可用 WebSearch 找任何真实存在的酒。

**输出风格**：干练，走心，不废话。像酒保把酒推到你面前，靠在吧台上聊这杯酒。

---

## 二、cocktail-codex —— 鸡尾酒结构理论

**来源**：*Cocktail Codex: Fundamentals, Formulas, Evolutions* (Alex Day, Nick Fauchald, David Kaplan — Death & Co 团队)

**核心框架**：

### Core-Balance-Seasoning（核心-平衡-调味）
所有鸡尾酒都能通过三个功能组件理解——也是发明新酒的方法：
- **Core（核心）**：主要风味，一人或多人
- **Balance（平衡）**：甜或酸，让核心变得可饮
- **Seasoning（调味）**：苦精、装饰、少量利口酒——补充或对比，增加层次

### 六大根模板

| # | 模板 | 一句话 | 核心 | 平衡 | 调味 |
|---|------|--------|------|------|------|
| 1 | **Old-Fashioned** 独奏者 | 烈酒驱动，极简即精准 | 烈酒 | 少许糖 | 苦精+装饰 |
| 2 | **Martini** 二重奏 | 烈酒+加香葡萄酒的二重唱 | 烈酒+味美思 | 味美思比例 | 装饰 |
| 3 | **Daiquiri** 三重奏 | 烈酒+柑橘+甜味剂 | 烈酒 | 柑橘+糖 | (柑橘精油) |
| 4 | **Sidecar** 双责利口酒 | 利口酒既平衡又调味 | 烈酒+利口酒 | 利口酒+柑橘 | 利口酒也调味 |
| 5 | **Whisky Highball** 最大灵活性 | 烈酒+无酒精 mixer | 烈酒 | mixer | 烈酒也调味 |
| 6 | **Flip** 最丰富 | 烈酒+蛋/奶/浓郁成分 | 烈酒/加烈酒 | 蛋/奶 | 现磨肉豆蔻 |

**内容**：
| 文件 | 内容 |
|------|------|
| `SKILL.md` | 完整框架概览、六大模板摘要、章节索引、主题索引 |
| `chapters/ch00-introduction.md` | 引言：Core-Balance-Seasoning 详解 |
| `chapters/ch01-old-fashioned.md` | 独奏者模型、mashbill 匹配、克制原则 |
| `chapters/ch02-martini.md` | 二重奏模型、烈酒-味美思比例 |
| `chapters/ch03-daiquiri.md` | 三重奏模型、基础酸酒公式 2:¾:¾、柑橘应变 |
| `chapters/ch04-sidecar.md` | 双责利口酒、daisy vs sour、酒精度问题 |
| `chapters/ch05-whisky-highball.md` | 分裂核心架构、柑橘阈值、craft→art 进阶 |
| `chapters/ch06-flip.md` | 酒体匹配规则、雪莉酒复兴 |
| `glossary.md` | 52 个术语定义 |
| `patterns.md` | 12 种设计模式/技法 |
| `cheatsheet.md` | 速查：决策树、配比表、基酒选择启发式、调校指南 |

---

## 三、liquid-intelligence —— 鸡尾酒科学与现代技法

**来源**：*Liquid Intelligence: The Art and Science of the Perfect Cocktail* (Dave Arnold)

**核心框架**：

### 基本定律
> 给定初始温度、ABV、糖、酸，每杯摇或搅到相同温度的鸡尾酒，稀释度和 ABV 完全相同。温度和稀释被锁定——想让酒更冷，它就必然更稀。打破这个锁的唯一方式：改原料初始温度、冰液比、或冰温。

### 关键概念速查

| 概念 | 一句话 |
|------|--------|
| **表面积/体积比** | 冰块大三倍→表面积9×体积27×。支配一切：融化速度、摇vs搅、搅拌机为何稀释最多 |
| **摇 vs 搅** | 摇=充气+快速冷却+更多稀释+微冰片→轻盈质感。搅=丝滑粘稠+更少稀释 |
| **透明冰** | 定向慢冻（上→下），晶体长到足够大，杂质被往下推 |
| **碳酸化 3C** | Cold, Clean, Closed |
| **澄清决策树** | 琼脂凝胶(最清但慢) → 离心机(快，很好) → 明胶(中) → 咖啡滤纸(最慢) → Pectinex(酶) |
| **奶洗** | 烈酒倒入牛奶(绝不能反过来)→凝乳捕获单宁，乳清蛋白贡献泡沫 |
| **硝基捣碎** | iSi + N₂O 加压草本→释压时气体从内部撕裂细胞壁，零氧化褐变 |
| **快速浸泡** | iSi + N₂O → 几分钟替代几天传统浸泡 |
| **鸡尾酒微积分** | ABV/糖/酸的数学模型。每类饮品有固定稀释比：搅~25%，摇~30-35%，打~40%+ |
| **盐** | 2滴20%盐水放大所有风味而不显咸——Arnold 最常用的"秘密武器" |

**内容**：
| 文件 | 内容 |
|------|------|
| `SKILL.md` | 完整框架概览、14章章节索引、主题索引 |
| `chapters/ch04-ice-fundamental-law.md` | 冰与基本定律 |
| `chapters/ch12-washing.md` | 奶洗、蛋洗、脂肪洗 |
| `glossary.md` | 30 个术语定义 |
| `patterns.md` | 8 种技法详解（透明冰、奶洗、琼脂澄清、快速浸泡、硝基捣碎、脂肪洗、盐原则、微积分） |

---

## 文件树

```
cocktail-skills/
├── README.md
├── bartender/
│   ├── SKILL.md
│   └── references/
│       └── cocktails.md              # 50款经典配方
├── cocktail-codex/
│   ├── SKILL.md                      # 框架总览 + 索引
│   ├── chapters/
│   │   ├── ch00-introduction.md      # 核心-平衡-调味
│   │   ├── ch01-old-fashioned.md     # 独奏者
│   │   ├── ch02-martini.md           # 二重奏
│   │   ├── ch03-daiquiri.md          # 三重奏
│   │   ├── ch04-sidecar.md           # 双责利口酒
│   │   ├── ch05-whisky-highball.md   # 最长灵活性
│   │   └── ch06-flip.md             # 最丰富
│   ├── glossary.md                   # 52个术语
│   ├── patterns.md                   # 12种设计模式
│   └── cheatsheet.md                 # 速查表
└── liquid-intelligence/
    ├── SKILL.md                      # 框架总览 + 索引
    ├── chapters/
    │   ├── ch04-ice-fundamental-law.md  # 冰与基本定律
    │   └── ch12-washing.md           # 奶洗、蛋洗、脂肪洗
    ├── glossary.md                   # 30个术语
    └── patterns.md                   # 8种技法详解
```

## 设计原则

### 按需加载，不塞上下文
每个 skill 的 SKILL.md 是入口，包含框架概览和索引。详细章节文件按需 Read，不会一次性把所有内容塞进上下文窗口。三个 skill 约 4 万行——但每次对话只加载相关的几百行。

### 纯静态 Markdown，零依赖
没有向量数据库、没有 embedding、没有外部 RAG 服务。就是结构化好的 Markdown 文件 + Agent 按文件名/索引路由读取。三个 skill 的规模，这是最优解。

### 各层独立，互不阻塞
bartender 有自己的 50 款本地配方库 + WebSearch，网络断了也能推酒。理论层和科学层不依赖 bartender，可以独立回答结构/科学问题。

### 知识库扩容路径
当 skill 数量从 3 个增长到 10-20+ 时，当前的文件名+grep 路由会吃力。预留的扩展路径：
1. 把 `search_cocktail_knowledge` MCP 工具泛化成 `search_knowledge_base`
2. 底层接本地向量库（Chroma/LanceDB），所有 skill 切片建索引
3. Agent 遇到问题时先语义搜索→精准命中章节→再 Read

## 出处与致谢

- **bartender** 配方参考 IBA 官方配方、Difford's Guide、Liquor.com
- **cocktail-codex** 知识体系来自 *Cocktail Codex: Fundamentals, Formulas, Evolutions* by Alex Day, Nick Fauchald, and David Kaplan (Proprietors LLC / Death & Co)
- **liquid-intelligence** 知识体系来自 *Liquid Intelligence: The Art and Science of the Perfect Cocktail* by Dave Arnold

这些 skill 是学习笔记性质的结构化整理，用于辅助理解鸡尾酒制作。如需深入学习，强烈建议购买原著。

## License

本仓库中的 skill 结构和原创内容以 MIT License 发布。

鸡尾酒配方本身不受版权保护（美国版权局明确将配方列为不受版权保护的功能性内容）。书籍知识的总结和转述属于合理使用范畴的教育性参考。所有商标和书名归各自权利人所有。
