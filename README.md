# 🍸 调酒小狗（Cocktail-Puppy v3.2）—— 1,605 款品控级私人调酒师 Skill & Windows 230×230 像素桌面浮窗

<p align="center">
  <img src="assets/puppy_bar_logo.jpg" alt="Puppy Cocktail Bar Logo" width="240" />
</p>

> 把一个有分寸、懂时令、懂鸡尾酒结构逻辑的调酒师装进 AI，并配上一座真正可挂在 Windows 桌面的 **`230×230` 像素风迷你小酒馆**。采用 **SQLite 本地酒库 + 零依赖精准检索引擎** 单 Skill 架构，已完成三批次 **1,605 款真实结构化酒库**（含 52 款安全核验无酒精 Mocktail），引入基于 *Cocktail Codex* 与 *Liquid Intelligence* 的**调酒师结构品控分级（S / A / B / C）**、**血统变体树**与**原料指纹防重**；v3.2 新增 **独立暗胡桃木「酒单库」窗口（`desktop/library.html`，165 款搜索/筛选/排序/微醺集邮打卡与一键现调联动）**、精简右键菜单与轻量化单文件 `PuppyBar.exe`（约 19.4 MB）。

---

## 目录结构

```text
Cocktail-puppy/
├── README.md
├── assets/
│   ├── puppy_bar_logo.jpg                    # Puppy 酒馆复古像素霓虹招牌 Logo
│   └── puppy_bar_logo.ico                    # Windows 桌面应用多尺寸图标
├── desktop/
│   ├── puppy_bar_app.py                      # 【v3.2】Windows 轻量 WebView2 230×230 置顶圆角桌面浮窗 + 独立酒单库多窗控制
│   ├── widget.html                           # 纯离线内嵌 230×230 像素小酒馆前端（内置 165 款完整酒款与详情）
│   └── library.html                          # 【v3.2】独立暗胡桃木 165 款精装酒单库窗口（搜索/筛选/集邮打卡/一键点单现调）
├── demo/
│   ├── floating_bar_230.html                 # 浏览器版 230×230 像素风迷你吧台交互原型（带外部预览控制条）
│   └── fine_pixel_gallery.html               # 165 款 72×88 精细像素透明底酒杯图鉴 & 单杯 PNG 导出
└── cocktail-puppy/                           # 直接安装此目录即可使用
    ├── SKILL.md                              # 核心入口：人设约束、品控红线、时令感知、柔性工作流与检索路由
    ├── data/
    │   ├── cocktails.db                      # 本地 SQLite 酒库（1,605 款 + 五维索引 + 避雷倒排 + 血统/品控索引）
    │   ├── visual_specs_165.json             # 165 款 S 级酒款的像素视觉与调制流派规格表
    │   └── sources/                          # 分批次可 Git Diff 标准化 JSONL 源数据
    │       ├── core_65.jsonl                 # 第一批 [S级]：65 款核心经典、时令热饮与基础 Mocktail
    │       ├── batch2_awards_bars.jsonl      # 第二批 [S级]：100 款世界大赛冠军、50 佳名店招牌与全球地区代表作
    │       └── batch3_open_books.jsonl       # 第三批 [A/B/C级]：1,440 款经典酒书、酒吧档案与开源酒谱（含品控诊断）
    ├── scripts/
    │   ├── search_cocktails.py               # 零依赖多维检索引擎（品控护栏、同血统折叠、--family 展开、库存反查）
    │   └── import_cocktails.py               # 标准化建库、原料指纹查重（--check-duplicates）、溯源合并与重建管道
    └── references/                           # 静态知识库（按需读取）
        ├── mood_flavor_matrix.md             # 【核心路由】节气/时令/情绪、避雷与佐餐护栏、7条风味进阶阶梯
        ├── spirits_and_liqueurs.md           # 六大基酒、利口酒、加强酒、苦精的风味翻译与居家平替
        └── techniques_gear.md                # 人话动作词表、居家工具平替、Codex六大模板与科学原理
```

---

## v3.2 Windows 桌面浮窗 & 独立酒单库（`desktop/` & `demo/`）

* **Windows 桌面版（直接下载运行）**：前往本仓库 **Releases (`v3.2`)** 下载单文件 **`PuppyBar.exe`**（仅 ~19.4 MB，基于系统自带 Edge WebView2，无需安装 Python），双击即可在屏幕右下角常驻 `230×230` 圆角无边框像素小酒馆——支持左键按住自由拖动、位置自动记忆与一键重置位置、系统托盘驻留、窗口置顶、右键深胡桃木快捷菜单、右上角一键静音，以及独立弹出的 **165 款精装酒单库窗口**。
* **浏览器本地体验**：直接双击打开 [`demo/floating_bar_230.html`](demo/floating_bar_230.html) 即可在浏览器试玩（零后端依赖）。

