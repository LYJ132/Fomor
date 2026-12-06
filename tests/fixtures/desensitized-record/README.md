# Fomor 脱敏测试记录（Demo Bundle）

这份目录是一套**脱敏后的 Fomor 测试数据**，用来让任何人拿到后，都能独立跑通一次完整的每日探索流程（采集 → 分析 → 报告 → 收尾）。所有内容都是虚构的：项目和会话都属于演示用，不代表任何真实用户或真实工作区。

## 应该提交哪些内容

以下 6 组文件构成一个自包含的测试包，缺一不可：

1. `home/config.json` —— 数据目录配置，固定每天的探索时间（`{"schedule": "03:00"}`）。
2. `home/profile.json` —— 用户的 Disliked 列表，提供分析时需要排除的内容。
3. `home/events/2025-03-18.jsonl` —— 当天采集到的 12 条用户提问，是每日探索的输入。
4. `packs/demo-web.md` —— 一个示例「前端（Demo）」技能包，用来验证 Pack 匹配与专项探索流程。
5. `memory/projects/demo-workspace/20250318/` —— 会话摘要（两个 `session_memory_*.jsonl` 与 `topics.md`），模拟 Trae 的 memory 上下文。
6. `README.md` —— 本说明文件，讲清数据含义与运行步骤。

## 脱敏说明

这是脱敏 fixture，下列字段已替换为虚构值：

- `session_id`：统一改成 `sess-demo-a1b2` / `sess-demo-c3d4`；
- `timestamp` 与 `message_summary_time`：全部改为 2025-03-18 当天的虚构时间；
- 用户提问原文（`user_message`）：改写为虚构的咖啡馆预订页面需求；
- 项目名：统一使用虚构的 `demo-workspace`；
- memory 摘要（`intent` / `actions` / `outcome` / `learned` 以及 `topics.md`）：全部为虚构整理。

包内不含真实姓名、邮箱、电话、绝对路径、私有链接或真实工作区名。

## Event 字段与校验

Event 的 5 个字段（`event_id`、`session_id`、`timestamp`、`user_message`、`fingerprint`）语义见仓库 `skills/fomor/SKILL.md` 的 Step 0.1「读取已采集的用户提问」。其中：

- `event_id` = `evt_` + 时间戳（UTC，格式 `YYYYMMDDHHMMSS`）+ `_` + `sha256(user_message)` 的前 6 位十六进制；
- `fingerprint` = `sha256("trae|" + session_id + "|" + 规范化(user_message))`，规范化指把连续空白压成单个空格、去掉首尾空白、再转小写。

本包中的 `event_id` 与 `fingerprint` 均由脚本按 `scripts/fomor` 源代码公式实际计算并复核，不是手工猜测的值。

## 目录结构

```text
tests/fixtures/desensitized-record/
├── README.md
├── home/
│   ├── config.json
│   ├── profile.json
│   └── events/2025-03-18.jsonl
├── packs/demo-web.md
└── memory/projects/demo-workspace/20250318/
    ├── session_memory_sess-demo-a1b2.jsonl
    ├── session_memory_sess-demo-c3d4.jsonl
    └── topics.md
```

## 运行步骤

> 重要：**不要直接在 fixture 的 `home/` 上运行**。`finish` 会删除已分析的事件文件，所以必须先把 `home/` 复制到临时目录，再用 `FOMOR_HOME` 指向副本。每次重跑都要重新复制。

### 1. 复制 home 到临时目录并设置 FOMOR_HOME

PowerShell：

```powershell
Copy-Item -Recurse tests/fixtures/desensitized-record/home $env:TEMP/fomor-demo-home
$env:FOMOR_HOME = "$env:TEMP/fomor-demo-home"
```

Bash：

```bash
cp -r tests/fixtures/desensitized-record/home /tmp/fomor-demo-home
export FOMOR_HOME=/tmp/fomor-demo-home
```

### 2. 采集：prepare

```bash
python scripts/fomor prepare
```

预期输出的 JSON 中应包含 `"analysis_date": "2025-03-18"` 与 `"event_count": 12`。

（Windows 若 `python` 不可用可改用 `python3`；`prepare` / `status` 也支持用 `--home <目录>` 显式指定数据目录，效果等价于设置 `FOMOR_HOME`。）

### 3. 安装示例 Pack

把 `packs/demo-web.md` 复制到仓库的 `skills/fomor/packs/` 目录：

```bash
cp tests/fixtures/desensitized-record/packs/demo-web.md skills/fomor/packs/
```

这样每日探索的 Step 1 就能读到并尝试匹配这个「前端（Demo）」技能包。

### 4. （可选）挂载 memory 上下文

把本包的 `memory/projects/demo-workspace` 复制到 Trae 的 memory 目录，用来验证能读到会话摘要（复制到临时或真实的 `~/.trae-cn/memory/projects/` 均可）：

```bash
cp -r tests/fixtures/desensitized-record/memory/projects/demo-workspace ~/.trae-cn/memory/projects/
```

摘要里的 `session_id` 必须与事件里的 `session_id` 一致（本包已经对齐）。如果跳过这一步，探索流程会走「基于有限信息」的降级路径，同样可以完成一次报告——这正好用于测试上下文缺失时的行为。

### 5. 执行每日探索并查看报告

按 `skills/fomor/SKILL.md` 的每日探索 SOP 完成分析与写作。报告路径为：

```text
<FOMOR_HOME>/reports/2025-03-18.md
```

### 6. 收尾：finish

报告成功生成并展示后，把 `prepare` 返回的 `snapshot` 原样传回 `finish`：

```bash
printf '%s' '{"snapshot":{...prepare 返回的 snapshot 原文...}}' | python scripts/fomor finish
```

`finish` 会删除本轮已分析的 2025-03-18 事件文件，所以**再次运行前要重新执行第 1 步的复制**。也正因为这一点，fixture 自带的 `home/` 始终保持完整，可反复作为模板使用。
