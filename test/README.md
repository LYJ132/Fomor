# Atlas 个人站点 · Fomor 测试演示记录

这是一份用于测试/演示的脱敏记录：素材取自一次真实的前端构建历史（2026-11-28 至 2026-12-04 的个人站点构建过程），项目名与所有标识已替换为虚构的「Atlas 个人站点」，仅保留可复现的提问主题与工作节奏。

## 1. 位置说明

本目录位于项目**顶层** `test/`，**不在** `tests/` 下，也不属于任何自动化测试夹具。本包**不包含 Pack 文件**；演示直接使用仓库自带的 `skills/fomor/packs/frontend.md`，不要为本演示另加 Pack。

## 2. 测试数据在哪里

以下 7 个文件构成一份自包含的演示记录，缺一不可（不含 Pack）。包内日期统一为 2026-12-07（示例，迁移时按指令日重写）：

1. `test/home/events/2026-12-07.jsonl` —— 当天采集到的 12 条用户提问，是每日探索的输入；
2. `test/home/profile.json` —— 用户的 Dislikes 列表，提供分析时需要回避的内容；
3. `test/home/config.json` —— 数据目录配置，固定每天的探索时间（`{"schedule": "03:00"}`）；
4. `test/memory/projects/atlas-site/20261207/session_memory_sess-demo-a1b2.jsonl` —— 第一个会话的摘要（6 条），模拟 Trae 的 memory 上下文；
5. `test/memory/projects/atlas-site/20261207/session_memory_sess-demo-c3d4.jsonl` —— 第二个会话的摘要（6 条），同样用于提供上下文；
6. `test/memory/projects/atlas-site/20261207/topics.md` —— 两个会话的主题汇总，各一段；
7. `test/README.md` —— 本说明文件，讲清数据含义与迁移、演示步骤。

## 3. 给 AI 的迁移步骤：把数据放到用户初始化好的位置

> 本节写给执行迁移的 AI，按顺序照做即可。

**前提**：用户已初始化 `~/.fomor`。先用 `python scripts/fomor status` 或执行 session-start 确认；若尚未初始化，先按 `skills/fomor/SKILL.md` 的部署流程完成初始化，再继续。

1. **确定指令日**：`<指令日>` = 用户发布迁移指令的那一天（按当前环境的本地日期）。
2. **迁移事件**：读取 `test/home/events/2026-12-07.jsonl` 里的 12 条事件，把每条事件的 `timestamp` 与 `event_id` 的日期部分改写为 `<指令日>`（钟点保持不变；`event_id` 中只有前 8 位日期变化），然后把全部事件写入 `~/.fomor/events/<指令日>.jsonl`：
   - `fingerprint` 不含时间戳，无需改动，也不得改动；
   - 写入前按 `fingerprint` 与用户已有事件去重，重复的演示事件直接跳过，其余与用户已有事件合并；
   - 若 `~/.fomor/events/<指令日>.jsonl` 已存在（用户当天已有真实事件），把演示事件追加到同一文件。
3. **profile 与 config 仅作格式参考**：`test/home/profile.json` 与 `test/home/config.json` 只用于展示格式，**不要覆盖**用户 `~/.fomor/` 里的真实文件。
4. **（可选）挂载 memory 上下文**：把 `test/memory/projects/atlas-site` 复制到 Trae 的 memory 目录（`~/.trae-cn/memory/projects/` 或 `~/.trae/memory/projects/`，按用户实际安装版本）：

   PowerShell：

   ```powershell
   Copy-Item -Recurse test/memory/projects/atlas-site ~/.trae-cn/memory/projects/
   ```

   bash：

   ```bash
   cp -r test/memory/projects/atlas-site ~/.trae-cn/memory/projects/
   ```

   摘要里的 `session_id` 与事件中的 `session_id` 已对齐。跳过这一步时，探索流程会走「基于有限信息」的降级路径，同样能完成一次报告——这正好用于测试上下文缺失时的行为。
5. **迁移完成后必须先询问用户**：「是否开始使用迁移后的数据进行演示？」——得到用户确认后才继续第 4 节的演示流程；用户未确认前，不要执行 prepare、分析与 finish。

