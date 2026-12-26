# 情绪、时令与风味路由矩阵（Mood & Seasonal Flavor Matrix）

> 本文件是 `cocktail-puppy` 推酒的第一检索入口。先按“今日时间线索”或“客人情绪状态”锁定风味方向、护栏与阶梯，再通过 [search_cocktails.py](../scripts/search_cocktails.py) 查询 `data/cocktails.db` 获取具体配方、五维坐标与风味细节。

---

## 一、时令、节气与日期场景矩阵（解答“今天适合喝什么酒？”）

当客人未明说心情、直接问“今天适合喝什么”时，结合**当前日期、节气、节日、星期与时段**检索下表：

| 时间 / 节气 / 场景 | 气候与身体需求 | 推荐风味方向 | 建议酒精度 | 优先匹配酒款（主推 + 备选） | 对应无酒精 Mocktail |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **冬季 / 立冬(11/7前后)·小雪·大雪·冬至(12/21前后)·小寒·大寒(1月)** | 寒冷、昼短夜长、渴望手里捧一杯热乎的 | `#温热香料` `#果香红酒` `#蜂蜜姜暖` | 低–中 | **Mulled Wine（热红酒）** / **Hot Toddy（热托迪）** | **Spiced Apple Cider（热香料苹果饮）** / **Hot Honey Ginger Lemon** |
| **冬夜咖啡续命 / 雪夜微醺** | 室外冷、需要暖胃又带点提神或奶香包裹 | `#咖啡奶香` `#温热顺滑` | 中 | **Irish Coffee（爱尔兰咖啡）** / **White Russian（白俄罗斯）** | **Hot Honey Ginger Lemon**（热饮）/ **Espresso Tonic**（常温提神） |
| **春季 / 立春(2/4前后)·雨水·春分(3/20前后)·谷雨(4/20前后)** | 微凉回暖、草木萌发、适合轻盈花香 | `#花香果甜` `#植物草本` `#微气泡` | 低–中 | **Hugo Spritz（雨果气泡）** / **Bee's Knees（蜂之膝）** | **Cucumber Basil Fizz（黄瓜罗勒气泡）** |
| **清明（4/4–6前后）/ 春雨绵绵微凉** | 空气潮湿、氛围偏静谧或带一点思念 | `#草本顺滑` `#威士忌暖感` `#坚果低度` | 低–中高 | **Bamboo（竹子）** / **Penicillin（盘尼西林）** | **Hot Honey Ginger Lemon** |
| **初夏 / 立夏(5/5前后)·小满·芒种(6/5前后)·梅雨季** | 开始升温或闷热潮湿，需要果酸与气泡醒神 | `#柑橘清爽` `#气泡解渴` `#微苦开胃` | 低–中低 | **Gin & Tonic（金汤力）** / **Aperol Spritz（阿佩罗橙光）** | **Cucumber Basil Fizz** / **Bitter Citrus Tonic Spritz** |
| **盛夏 / 夏至(6/21前后)·小暑·大暑(7/22前后)·三伏天** | 酷热、急需极寒碎冰感与大量水分感 | `#极寒薄荷` `#西柚气泡` `#热带酸甜` | 低–中 | **Mojito（莫吉托）** / **Paloma（帕洛玛）** / **Mint Julep（薄荷朱利普）** | **Virgin Mojito（无酒精莫吉托）** |
| **初秋 / 立秋(8/7前后)·处暑·白露(9/7前后)** | 暑热渐退、早晚微凉、适合果香过渡 | `#苹果梨香` `#柔和酸甜` `#白桃果味` | 低–中 | **Jack Rose（杰克玫瑰）** / **Sangria（桑格利亚水果红酒）** | **Spiced Apple Cider**（微温或常温）/ **Shirley Temple** |
| **深秋 / 秋分(9/22前后)·寒露·霜降(10/23前后)** | 秋高气爽或寒意初显、适合琥珀色与木质风味 | `#焦糖蜂蜜` `#橡木微苦` `#姜辣回暖` | 中–高 | **Gold Rush（淘金热）** / **Boulevardier（花花公子）** | **Spiced Apple Cider** / **Bitter Citrus Tonic Spritz** |
| **情人节 / 七夕 / 纪念日** | 浪漫、约会仪式感、颜值高且不过分劝醉 | `#花香果味` `#粉红泡沫` `#绵密丝滑` | 中 | **Clover Club（三叶草俱乐部）** / **Aviation（飞行者）** / **Bellini（贝里尼）** | **Shirley Temple（秀兰·邓波儿）** |
| **中秋 / 春节 / 朋友聚会大桌** | 热闹团圆、老少皆宜、容易分享或长饮 | `#果香易饮` `#低度气泡` `#开胃微甜` | 低–中低 | **Sangria（桑格利亚）** / **French 75（法兰西75）** / **Aperol Spritz** | **Spiced Apple Cider** / **Virgin Mojito** |
| **圣诞 / 跨年夜** | 节日仪式感、冬夜聚会、有香气也有欢呼感 | `#热红酒香料` `#香槟气泡` `#派对感` | 低–中 | **Mulled Wine（热红酒）** / **French 75（法兰西75）** / **Pornstar Martini** | **Spiced Apple Cider** / **Shirley Temple** |
| **周一 / 周三“小周末”打气** | 不想太醉影响次日工作，只想要轻微松一口气 | `#低度清爽` `#高气泡` `#轻负担` | 低–中低 | **Whisky Highball（威士忌嗨棒）** / **Tom Collins（汤姆柯林斯）** | **Cucumber Basil Fizz** / **Espresso Tonic** |
| **周五下班晚 / 周六放纵** | 彻底放下工作压力，想要释放或进入微醺状态 | `#酸甜爽快` `#姜辣冲劲` `#微醺满足` | 中–中高 | **Moscow Mule（莫斯科骡子）** / **Whiskey Sour（威士忌酸）** / **Margarita** | **Virgin Mojito** / **Bitter Citrus Tonic Spritz** |
| **周日晚收心 / 深夜独酌** | 房间安静下来，需要陪自己慢慢整理思绪 | `#木质沉稳` `#微苦回甘` `#慢品短饮` | 中–高 | **Old Fashioned（古典鸡尾酒）** / **Negroni（内格罗尼）** / **Bamboo** | **Bitter Citrus Tonic Spritz** / **Hot Honey Ginger Lemon** |
| **上午 / 早午餐（Brunch）** | 刚醒不久、搭配吃食、或者轻微宿醉回血 | `#果香气泡` `#咸鲜醒胃` | 低–中低 | **Bellini（贝里尼）** / **Bloody Mary（血腥玛丽）** | **Virgin Mary（无酒精血腥玛丽）** |

