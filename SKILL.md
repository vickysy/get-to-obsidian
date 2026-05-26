---
name: get-to-obsidian
description: "把 Get笔记 中指定主题、时间范围或知识库导出结果同步到 Obsidian。适用于用户说“获取 Get笔记并存到 Obsidian”“同步本周笔记”“把某主题笔记放进第二大脑”。"
---

# Get笔记到 Obsidian

这个 skill 的目标不是把 Get笔记整库搬进 Obsidian，而是把笔记变成可追溯、可整理、可复用的知识资产。

> Get笔记原始材料 -> 原始证据留痕 -> Obsidian 分层归档 -> 思考卡 / 理论依据 / 项目素材

## 前置条件

使用者需要先准备好：

- 已安装并登录 Get笔记 CLI，或已经从 Get笔记导出 JSON。
- 一个 Obsidian vault 路径。
- 设置环境变量 `OBSIDIAN_VAULT`，或每次运行脚本时传入 `--vault`。

示例：

```bash
export OBSIDIAN_VAULT="$HOME/Documents/MySecondBrain"
```

## 触发方式

当用户说下面这些话时，调用本 skill：

- “获取 Get笔记里关于某某的笔记，存到 Obsidian”
- “同步本周 Get笔记”
- “把某个 Get笔记知识库导入第二大脑”
- “把 Get笔记搜索结果整理成 Obsidian 卡片”
- “每天/每周自动同步 Get笔记到 Obsidian”

## 工作流

### 1. 确认同步范围

不要默认全量同步。先确认用户要同步的是：

- 一个主题关键词；
- 一个知识库；
- 一个时间范围；
- 最近若干条；
- 或明确要求全量同步。

如果用户只说“同步 Get笔记”，先问范围，避免把私人笔记全部搬出来。

### 2. 读取 Get笔记

优先使用 Get笔记 MCP 或本地 CLI。CLI 常见命令：

```bash
getnote search '主题关键词' --limit 20 -o json > /tmp/getnote-results.json
getnote notes --all -o json > /tmp/getnote-all.json
getnote kb '知识库编号' --all -o json > /tmp/getnote-kb.json
```

按日期筛选：

```bash
python3 scripts/filter_getnote_by_date.py \
  --source-json /tmp/getnote-all.json \
  --start 2026-05-25 \
  --end 2026-05-31 \
  --out /tmp/getnote-week.json
```

### 3. 保存到 Obsidian

用脚本把 JSON 写入 Obsidian：

```bash
python3 scripts/write_getnote_to_obsidian.py \
  --query '认知科学' \
  --source-json /tmp/getnote-results.json \
  --mode theory
```

如果没有设置 `OBSIDIAN_VAULT`，则传入：

```bash
python3 scripts/write_getnote_to_obsidian.py \
  --query '本周 Get笔记' \
  --source-json /tmp/getnote-week.json \
  --vault /path/to/your/obsidian-vault \
  --mode card
```

## 默认写入结构

脚本默认写入以下结构：

```text
10-raw-原始资料/Get笔记/YYYY-MM-DD-主题/
20-wiki-编译知识库/理论依据/
30-cards-思考卡/Get笔记同步/
40-projects-项目/Get笔记同步/研究素材/
meta/get-to-obsidian-sync-log.md
```

路由规则：

- `raw`：只保存原始证据和索引。
- `card`：进入思考卡。
- `theory`：进入理论依据。
- `project`：进入项目素材。
- `auto`：根据关键词粗略判断，不能替代人的整理判断。

## 整理原则

- 原始 JSON 必须保留，不覆盖、不改写。
- 笔记编号按字符串处理，避免长编号被截断。
- 原始资料、AI 整理、人的判断要分层，不要混成一篇。
- 全量同步必须得到用户明确要求。
- 自动化任务要写明同步范围、时间、目标目录和输出格式。

## 完成后回复用户

每次完成后告诉用户：

- 同步范围和命中数量；
- 原始证据目录；
- 整理卡路径；
- 同步日志路径；
- 哪些内容建议继续拆成理论卡、项目素材或思考卡。
