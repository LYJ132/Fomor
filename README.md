# Fomor

一个长期在后台运行的探索系统：观察你在 Agent 中提出的问题，理解你正在做什么、真正想实现什么，然后主动寻找你可能还没意识到的解决路径。

## Fomor 是什么

你每天向 AI 提出大量问题。这些问题通常只解决眼前的局部，但它们连起来指向更大的目标；而你的提问方式，也会暴露你的认知和方案缺口。Fomor 把这些信号收集起来，每天由 Agent 做一次深度探索，产出**值得你看一眼的新方向**——不是新闻聚合，不是工具清单，不是普通搜索，而是「面对你现在的问题，还有没有另一种值得尝试的解决方式」。

## 它解决什么问题

- AI 只会沿你当前的技术栈和思路找答案，茧房就是这么形成的；
- 单次对话只解决局部，没人帮你把一天的问题连起来理解；
- 常规答案你自己就能问到，Fomor 只交付「你没想到的方向」，没有高价值方向时明确说明。

## 用户旅程

**安装**：安装插件 → Agent 读 Fomor Skill → 检查环境、初始化 `~/.fomor/` → 配置 UserPromptSubmit Hook → 创建每日自动化任务 → 自检。

**日常使用**：你正常使用 Trae。每次发消息 Hook 静默落盘，不注入、不分析、不影响对话。

**每日探索**：Trae 自动化任务启动 Agent，按 SOP 执行四步：Step 0 采集（prepare 读取事件 + 按线索读 Trae memory 会话摘要）→ Step 1 分析（项目归组、Agent 已提供内容、Pack 假设匹配）→ Step 2 先按每个 Pack 自己定义的方法完成分析，并在搜索前写入报告的独立 Pack 分析记录区域，再开展搜索、核实与筛选 → Step 3 补充摘要、匹配率和正式正文（分析记录默认折叠并置于摘要之前）→ finish 清理本轮已读事件。失败则保留原始事件，下次重跑。

**Pack**：领域专属的探索方法文件（`skills/fomor/packs/*.md`），独立定义本领域的观察方向、分析方法、判断规则、探索顺序、分析记录结构与输出要求；放入 Markdown 文件即完成安装，无需改配置。不同 Pack 可以采用不同的分析维度和记录结构。Skill 只负责通用流程与记录承载，不预设或泄露任何 Pack 的专属分析规则。Pack 是专业探索的必要条件：没有安装或没有匹配时，本轮只输出简短说明，不执行通用探索，事件保留给下一轮。

**主动调用**：随时让 Agent「看看 Fomor 的探索」「手动分析一次」「这类内容以后别推了」（只有这条路径能写入 Disliked）。

## 当前架构

Agent Hook 负责采集，Python CLI 负责确定性操作，Agent Skill 负责分析与探索，Trae Automation 负责每日调度。

```text
UserPromptSubmit Hook ──► events/YYYY-MM-DD.jsonl（追加，无处理标记）
SessionStart Hook    ──► 静默初始化/校验 ~/.fomor/
每天 <schedule> 自动化任务 ──► Agent 按 skills/fomor/SKILL.md：
        prepare（读事件+dislikes+快照，不删除）
        → 采集 → 分析 → Pack 专项探索 → 输出
        → finish（只删本轮已读，新增消息保留）
```

## 数据收集与隐私

- 只采集用户主动发送的消息 + 最少元数据（session_id / timestamp / fingerprint），不采集 Agent 回复和完整会话；
- 数据全部在本地 `~/.fomor/`（权限 0700），不上传任何服务；
- 不向会话注入内容，Hook 永不阻塞提问；
- 事件文件没有任何处理标记；只有分析成功后，本轮读取的部分才会被删除，期间新增的消息自动保留。

## 每日分析流程

1. `prepare`：读取所有未清理的事件 + Disliked + 读取边界快照；
2. **采集上下文**：通读提问，找出表达模糊、反复描述、概念不熟、决策原因不明等线索；有线索时按 SKILL 写定的方法读取 Trae memory（按 session_id 的消息级摘要，失败则降级，标注「基于有限信息」）；
3. **分析**：按项目归组、整理 Agent 已提供的内容（判重基线）、逐个 Pack 假设匹配（假设适用 → 核对 → 否定或确认）；
4. **专项探索与搜索**：只有存在适用 Pack 才开展专业探索；先严格按各 Pack 自己定义的方法完成分析，并在搜索前将分析记录写入报告对应的独立 Pack 区域，再按分析结果确定方向，广泛搜索并核实真实性、相关性与新意。没有安装 Pack 或没有匹配时，只输出简短说明，不执行通用探索，且不调用 finish（事件保留给下一轮）；
5. **产出**：开头一个段落（在做什么 + 匹配了哪些 Pack + 缺口与建议）+ 领域锚点目录 + 领域页面（知识 / 工具 / 方法论 / 资源四类，每项说明是什么、为什么值得了解、依据哪些行为判断）；
6. `finish`：按快照清理本轮已读事件。

## 探索结果如何呈现

**分析记录**默认折叠并放在报告摘要之前，每个匹配 Pack 有独立的「技能包」区域，内部结构由对应 Pack 自行定义；分析记录必须在搜索前写入。**开头**用一个自然段落说明近期在做什么、匹配到了哪些 Pack、有什么缺口与 Pack 建议；**领域目录**按领域分组锚点跳转；**领域页面**按适用 Pack 的输出要求组织，知识 / 工具 / 方法论 / 资源等分类不要求齐全，没有有价值的发现就省略，不为填满结构凑数。

## 安装与使用

```bash
scripts/fomor session-start --verbose   # 创建/校验 ~/.fomor
printf '%s' '{"session_id":"demo","prompt":"如何把本地数据库迁移到云端？"}' | scripts/fomor hook
scripts/fomor status
```

对 Agent 说「安装/检查 Fomor」即可完成全部部署（含代创建自动化任务）。hooks.json 在 [hooks/hooks.json](hooks/hooks.json)，由 [.trae-plugin/plugin.json](.trae-plugin/plugin.json) 引用。

## 测试与演示数据

测试数据位于 [test/](test/)。对 Agent 说「用 Fomor 的测试数据演示」，Agent 会按 [test/README.md](test/README.md) 把这份脱敏演示数据迁移到你已初始化的 `~/.fomor`，并在向你确认后开始演示。数据不包含 Pack，演示依赖仓库自带的 [skills/fomor/packs/frontend.md](skills/fomor/packs/frontend.md)。

## 项目结构

```text
scripts/
└── fomor               唯一脚本：hook / session-start / prepare / dislike / finish / status
hooks/
└── hooks.json          UserPromptSubmit 采集 + SessionStart 环境校验
skills/
└── fomor/
    ├── SKILL.md        唯一流程文档：部署与管理 / 每日探索 SOP / 主动调用
    └── packs/          领域 Pack（*.md，放入即安装，定义探索方法与筛选标准）
docs/                   PRD、待确认问题、平台调研
tests/                  标准库 unittest
.trae-plugin/plugin.json
```

## 开发和测试

```bash
python3 -m py_compile scripts/fomor
tests/run.sh
```

## 文档

- [产品需求文档（PRD）](docs/PRD.md) — 当前产品决策与历史设计转折
- [待确认问题清单](docs/OPEN-QUESTIONS.md) — 未决事项与验证实验
- [Trae 平台能力调研](docs/TRAE-PLATFORM-RESEARCH.md) — Hooks、Skills、Automation 能力与落地建议