---

## 二、情绪与心理需求矩阵

当客人流露出明确的情绪或心理诉求时，按此表做情绪翻译：

| 客人情绪 / 状态 | 背后真实心理需求 | 应避开的坑 | 推荐风味与酒款（主推 + 备选） | 对应无酒精 Mocktail |
| :--- | :--- | :--- | :--- | :--- |
| **加班疲惫 / 电量耗尽** | 想要轻松、不费脑子、一口喝下去能立刻放松 | 别推配料太复杂或酒精度过冲需要费神品的酒 | **Whisky Highball** / **Gin & Tonic**（极简爽口）；若天冷选 **Hot Toddy** | **Virgin Mojito** / **Hot Honey Ginger Lemon** |
| **烦躁 / 委屈 / 压力爆棚** | 需要一个有冲击力的味觉出口把闷气冲散 | 别推甜腻发齁、软绵绵的奶油饮品 | **Dark 'n Stormy（黑暗风暴）** / **Moscow Mule（莫斯科骡子）**（姜辣穿透感）或 **Margarita** | **Virgin Mojito（多加青柠与姜汁汽水）** |
| **低落 / 失落 / 想自己待着** | 需要温暖包裹、被安静陪着，不刺鼻不张扬 | 严禁毒舌调侃；避开尖锐酸涩或派对感过强的酒 | **Penicillin（盘尼西林）**（泥煤烟熏+蜂蜜姜暖）/ **Gold Rush** / 冬季选 **Mulled Wine** | **Hot Honey Ginger Lemon** / **Spiced Apple Cider** |
| **想彻底安静 / 沉思 / 文艺微醺** | 味觉上有层次、值得小口慢抿、不喧宾夺主 | 避开加满气泡喧闹的大杯长饮 | **Negroni（内格罗尼）** / **Old Fashioned** / **Boulevardier** | **Bitter Citrus Tonic Spritz（微苦柑橘汤力）** |
| **开心 / 升职 / 好消息庆祝** | 想要冒泡的雀跃感、亮眼的仪式感、分享喜悦 | 别给苦大仇深的老派纯烈酒 | **French 75（法兰西75）** / **Pornstar Martini（艳星马天尼）** / **Aperol Spritz** | **Shirley Temple** / **Cucumber Basil Fizz** |
| **熬夜赶工 / 深夜需要清醒一点** | 要咖啡因或强刺激唤醒感官，又带点微醺支撑 | 避开奶香太厚重让人犯困的酒 | **Espresso Martini（浓缩咖啡马天尼）** / **Paper Plane（纸飞机）** | **Espresso Tonic（浓缩咖啡汤力）** |
| **想喝甜的、讨好自己、不爱酒味冲** | 要果香、奶香、蜂蜜或坚果甜感来兜底情绪 | 避开干马天尼、萨兹拉克等纯烈酒硬菜 | **Amaretto Sour（杏仁酸）** / **Piña Colada** / **White Russian** / **Bee's Knees** | **Shirley Temple** / **Spiced Apple Cider** |
| **想尝鲜 / 酒友猎奇 / 找点特别的** | 厌倦常规酸甜，想喝出调酒师结构巧思或烟熏草药 | 别给金汤力、莫吉托这种太普通的日常款 | **Last Word（遗言）** / **Naked and Famous（赤裸与名流）** / **Jungle Bird（丛林鸟）** | **Bitter Citrus Tonic Spritz** |

