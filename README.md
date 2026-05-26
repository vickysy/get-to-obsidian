# Get笔记到 Obsidian

一个 Codex / Agent skill：把 Get笔记里的主题笔记、最近笔记、知识库导出结果整理进 Obsidian。

它不是“全量搬家工具”，而是一个可追溯的整理工作流：

```text
Get笔记原始材料 -> 原始 JSON 留痕 -> Obsidian 整理卡 -> 后续人工判断
```

## 适合谁

- 用 Get笔记记录语音、会议、想法、资料的人。
- 用 Obsidian 做第二大脑的人。
- 想让 AI Agent 帮自己定期整理笔记，但又不想丢失原始证据的人。

## 安装

把本目录复制到 Codex skills 目录：

```bash
mkdir -p ~/.codex/skills
cp -R get-to-obsidian ~/.codex/skills/get-to-obsidian
```

或者在支持 skills 的 Agent 工具中，把 `SKILL.md` 作为 skill 描述文件导入。

## 前置条件

安装并登录 Get笔记 CLI：

```bash
getnote auth login
getnote notes --limit 5 -o json
```

设置 Obsidian vault 路径：

```bash
export OBSIDIAN_VAULT="$HOME/Documents/MySecondBrain"
```

也可以每次运行脚本时传入 `--vault /path/to/vault`。

## 快速使用

按主题同步：

```bash
getnote search '认知科学' --limit 20 -o json > /tmp/getnote-results.json

python3 scripts/write_getnote_to_obsidian.py \
  --query '认知科学' \
  --source-json /tmp/getnote-results.json \
  --mode theory
```

同步最近全部笔记后筛选本周：

```bash
getnote notes --all -o json > /tmp/getnote-all.json

python3 scripts/filter_getnote_by_date.py \
  --source-json /tmp/getnote-all.json \
  --start 2026-05-25 \
  --end 2026-05-31 \
  --out /tmp/getnote-week.json

python3 scripts/write_getnote_to_obsidian.py \
  --query '本周 Get笔记' \
  --source-json /tmp/getnote-week.json \
  --mode card
```

同步某个知识库：

```bash
getnote kb '知识库编号' --all -o json > /tmp/getnote-kb.json

python3 scripts/write_getnote_to_obsidian.py \
  --query '某知识库同步' \
  --source-json /tmp/getnote-kb.json \
  --mode project
```

## 默认目录

脚本会在 Obsidian vault 中创建：

```text
10-raw-原始资料/Get笔记/YYYY-MM-DD-主题/
30-cards-思考卡/Get笔记同步/
20-wiki-编译知识库/理论依据/
40-projects-项目/Get笔记同步/研究素材/
meta/get-to-obsidian-sync-log.md
```

如果你的 vault 不使用这些中文目录，也可以先用默认结构跑通，再按自己的知识库结构调整脚本里的 `choose_target_dir`。

## 隐私原则

- 不默认全量同步。
- 原始 JSON 只写入你的本地 Obsidian。
- 不上传笔记内容。
- 发布到 GitHub 前，不要提交 `/tmp` 导出的真实 JSON。
- 示例文件在 `examples/`，只放虚构数据。

## 文件说明

```text
SKILL.md
agents/openai.yaml
scripts/write_getnote_to_obsidian.py
scripts/filter_getnote_by_date.py
examples/getnote-results.example.json
LICENSE
README.md
```

## 开源许可

MIT License。