（以上 `~` 均指当前环境里用户的家目录，路径形式跟随用户当前所在环境。）

## 4. 开始演示的时序

`prepare` 只分析**过去**的日期：今天的、未来的事件文件都不会被选取。因此有两种开始方式：

### (a) 默认：数据日期 = 指令日，次日分析

迁移当天不做分析。次日的自动化任务（03:00）或次日手动执行 SOP 时，这批事件会被 `prepare` 读取并分析，报告路径为 `~/.fomor/reports/<指令日>.md`。

### (b) 立即演示：把数据改到指令日的前一天

当天就想走完完整流程时，把事件日期改写为**指令日的前一天**：把 `~/.fomor/events/<指令日>.jsonl` 重命名为 `<指令日前一天>.jsonl`，并重写每条事件 `timestamp` 与 `event_id` 的日期部分（fingerprint 仍不变）。随后当天即可执行 prepare → 分析 → 报告 → finish，报告路径为 `~/.fomor/reports/<指令日前一天>.md`。

演示本身按 `skills/fomor/SKILL.md` 的每日探索 SOP 执行。开始前确认 `skills/fomor/packs/frontend.md` 存在：报告应匹配前端 Pack 的分析方向，围绕滚动驱动动画、GSAP 插件的能力边界与更省性能的实现、动效编排与设计令牌、转场与音效参考等主题产出。

## 5. finish 行为与注意事项

- `finish` 按 `prepare` 返回的快照**删除本轮已分析的事件文件**，这是设计行为，不是故障；
- 在真实 `~/.fomor` 上演示后，演示事件会被正常消耗；`test/` 内的原始数据不受影响，可作为模板重复迁移；
- 若指令日已有用户真实事件，它们会与演示事件合并在同一文件，并被本轮分析一并读取（第 3 节的 fingerprint 去重可避免重复事件）；
- `finish` 有快照时效限制（默认 24 小时）：长时间中断后重跑，请重新 `prepare` 生成新的快照。

## 6. 脱敏说明

这是脱敏记录，下列字段已替换为虚构值：

- 项目名：真实项目标识已替换为虚构的「Atlas 个人站点」，原项目名不在此保留；
- `session_id`：统一改为 `sess-demo-a1b2` / `sess-demo-c3d4`；
- `timestamp` 与 `message_summary_time`：全部改为 2026-12-07（示例，迁移时按指令日重写）当天的虚构时间；
- 内部页面名：统一改为「首页 / 作品 / 日志 / 关于」这类通用称呼；
- 文件路径：真实样式与页面文件路径全部移除，只保留相对位置描述；
- 提交哈希：真实提交哈希已丢弃，未保留任何可回溯值；
- memory 摘要（`intent` / `actions` / `outcome` / `learned` 以及 `topics.md`）：均为按提问主题重新整理的虚构内容。

包内不含真实姓名、邮箱、电话、绝对路径或私有链接。用户提问原文按真实主题改写保留，但不含任何身份信息。

## 7. Event 字段与 fingerprint 公式

Event 共 5 个字段（`event_id`、`session_id`、`timestamp`、`user_message`、`fingerprint`），语义见仓库 `skills/fomor/SKILL.md` 的 Step 0.1「读取已采集的用户提问」。其中：

- `event_id` = `evt_` + 时间戳（UTC，格式 `YYYYMMDDHHMMSS`）+ `_` + `sha256(user_message)` 的前 6 位十六进制；
- `fingerprint` = `sha256("trae|" + session_id + "|" + 规范化(user_message))`，规范化指把连续空白压成单个空格、去掉首尾空白、再转小写。

本包中的 `event_id` 与 `fingerprint` 均由脚本按 `scripts/fomor` 源代码中的同一套公式实际计算并复核，不是手工猜测的值；重写日期时只需改 `event_id` 的日期段与 `timestamp`，`fingerprint` 永远不变。

## 8. 目录结构

```text
test/
├── README.md
├── home/
│   ├── config.json
│   ├── profile.json
│   └── events/2026-12-07.jsonl
└── memory/projects/atlas-site/20261207/
    ├── session_memory_sess-demo-a1b2.jsonl
    ├── session_memory_sess-demo-c3d4.jsonl
    └── topics.md
```
