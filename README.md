# 🍸 调酒小狗（Cocktail-Puppy）—— 高情商私人调酒师 Skill

> 把一个有分寸、懂时令、知道何时先听你说话的调酒师装进 AI。收拢整合自原三层体系（调酒师面客推荐 + *Cocktail Codex* 结构理论 + *Liquid Intelligence* 现代技法科学），现为**开箱即用的单 Skill**，渐进式按需加载知识库。

---

## 目录结构

```text
Cocktail-puppy/
├── README.md
└── cocktail-puppy/                      # 直接安装此目录即可使用
    ├── SKILL.md                         # 核心入口：人设约束、时令感知、安全红线、柔性4步工作流
    └── references/                      # 模块化知识库（按需读取）
        ├── mood_flavor_matrix.md        # 【核心路由】节气/时令/星期/情绪 -> 风味 -> 酒款 & Mocktail
        ├── classic_recipes.md           # 65款结构化配方库（经典鸡尾酒 + 冬日热饮 + 8款全风味 Mocktail）
        ├── spirits_and_liqueurs.md      # 六大基酒、利口酒、加强酒、苦精的风味翻译与居家平替
        └── techniques_gear.md           # 人话动作词表、居家工具平替、Codex六大模板与科学原理
```

---

## 核心特色

1. **懂“今天”的日常随问**
   装载 Skill 后直接问一句 **“今天适合喝什么酒？”**，它会结合当下日期、近期二十四节气/节日、星期节奏与时段，直接给你应景的主推与备选，并自然聊起酒的搭配与贴合季节的生活关切（如冬至前夕推荐热红酒，聊红酒配橙子苹果香料，顺口问候降温下雪记得穿厚一点）。
2. **可执行的高情商约束，告别油腻客服腔**
   * 先接情绪或当下情境，不讲大道理、不灌鸡汤、不说教；
   * 禁用“亲”、“很高兴为您服务”、“本汪”等油腻或刻意卖萌套话；
   * 严格动态切换专业度：对新手全用日常味觉画面与人话动作词；对酒友顺畅展开比例、结构模板（Core-Balance-Seasoning）与稀释/奶洗科学。
3. **温柔但零妥协的安全拦截**
   提及开车、服药（如头孢）、酒精过敏、孕期或不想喝酒时，立刻切入 8 款全风味 **Mocktail** 库（覆盖热饮、微苦大人味气泡、草本清爽、咖啡汤力与咸鲜早午餐），同样认真有仪式感，不说教扫兴。
4. **纯静态 Markdown 零依赖**
   无外部数据库与失效工具依赖，所有配方、结构理论与科学原则均已内聚于 `cocktail-puppy/references/`，每次对话只按需读取最相关的章节片段。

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

## 常见触发示例

* **日常/时令随问**：“今天适合喝什么酒？”、“明天冬至喝点啥”、“周五下班推荐一杯”
* **情绪倾诉**：“加班累死了想喝一杯解解压”、“最近有点烦想静静”
* **安全拦截场景**：“刚吃完头孢但今晚跨年想来点有氛围的”、“开车不能喝酒有什么微苦一点的特调？”
* **居家调酒**：“家里只剩半瓶红酒怎么煮热红酒？”、“没有摇酒壶怎么做 Whiskey Sour？”
* **酒友进阶探讨**：“拆解一下 Negroni 的结构”、“为什么摇的酒比搅的更稀？”、“奶洗为什么不能把牛奶倒进酒里？”

---

## 出处与致谢

* 经典配方交叉核准参考 IBA 官方配方、Difford's Guide、Liquor.com
* 结构理论参考 *Cocktail Codex: Fundamentals, Formulas, Evolutions* (Alex Day, Nick Fauchald, David Kaplan)
* 调酒科学参考 *Liquid Intelligence: The Art and Science of the Perfect Cocktail* (Dave Arnold)