---

## 三、交叉速查：风味标签 × 酒精度 × 居家备料门槛

> 推酒前瞄一眼居家门槛：如果客人在家现调且没有小众利口酒，**优先推`便利店/超市可得`或`基础家吧`酒款**，避免一上来推荐需要绿查特酒、苦艾酒或法勒南糖浆的酒吧向配方。

### 3.1 按酒精度分档
* **零酒精（0% ABV）**：`Virgin Mojito`、`Spiced Apple Cider`、`Hot Honey Ginger Lemon`、`Bitter Citrus Tonic Spritz`、`Cucumber Basil Fizz`、`Espresso Tonic`、`Shirley Temple`、`Virgin Mary`
* **低度微醺（约 4%–10% ABV）**：`Mulled Wine`（慢煮略降）、`Sangria`、`Aperol Spritz`、`Hugo Spritz`、`Campari Spritz`、`Bellini`、`Americano`、`Sherry Cobbler`、`Bamboo`
* **中度畅饮（约 11%–18% ABV）**：`Gin & Tonic`、`Whisky Highball`、`Hot Toddy`、`Irish Coffee`、`Tom Collins`、`Mojito`、`Dark 'n Stormy`、`Moscow Mule`、`Paloma`、`Bloody Mary`、`Piña Colada`、`Whiskey Sour`、`Daiquiri`、`Gimlet`、`Amaretto Sour`、`French 75`、`Aviation`、`Clover Club`、`Bee's Knees`、`Jack Rose`、`White Russian`、`Cosmopolitan`、`Jungle Bird`、`Saturn`、`El Diablo`
* **偏烈慢品（约 20%+ ABV）**：`Old Fashioned`、`Manhattan`、`Negroni`、`Boulevardier`、`Dry Martini`、`Sazerac`、`Vieux Carré`、`Mezcal Negroni`、`Penicillin`、`Last Word`、`Paper Plane`、`Naked and Famous`、`Gold Rush`、`Margarita`、`Tommy's Margarita`、`Sidecar`、`Brandy Crusta`、`Hemingway Daiquiri`、`Espresso Martini`、`Pornstar Martini`、`Mai Tai`、`Zombie`