### 交互亮点
* **独立暗胡桃木「酒单库」窗口（v3.2 新增）**：从右键菜单或系统托盘点开 **「📖 酒单库 · 165款」**，自动在浮窗旁弹出可缩放的深色标题栏精装酒单窗；支持中文/英文/原料/风味搜索、来源标签（全部/经典/大赛名店/无酒精/暖饮）、11 类基酒分类筛选与多维排序；在吧台喝完某款酒自动点亮金色 `★` 微醺集邮印章并持久保存，详情页点 **「🍸 来一杯」** 立即联动 230×230 吧台开调。
* **门外昼夜招牌 & 一镜推门入座**：读取电脑系统时钟自动切换**白天木牌 / 夜晚霓虹招牌**（`早上好 / 下午好 / 晚上好`），点招牌一镜下移同时推门走入单人吧凳正侧视图、落座看桌面，随时可点左上角 `↩` 退回门外、右上角像素喇叭一键静音。
* **Puppy 皮面活页酒单 & 长柄摇铃**：首次入座呈上带像素领结小狗的深褐皮面封皮，点一下真实翻页展开 165 款酒单；摇响左手长柄黄铜摇铃后视角抬起，无头马甲酒保上前问候，支持 **14 题随机不重复推荐问答**（像素圆形 ✓/✕ + 随便）与复古纸笺单杯呈献。
* **6 大调酒流派动画 & 真实夹子放点缀**：按工艺拆分为摇和、直调气泡、调和杯搅拌、铜锅热煮、冰沙搅拌、双壶拉酒 6 套动作，斜角酒瓶倾倒、银镊子夹取真实像素装饰物精准落杯。
* **5 口持久饮用、微醺晕倒彩蛋 & 完整酒款档案**：点杯子喝 5 口（满 5 杯含酒精触发旋转模糊晕倒彩蛋，无酒精不醉）；点击左上角酒名弹出含 **居中五维风味雷达图、完整口感、智能排满毫升配比、制作方法与背景故事** 的 165 款完整详情窗。

---

## 核心特色

1. **三批次 1,605 款真实结构化酒库（1,553 款含酒精 + 52 款核验无酒精 Mocktail）**
   * **第一批（65 款，S 级）**：高频核心经典、冬日暖饮与全风味 Mocktail；
   * **第二批（100 款，S 级）**：Bacardí Legacy / Diageo World Class 世界冠军、IBA 新时代、World's & Asia's 50 Best 名店招牌（Bar Leone、Hope & Sesame、COA、Bar Trench、Connaught Bar、Dante、PDT、Death & Co、Milk & Honey、Pegu Club、Dead Rabbit 等）、中日茶酒与拉美欧陆国民酒；
   * **第三批（1,440 款，A/B/C 级）**：综合经典调酒著作（*The Ultimate Bar Book*、*PDT*、*Savoy*、*The Fine Art of Mixing Drinks*、*The Joy of Mixology*、*Death & Co.* 等）、公开调酒师酒吧档案与 TheCocktailDB，全量清洗断残条目并经结构品鉴引擎逐条打标。
2. **调酒师品控分级（S / A / B / C）—— 破千扩容绝不推奇怪难喝的酒**
   * **`S 级`（165 款）**：典范与世界名店大师作，优先主动推荐；
   * **`A 级`（1,004 款）**：符合 *Cocktail Codex* 六大根模板与 Core-Balance-Seasoning 平衡逻辑，日常放心推荐；
   * **`B 级`（342 款）**：风味偏极甜/极烈/冷门利口酒，仅对口或清冷门库存（`--have`）时推出；
   * **`C 级`（94 款）**：派对整活 Shot、奶油撞鲜酸汁、能量饮料或严重失衡配方——**入库可查、附具体风险诊断，日常推酒默认屏蔽**，遇客人主动询问时如实防雷并提供更佳替代。
3. **血统变体树（268 款变体归属 34 个父级家族）+ 同血统折叠防刷屏**
   日常检索自动开启同血统折叠，避免一个家族霸占 Top 5；想在某款经典上尝鲜时用 `--family negroni` 一键展开全家族及每款 `twist_note` 改动说明。
4. **五维风味坐标 + 13 项避雷标签一票否决 + 零假阳性无酒精安全拦截**
   每款酒均标定 `甜 / 酸 / 苦 / 烈 / 清爽（0–5）` 与 13 项标准避雷标签，支持 `--exclude`、`--late-night`、`--empty-stomach`、`--safe-default`，并严格校验全部 52 款 Mocktail 零酒精误标。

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
# 查看 1,605 款酒库总数、S/A/B/C 品控分布、批次与避雷标签分布
python cocktail-puppy/scripts/search_cocktails.py --stats

# 复合排雷检索（默认开启同血统折叠 + S/A 级品控护栏）
python cocktail-puppy/scripts/search_cocktails.py --late-night --exclude 高气泡,强药草苦,偏甜 --crisp-min 4 --limit 5

# 展开某款经典的全部大赛/名店改编血统树
python cocktail-puppy/scripts/search_cocktails.py --family negroni --format brief --limit 15

# 查看某款争议/派对酒的调酒师真实品控诊断（查酒名不受 C 级屏蔽限制）
python cocktail-puppy/scripts/search_cocktails.py --name "B52"

# 按 Cocktail Codex 结构模板或品控等级筛酒
python cocktail-puppy/scripts/search_cocktails.py --template "Sidecar" --min-quality A --limit 5
python cocktail-puppy/scripts/search_cocktails.py --quality C --limit 5

# 家里冷门酒柜库存反查（自动覆盖 S/A/B 级）
python cocktail-puppy/scripts/search_cocktails.py --have mezcal,hibiscus,lime --limit 5

# 扩库查重体检 & 一键全量重建 SQLite 数据库
python cocktail-puppy/scripts/import_cocktails.py --from-jsonl new_batch.jsonl --check-duplicates
python cocktail-puppy/scripts/import_cocktails.py --rebuild
```

---

## 出处与致谢

* 核心与名店配方参考 IBA 官方配方、Bacardí Legacy / Diageo World Class 公开获奖酒单、World's & Asia's 50 Best Bars 公开酒谱、Difford's Guide、Liquor.com
* 开源与经典酒书批次参考 Hugging Face `brianarbuckle/cocktail_recipes`、GitHub `OzanGenc/CocktailAnalysis` 与 TheCocktailDB 开放接口
* 结构理论与科学原则参考 *Cocktail Codex* (Death & Co) 与 *Liquid Intelligence* (Dave Arnold)
