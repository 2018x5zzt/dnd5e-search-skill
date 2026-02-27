# DND 5e 规则百科 Skill

一个 [Claude Code Skill](https://docs.anthropic.com/en/docs/claude-code)，让 AI 成为你的 DND 5e 规则顾问。基于「5e不全书」中文翻译资源，涵盖 30+ 本规则书。

> ⭐ 如果这个项目对你有帮助，请点个 Star 支持一下！

## 功能

- **法术查询** — 按名称（中/英文）精确查找或按描述模糊匹配
- **职业与子职业** — 核心特性、各等级能力、子职业（原型）
- **种族特性** — 属性加值、特殊能力、语言
- **装备与魔法物品** — 武器、护甲、冒险装备、魔法物品
- **规则裁定** — 战斗、施法、状态效果等规则详解
- **车卡辅助** — 引导种族/职业/背景选择，计算属性值
- **升级指导** — 每级新能力、ASI 与专长建议
- **遭遇设计**（DM 向）— 按队伍等级推荐怪物，计算遭遇难度
- **跨书检索** — 汇总同一主题在不同规则书中的内容

## 安装

### 快速安装（推荐）

一条命令完成安装：

```bash
git clone https://github.com/2018x5zzt/dnd5e-search-skill.git && \
  cp -r dnd5e-search-skill/dnd5e-search ~/.claude/skills/dnd5e-search
```

安装完成后，首次在 Claude Code 中提问 DND 相关问题时，Skill 会自动检测数据状态并运行初始化。

### 手动分步安装

如果你更喜欢逐步操作：

1. 克隆本仓库：

```bash
git clone https://github.com/2018x5zzt/dnd5e-search-skill.git
```

2. 复制 Skill 到 Claude Code Skills 目录：

```bash
cp -r dnd5e-search-skill/dnd5e-search ~/.claude/skills/dnd5e-search
```

3. （可选）手动运行数据初始化，而不是等 Claude 自动触发：

```bash
python3 ~/.claude/skills/dnd5e-search/setup.py
```

### 使用已有数据源

如果你已经有「5e不全书」的本地副本（CHM 解压后的 HTML 文件），可以跳过克隆直接指定路径：

```bash
python3 ~/.claude/skills/dnd5e-search/setup.py --source /path/to/DND5e_chm
```

### 数据初始化说明

初始化脚本 `setup.py` 会自动完成以下工作：

1. 从 GitHub 克隆「5e不全书」数据仓库（约 500MB，使用 `--depth 1` 浅克隆）
2. 遍历所有 HTML 文件，使用内置转换器转换为 Markdown
3. 输出到 `resources/` 目录（约 3563 个 MD 文件）

整个过程约需 1-3 分钟（取决于网络速度）。如果 `resources/` 已存在且包含 MD 文件，脚本会自动跳过。如需重新生成，先删除 `resources/` 目录再运行。

### 验证安装

安装完成后，在 Claude Code 中输入以下问题验证：

```
"火球术的详细描述是什么？"
```

如果 Claude 能返回火球术的完整法术描述（包括环位、施法时间、伤害等），说明安装成功。

### 常见问题

| 问题 | 解决方案 |
|------|---------|
| `setup.py` 报错 "未找到 git" | 请先安装 Git：`brew install git`（macOS）或 `apt install git`（Linux） |
| 克隆速度慢或超时 | 使用 `--source` 参数指定本地已有的数据源目录 |
| Claude 没有识别到 Skill | 确认 `~/.claude/skills/dnd5e-search/SKILL.md` 文件存在 |
| 查询结果为空 | 检查 `~/.claude/skills/dnd5e-search/resources/` 目录是否包含 `.md` 文件 |

## 使用示例

安装并初始化数据后，在 Claude Code 中直接提问即可：

> 💡 首次使用时，Skill 会自动运行数据初始化（克隆数据源 + HTML→Markdown 转换），大约需要 1-3 分钟。后续使用无需重复此流程，即问即答。

### 🎲 玩家向

```
"我是德鲁伊，面前有个30尺峡谷怎么过？"
"我的术士想在战斗中控制住一群敌人但不想伤到队友，有什么好的法术组合？"
"帮我车一个以侦查和潜入为主的半精灵游荡者，要能在城市冒险中发挥作用"
"队伍里的圣武士被吸血鬼咬了，有哪些方法可以解除诅咒？"
"PHB 游荡者和 TCoE 游荡者有什么区别？哪个版本更强？"
```

### 🏰 DM 向

```
"4人5级队伍进入了一座废弃神殿，帮我设计一场中等难度的不死生物遭遇战"
"队伍刚打完一条幼龙，CR5 的战利品应该给什么等级的魔法物品？"
"5级队伍完成了一个城市调查任务，除了金币还有哪些合适的非物质奖励？"
"帮我从随机宝藏表里生成一份CR5-10的宝藏，要包含至少一件魔法物品"
```

## 技术架构与设计决策

### 为什么需要 HTML→Markdown 转换？

本 Skill 的数据来源「5e不全书」是一套 CHM 格式的中文翻译资源，内部以 Word 导出的 HTML 文件存储。这些 HTML 文件包含大量 Microsoft Office（MSO）专有标签和样式信息，导致极低的内容密度。

实测数据：原始 HTML 文件 90% 是 MSO 垃圾标签（3环.html 456KB，纯文本仅 42KB，信噪比 10%）。直接让 Claude 读 HTML 会浪费 10 倍 token，不可行。网上没有现成的 CHM 阅读 Skill。

因此，本项目采用「首次使用时自动转换」的架构：

1. `setup.py` 自动克隆数据源仓库（`git clone --depth 1`）
2. 使用纯 Python 标准库的 `HTMLToMarkdownConverter` 批量转换 HTML→Markdown
3. 转换后的 Markdown 文件存放在 `resources/` 目录，供 Claude 直接检索
4. `resources/` 不纳入 git 版本控制（在 `.gitignore` 中排除），避免仓库体积膨胀

### 转换器特性

`HTMLToMarkdownConverter` 基于 Python 标准库 `html.parser`，零外部依赖：

- 自动剥离 MSO 条件注释（`<!--[if ...]>...<![endif]-->`）和无用标签（`<style>`、`<script>` 等）
- 支持标题（h1-h6）、粗体、斜体、表格、有序/无序列表的 Markdown 转换
- 处理 HTML 实体引用和字符引用
- 后处理阶段清理多余空行、残留格式标记
- 实测转换 3563 个文件，跳过 69 个无用目录（模板、附件等）

### 检索策略

Claude 通过 SKILL.md 中定义的检索策略访问数据：

1. 根据问题类型定位目标目录（法术→`魔法/法术详述/`，职业→`职业/`，怪物→`怪物图鉴/`）
2. 使用 Glob 按文件名匹配，或 Read 直接读取已知文件
3. 精确查找未命中时，使用 Grep 在 `resources/` 下模糊搜索关键词（同时搜索中英文）
4. 跨书检索时分别查询后汇总

## 数据来源

数据来自 [5e不全书](https://github.com/Josanshuo/DND5e_chm)（Josanshuo 维护的 DND 5e 中文翻译资源），涵盖以下规则书：

| 缩写 | 规则书名称 |
|------|-----------|
| PHB | 玩家手册 |
| DMG | 城主指南 |
| MM | 怪物图鉴 |
| TCoE | 塔莎的万事坩埚 |
| XGtE | 珊娜萨的万事指南 |
| MotM | 魔邓肯出品：多元宇宙的怪物 |
| MToF | 魔邓肯的众敌卷册 |
| VGtM | 瓦罗怪物指南 |
| SCAG | 剑湾冒险者指南 |
| EGtW | 荒洲探险家指南 |
| E:RftLW | 艾伯伦：从终末战争中崛起 |
| VRGtR | 范·里希腾的鸦阁魔域指南 |
| FToD | 费资本的巨龙宝库 |
| BGG | 毕格比巨献：巨人之荣耀 |
| SCC | 斯翠海文：混沌研习 |
| GGtR | 拉尼卡公会长指南 |
| MOoT | 塞洛斯之神话奥德赛 |
| SAG | 星界冒险者指南 |
| UA | Unearthed Arcana 测试内容 |
| — | 以及更多模组、异界传送等补充内容 |

## 项目结构

```
DND5e-search-skill/
├── README.md                  # 本文件
├── .gitignore
├── dnd5e-search/              # Skill 主目录（复制到 ~/.claude/skills/）
│   ├── SKILL.md               # Skill 定义文件（YAML frontmatter + 检索策略）
│   ├── setup.py               # 数据初始化脚本（克隆 + HTML→MD 转换）
│   └── resources/             # 转换后的 Markdown 数据（自动生成，不纳入 git）
│       ├── 玩家手册/
│       │   ├── 种族/
│       │   ├── 职业/
│       │   ├── 魔法/法术详述/  # 按环位分文件（戏法.md, 1环.md, ...9环.md）
│       │   ├── 装备/
│       │   └── 战斗/
│       ├── 城主指南/
│       ├── 怪物图鉴/
│       ├── 塔莎的万事坩埚/
│       ├── 施法者速查/
│       └── ...其他 30+ 本规则书/
└── scripts/
    └── convert_html_to_md.py  # 独立转换脚本（开发用）
```

## 前置要求

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI
- Python 3.6+（用于运行 `setup.py`，仅使用标准库）
- Git（用于克隆数据源仓库）

## 许可证

MIT