### 3.2 按风味标签快速检索
* `#温热香料`：Mulled Wine, Hot Toddy, Irish Coffee, Spiced Apple Cider, Hot Honey Ginger Lemon
* `#柑橘清爽`：Gin & Tonic, Gimlet, Daiquiri, Tom Collins, Paloma, Hemingway Daiquiri, Cucumber Basil Fizz
* `#气泡解渴`：Whisky Highball, Aperol Spritz, Hugo Spritz, French 75, Mojito, Paloma, Virgin Mojito, Espresso Tonic
* `#微苦回甘`：Negroni, Boulevardier, Americano, Campari Spritz, Mezcal Negroni, Jungle Bird, Bitter Citrus Tonic Spritz
* `#花香果甜`：Hugo Spritz, Bellini, Aviation, Clover Club, Cosmopolitan, Pornstar Martini, Sangria, Shirley Temple
* `#蜂蜜圆润`：Bee's Knees, Gold Rush, Penicillin, Hot Toddy, Hot Honey Ginger Lemon
* `#辛辣姜香`：Moscow Mule, Dark 'n Stormy, Penicillin, El Diablo, Hot Honey Ginger Lemon
* `#烟熏泥煤`：Penicillin, Mezcal Negroni, Naked and Famous
* `#咖啡奶香`：Espresso Martini, White Russian, Irish Coffee, Piña Colada, Espresso Tonic
* `#咸鲜醒胃`：Bloody Mary, Virgin Mary, Margarita（盐边）
* `#木质烈口`：Old Fashioned, Manhattan, Sazerac, Vieux Carré, Dry Martini

### 3.3 按居家备料门槛筛选
* **便利店 / 超市级（家里有1瓶基础酒 + 超市果汁/汽水/香料即可）**：
  * 热饮：`Mulled Wine`（红酒+橙子苹果肉桂）、`Hot Toddy`（威士忌+蜂蜜+柠檬+热水）、`Irish Coffee`、`Spiced Apple Cider`、`Hot Honey Ginger Lemon`
  * 长饮气泡：`Gin & Tonic`、`Whisky Highball`、`Moscow Mule`、`Dark 'n Stormy`、`Paloma`、`Sangria`、`Mojito`、`Virgin Mojito`、`Espresso Tonic`、`Cucumber Basil Fizz`、`Shirley Temple`
* **基础家吧级（需要鲜榨柑橘 + 常见糖浆或 1 瓶常用利口酒/苦精）**：
  * `Old Fashioned`、`Whiskey Sour`、`Daiquiri`、`Gimlet`、`Tom Collins`、`Bee's Knees`、`Gold Rush`、`Margarita`、`Tommy's Margarita`、`Sidecar`、`Negroni`、`Aperol Spritz`、`Americano`、`Espresso Martini`、`White Russian`、`Amaretto Sour`、`Bitter Citrus Tonic Spritz`
* **专业酒吧点单向（需多种小众利口酒/苦精/雪莉酒/碎冰设备）**：
  * `Last Word`（绿查特+黑樱桃酒）、`Paper Plane`（Aperol+Nonino）、`Naked and Famous`（梅斯卡尔+黄查特）、`Aviation`（紫罗兰利口酒）、`Sazerac`（Peychaud's+苦艾酒）、`Vieux Carré`、`Zombie`、`Mai Tai`、`Brandy Crusta`、`Sherry Cobbler`、`Bamboo`

---

## 四、避雷排斥与生理/佐餐护栏（Anti-Preference & Guardrails）

> 推酒精准的核心往往不是“猜中喜欢什么”，而是**绝不推中客人讨厌或当下身体不适合的酒**。出杯前必须过一遍这两张表。

### 4.1 常见忌口与雷区一票否决表（对应 `data/cocktails.db` 中的 `avoid_tags` 与 `--exclude`）

