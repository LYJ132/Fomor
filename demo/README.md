# Atlas 个人站点 · Fomor 脱敏演示记录

这是一份用于测试与演示的脱敏记录：素材取自一次真实前端构建历史（2026-11-28 至 2026-12-04 的个人站点构建过程），其中项目名与所有标识已替换为虚构的「Atlas 个人站点」，仅保留可复现的提问主题与工作节奏。

## 1. 位置说明

本目录位于项目**顶层** `demo/`，**不在** `tests/` 下，也不属于任何自动化测试夹具。本包**不包含 Pack 文件**；演示时请直接使用仓库自带的 `skills/fomor/packs/frontend.md`，不要为本演示另加 Pack。

## 2. 应该提交哪些内容

以下 7 个文件构成一份自包含的演示记录，缺一不可（不含 Pack）：

1. `demo/home/events/2026-12-02.jsonl` —— 当天采集到的 12 条用户提问，是每日探索的输入。
2. `demo/home/profile.json` —— 用户的 Dislikes 列表，提供分析时需要回避的内容。
3. `demo/home/config.json` —— 数据目录配置，固定每天的探索时间（`{"schedule": "03:00"}`）。
4. `demo/memory/projects/atlas-site/20261202/session_memory_sess-demo-a1b2.jsonl` —— 第一个会话的摘要（6 条），模拟 Trae 的 memory 上下文。
5. `demo/memory/projects/atlas-site/20261202/session_memory_sess-demo-c3d4.jsonl` —— 第二个会话的摘要（6 条），同样用于提供上下文。
6. `demo/memory/projects/atlas-site/20261202/topics.md` —— 两个会话的主题汇总，各一段。
7. `demo/README.md` —— 本说明文件，讲清数据含义与运行步骤。

## 3. 脱敏说明

这是脱敏记录，下列字段已替换为虚构值：

- 项目名：真实项目标识已替换为虚构的「Atlas 个人站点」，原项目名不在此保留；
- `session_id`：统一改为 `sess-demo-a1b2` / `sess-demo-c3d4`；
- `timestamp` 与 `message_summary_time`：全部改为 2026-12-02 当天的虚构时间；
- 内部页面名：统一改为「首页 / 作品 / 日志 / 关于」这类通用称呼；
- 文件路径：真实样式与页面文件路径全部移除，只保留相对位置描述；
- 提交哈希：真实提交哈希已丢弃，未保留任何可回溯值；
- memory 摘要（`intent` / `actions` / `outcome` / `learned` 以及 `topics.md`）：均为按提问主题重新整理的虚构内容。

包内不含真实姓名、邮箱、电话、绝对路径或私有链接。用户提问原文按真实主题改写保留，但不含任何身份信息。

## 4. Event 字段与 fingerprint 公式

Event 共 5 个字段（`event_id`、`session_id`、`timestamp`、`user_message`、`fingerprint`），语义见仓库 `skills/fomor/SKILL.md` 的 Step 0.1「读取已采集的用户提问」。其中：

- `event_id` = `evt_` + 时间戳（UTC，格式 `YYYYMMDDHHMMSS`）+ `_` + `sha256(user_message)` 的前 6 位十六进制；
- `fingerprint` = `sha256("trae|" + session_id + "|" + 规范化(user_message))`，规范化指把连续空白压成单个空格、去掉首尾空白、再转小写。

本包中的 `event_id` 与 `fingerprint` 均由脚本按 `scripts/fomor` 源代码中的同一套公式实际计算并复核，不是手工猜测的值。

## 5. 目录结构

```text
demo/
├── README.md
├── home/
│   ├── config.json
│   ├── profile.json
│   └── events/2026-12-02.jsonl
└── memory/projects/atlas-site/20261202/
    ├── session_memory_sess-demo-a1b2.jsonl
    ├── session_memory_sess-demo-c3d4.jsonl
    └── topics.md
```

## 6. 运行步骤

> 重要：**不要直接在 `demo/home` 上运行**。`finish` 会删除已分析的事件文件，所以必须先把 `demo/home` 复制到临时目录，再用 `FOMOR_HOME` 指向副本。每次重跑都要重新复制。

### 6.1 复制 home 到临时目录并设置 FOMOR_HOME

PowerShell：

```powershell
Copy-Item -Recurse demo/home $env:TEMP/fomor-demo-home
$env:FOMOR_HOME = "$env:TEMP/fomor-demo-home"
```

Bash：

```bash
cp -r demo/home /tmp/fomor-demo-home
export FOMOR_HOME=/tmp/fomor-demo-home
```

### 6.2 采集：prepare

```bash
python scripts/fomor prepare
```

预期输出的 JSON 中应包含 `"analysis_date": "2026-12-02"` 与 `"event_count": 12`。

（Windows 若 `python` 不可用可改用 `python3`；`prepare` / `status` 也支持用 `--home <目录>` 显式指定数据目录，效果等价于设置 `FOMOR_HOME`。）

### 6.3 确认前端 Pack 存在

本演示**不另附 Pack**，直接依赖仓库自带的前端技能包。请确认该文件存在：

```text
skills/fomor/packs/frontend.md
```

若缺失，每日探索的 Step 1 将无法匹配到 Pack，也就无法进入后续分析。

### 6.4 （可选）挂载 memory 上下文

把 `demo/memory` 下的 `atlas-site` 复制到 Trae 的 memory 目录，用来验证能读到会话摘要：

```bash
cp -r demo/memory/projects/atlas-site ~/.trae-cn/memory/projects/
```

摘要里的 `session_id` 与事件中的 `session_id` 已对齐。如果跳过这一步，探索流程会走「基于有限信息」的降级路径，同样可以完成一次报告——这正好用于测试上下文缺失时的行为。

### 6.5 执行每日探索并查看报告

按 `skills/fomor/SKILL.md` 的每日探索 SOP 完成分析与写作。报告路径为：

```text
<FOMOR_HOME>/reports/2026-12-02.md
```

### 6.6 收尾：finish

报告成功生成并展示后，把 `prepare` 返回的 `snapshot` 原样传回 `finish`：

```bash
printf '%s' '{"snapshot":{...prepare 返回的 snapshot 原文...}}' | python scripts/fomor finish
```

`finish` 会删除本轮已分析的 2026-12-02 事件文件，所以**再次运行前要重新执行 6.1 的复制**。也正因为这一点，`demo/home` 始终保持完整，可反复作为模板使用。

## 7. 预期演示效果

报告应匹配 `skills/fomor/packs/frontend.md` 的前端分析方向，围绕以下主题产出：

- 滚动驱动动画（ScrollTrigger 与平滑滚动的分工、性能取舍）；
- GSAP 系列插件的能力边界与更省性能的实现路径；
- 动效编排与设计令牌（缓动曲线、位移尺度、选中态的一致性）；
- 转场与音效参考等可延展的方向。

当 `prepare` 的 `analysis_date` 能匹配到 Pack 时，才会进入对应的专项探索；**没有匹配 Pack 时不会执行 `finish`**，事件会被保留到下一次分析。

## 8. 备注

- 不要在真实的 `~/.fomor` 上直接运行本演示，以免污染个人数据；始终用 `FOMOR_HOME` 指向临时副本。
- 如需在 WSL 中演示，同样用 `FOMOR_HOME` 指向临时副本后再执行 `prepare` / `finish`。
- `finish` 有快照时效限制（默认 24 小时）：长时间中断后重跑，请重新 `prepare` 生成新的快照。