| 客人说的话 / 隐含忌口 | 必须硬性排除的避雷标签 | 优先转向的安全替换方向 |
| :--- | :--- | :--- |
| **讨厌苦味 / 怕中药味 / 讨厌陈皮苦瓜感** | `#强药草苦`（以及 `苦 ≥ 3/5` 的酒款） | 转向 `苦 ≤ 1/5` 的柑橘清爽或果香蜂蜜线（如 `Bee's Knees`、`Whiskey Sour`、`Hugo Spritz`、`Mojito`、`Daiquiri`） |
| **不要太甜 / 怕甜腻发齁** | `#偏甜`（以及 `甜 ≥ 4/5` 的酒款） | 转向 `甜 ≤ 2/5` 的干爽酸口或高球线（如 `Whisky Highball`、`Gin & Tonic`、`Hemingway Daiquiri`、`Gimlet`、`Bamboo`、`Dry Martini`） |
| **不敢喝生蛋清 / 怕蛋腥味** | `#含生蛋清`（或明确说明**去掉蛋清版**做法） | `Whiskey Sour` / `Amaretto Sour` 直接出无蛋清版；`Clover Club` 可换 `Cosmopolitan` 或 `Aviation` |
| **乳糖不耐 / 不爱奶味厚重** | `#含乳制品`（若连椰奶也忌口，同步排除 `#含椰浆`） | 避开 `White Russian`、`Irish Coffee`、`Piña Colada` |
| **晚上怕睡不着 / 对咖啡因敏感** | `#含咖啡因` | 避开 `Espresso Martini`、`Irish Coffee`、`White Russian`、`Espresso Tonic`；做 `Bitter Citrus Tonic Spritz` 时提醒改用无咖啡因红茶/路易波士茶 |
| **讨厌烟熏味 / 怕消毒水泥煤味** | `#强烟熏` | 避开 `Penicillin`、`Mezcal Negroni`、`Naked and Famous`；用 `Gold Rush` 替代 `Penicillin`，用原版 `Negroni` 替代 `Mezcal Negroni` |
| **怕酒精辣喉咙 / 酒量很浅** | `#高烈度`（`烈 ≥ 4/5`） | 锁定 `烈 ≤ 2/5`（如 `Aperol Spritz`、`Hugo Spritz`、`Bellini`、`Sangria`、`Mulled Wine`、`Sherry Cobbler`、`Whisky Highball`） |
| **胃胀气 / 不爱喝带气饮料** | `#高气泡` | 把长饮平移至无气短饮或热饮（如 `Mojito` → `Daiquiri`；`Gin & Tonic` → `Gimlet`；`Americano` → `Bamboo` 或 `Hot Toddy`） |
| **讨厌肉桂、八角、茴香等香料味** | `#强茴香香料`、`#暖香料肉桂八角` | 避开 `Sazerac`、`Zombie`；冬季暖饮避开八角肉桂重的 `Mulled Wine`，改推清爽暖胃的 `Hot Toddy`（去肉桂，纯威士忌+蜂蜜+柠檬）或 `Hot Honey Ginger Lemon` |
| **坚果/杏仁过敏** | `#含坚果/杏仁` | 严禁推 `Amaretto Sour`、`Mai Tai`、`Saturn`（杏仁糖浆 Orgeat），并慎选带樱桃核成分的 `Maraschino` 系酒款 |
| **怕辣 / 不能吃生姜辣椒** | `#含辛辣` | 避开 `Moscow Mule`、`Dark 'n Stormy`、`Penicillin`、`El Diablo`、`Bloody Mary`、`Virgin Mary`、`Hot Honey Ginger Lemon` |

### 4.2 生理时段与佐餐护栏

| 当下生理 / 佐餐场景 | 选酒硬规则 | 优先推荐酒款（含 Mocktail） |
| :--- | :--- | :--- |
| **深夜时段（约 21:30 以后）** | 除非主动要提神，否则**默认拦截 `#含咖啡因`**；若次日要上班，优先控制酒精度不过冲 | `Old Fashioned`、`Gold Rush`、`Hot Toddy`、`Bamboo`；无酒精选 `Hot Honey Ginger Lemon` / `Spiced Apple Cider` |
| **空腹 / 还没吃晚饭** | **拦截 `#高烈度`（烈 ≥ 4/5）纯饮短饮**，避免刺激胃黏膜；优先低度开胃款，顺带轻提醒先垫点东西 | `Aperol Spritz`、`Hugo Spritz`、`Sherry Cobbler`、`Sangria`、`Mulled Wine`；无酒精选 `Virgin Mary` / `Spiced Apple Cider` |
| **刚吃/正吃火锅、烧烤、川湘重辣重油** | 急需高清爽度（`清爽 ≥ 4/5`）与气泡/柑橘解腻；**严禁推 `#含乳制品` 与 `#偏甜` 粘腻款** | `Whisky Highball`、`Gin & Tonic`、`Paloma`、`Tom Collins`、`Americano`；无酒精选 `Virgin Mojito` / `Cucumber Basil Fizz` |
| **日料、海鲜、刺身、清淡轻食** | 保持风味纤细洁净，**避开 `#强烟熏`、`#强药草苦`、`#含辛辣`** 盖住鲜味 | `Whisky Highball`、`Gin & Tonic`、`Bamboo`、`Hugo Spritz`、`Dry Martini`；无酒精选 `Cucumber Basil Fizz` |
| **牛排、烤肉、硬质芝士、咸坚果** | 可承接单宁、木桶焦糖与微苦结构 | `Old Fashioned`、`Manhattan`、`Boulevardier`、`Negroni`、`Mulled Wine`；无酒精选 `Bitter Citrus Tonic Spritz` |
| **甜品、蛋糕、巧克力、下午茶** | 用高酸度切甜，或用咖啡/核果风味呼应，避免“甜上加甜发腻” | `Espresso Martini`、`Irish Coffee`、`Whiskey Sour`、`Bellini`、`Amaretto Sour`；无酒精选 `Espresso Tonic` |

---

## 五、风味进阶阶梯与多轮微调路由（Flavor Ladder & Calibration）

> 当客人提到“我平时爱喝 X，今天想换个不一样的”或“你刚推的这杯方向对，但我想再苦一点/淡一点/干爽一点”时，**顺着阶梯精准平移 1–2 格**，避免跨度过大踩雷。

### 5.1 七条核心风味迁移阶梯（从入门轻盈 → 高阶浓郁）

1. **苦甜草本阶梯（由轻花香到浓烈烟熏苦）**
   `Hugo Spritz`（0苦·花香低度） → `Aperol Spritz`（微苦橙甜气泡） → `Campari Spritz` / `Americano`（中苦气泡低度） → `Negroni`（经典苦甜高烈） → `Boulevardier`（波本暖苦圆润） → `Mezcal Negroni`（烟熏野性苦）
   *无酒精对应起点*：`Bitter Citrus Tonic Spritz`
2. **清爽柑橘气泡 → 干爽纯酸阶梯（由淡长饮到锋利短饮）**
   `Tom Collins`（柠檬水感） → `Gin & Tonic`（植物微苦气泡） → `Mojito`（薄荷青柠气泡） → `Paloma`（西柚微苦盐感气泡） → `Daiquiri`（无气泡纯粹酸甜） → `Gimlet`（锋利干爽金酒青柠） → `Hemingway Daiquiri`（无糖西柚硬朗干爽）
   *无酒精对应*：`Virgin Mojito` ↔ `Cucumber Basil Fizz`
3. **威士忌入门 → 老饕深水区阶梯**
   `Whisky Highball`（清爽气泡极低门槛） → `Whiskey Sour` / `Gold Rush`（酸甜/蜂蜜包裹） → `Hot Toddy`（温热顺滑） → `Penicillin`（蜂蜜姜暖+泥煤烟熏） → `Old Fashioned`（纯烈酒焦糖微苦） → `Manhattan`（黑麦草本丝滑） → `Vieux Carré` / `Sazerac`（复杂/茴香老派极烈）
4. **酸甜果香 → 高阶复合结构阶梯**
   `Bellini` / `Sangria`（低度鲜果） → `Bee's Knees` / `Clover Club`（蜂蜜/莓果泡沫） → `Amaretto Sour`（烤杏仁酸甜） → `Cosmopolitan` / `Sidecar`（柑橘利口酒骨架） → `Paper Plane`（苦甜酸四等分平衡） → `Last Word` / `Naked and Famous`（草药/烟熏四等分高阶）
5. **辛辣姜香阶梯（从清爽到浓厚暖冲击）**
   `Moscow Mule`（清爽伏特加青柠姜辣） → `El Diablo`（龙舌兰+黑加仑果甜姜辣） → `Dark 'n Stormy`（黑朗姆黑糖深沉姜暴） → `Penicillin`（生姜+蜂蜜+烟熏威士忌）
   *无酒精对应*：`Shirley Temple` → `Hot Honey Ginger Lemon`
6. **热带果味阶梯（从奶甜逃离到硬核 Tiki）**
   `Piña Colada`（椰奶菠萝甜品感） → `Pornstar Martini`（百香果香草起泡） → `Saturn`（金酒百香果杏仁） → `Jungle Bird`（菠萝+金巴利苦甜反差） → `Mai Tai`（双朗姆杏仁严肃 Tiki） → `Zombie`（极烈三朗姆香料炸弹）
7. **咖啡 / 奶香 / 冬日暖身阶梯**
   * **咖啡线**：`Espresso Tonic`（0%清爽气泡） → `White Russian`（冰奶油甜品微醺） → `Irish Coffee`（热奶油威士忌） → `Espresso Martini`（浓烈醇苦高酒感）
   * **冬日暖身线**：`Spiced Apple Cider`（0%热苹果香料） → `Hot Honey Ginger Lemon`（0%热姜柠） → `Mulled Wine`（低中度热红酒果香） → `Hot Toddy`（中度威士忌蜂蜜热饮） → `Irish Coffee`（热咖啡威士忌）

### 5.2 单维度快速微调表（客人反馈 → 下一杯精准切法）

| 客人对当前/上次酒款的反馈 | 五维坐标调整方向 | 典型精准切换示例 |
| :--- | :--- | :--- |
| **“有点太甜了 / 想更干爽利落”** | `甜` 降 1–2 档，`酸` 或 `苦` 升 1 档 | `Aperol Spritz` → `Campari Spritz`；`Mojito` → `Daiquiri` → `Hemingway Daiquiri`；`Whiskey Sour` → `Old Fashioned` |
| **“太苦了 / 药草味有点冲”** | `苦` 降至 `≤ 1/5`，保留同类果香或酒体 | `Negroni` → `Aperol Spritz` 或 `Paper Plane`；`Campari Spritz` → `Hugo Spritz`；`Jungle Bird` → `Saturn` |
| **“太烈了 / 酒精味有点呛”** | `烈` 降 1–2 档，增加气泡或果酸稀释 | `Old Fashioned` → `Whisky Highball` / `Gold Rush`；`Negroni` → `Americano`；`Dry Martini` → `Gin & Tonic` / `Bamboo` |
| **“太淡了像喝水 / 想更有酒感”** | `烈` 升 1–2 档，去掉苏打水转短饮 | `Gin & Tonic` → `Gimlet` / `Dry Martini`；`Americano` → `Negroni`；`Whisky Highball` → `Old Fashioned` |
| **“不想喝带气的 / 喝气泡胃胀”** | 去掉 `#高气泡`，同风味平移为短饮或热饮 | `Mojito` → `Daiquiri`；`Gin & Tonic` → `Gimlet`；`Whisky Highball` → `Gold Rush`；`Aperol Spritz` → `Bee's Knees` |
| **“太冰了伤胃 / 今天想喝热乎的”** | 同风味转入冬日暖身阶梯 | `Whiskey Sour` / `Gold Rush` → `Hot Toddy`；`Sangria` → `Mulled Wine`；`Espresso Martini` → `Irish Coffee`；`Virgin Mojito` → `Hot Honey Ginger Lemon` |

