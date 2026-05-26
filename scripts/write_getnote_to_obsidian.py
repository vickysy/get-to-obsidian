#!/usr/bin/env python3
"""Write GetNote JSON exports into an Obsidian vault."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any


def slugify(value: str, fallback: str = "getnote") -> str:
    value = value.strip()
    value = re.sub(r"[\\/:*?\"<>|#\[\]\n\r\t]+", " ", value)
    value = re.sub(r"\s+", "-", value)
    value = value.strip("-._ ")
    return value[:60] or fallback


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f, parse_int=str)


def find_note_list(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]

    if not isinstance(data, dict):
        return []

    for key in ("results", "notes", "items", "records"):
        value = data.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    for key in ("data", "result", "payload"):
        nested = find_note_list(data.get(key))
        if nested:
            return nested

    for value in data.values():
        nested = find_note_list(value)
        if nested:
            return nested

    return []


def first_text(note: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = note.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            nested = first_text(value, keys)
            if nested:
                return nested
    return ""


def note_title(note: dict[str, Any], index: int) -> str:
    title = first_text(note, ("title", "name", "subject"))
    if title:
        return title
    content = note_content(note)
    return content[:32].strip() or f"无标题笔记 {index + 1}"


def note_content(note: dict[str, Any]) -> str:
    return first_text(
        note,
        (
            "content",
            "plain_text",
            "text",
            "markdown",
            "summary",
            "snippet",
            "description",
            "transcript",
        ),
    )


def note_id(note: dict[str, Any]) -> str:
    value = note.get("id") or note.get("note_id") or note.get("noteId") or note.get("uuid")
    return str(value) if value is not None else ""


def note_time(note: dict[str, Any]) -> str:
    for key in ("created_at", "create_time", "createdTime", "updated_at", "update_time"):
        value = note.get(key)
        if value is not None:
            return str(value)
    return ""


def note_url(note: dict[str, Any]) -> str:
    return first_text(note, ("url", "link_url", "source_url", "link"))


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def resolve_vault(vault_arg: Path | None) -> Path:
    if vault_arg:
        return vault_arg.expanduser().resolve()

    env_value = os.environ.get("OBSIDIAN_VAULT") or os.environ.get("GET_TO_OBSIDIAN_VAULT")
    if env_value:
        return Path(env_value).expanduser().resolve()

    raise SystemExit(
        "Missing Obsidian vault. Pass --vault /path/to/vault or set OBSIDIAN_VAULT."
    )


def choose_target_dir(vault: Path, query: str, mode: str, project_path: str | None) -> Path:
    if project_path:
        return vault / project_path

    lowered = query.lower()
    theory_words = ("理论", "研究", "依据", "zpd", "最近发展区", "认知", "学习科学", "儿童发展")
    project_words = ("书稿", "课程", "产品", "社群", "运营", "项目")

    if mode == "theory" or (mode == "auto" and any(word in lowered for word in theory_words)):
        return vault / "20-wiki-编译知识库" / "理论依据"
    if mode == "project" or (mode == "auto" and any(word in lowered for word in project_words)):
        return vault / "40-projects-项目" / "Get笔记同步" / "研究素材"
    if mode == "raw":
        return vault / "10-raw-原始资料" / "Get笔记"
    return vault / "30-cards-思考卡" / "Get笔记同步"


def rel_no_ext(vault: Path, path: Path) -> str:
    rel = path.relative_to(vault)
    return str(rel.with_suffix(""))


def obsidian_link(vault: Path, path: Path, label: str | None = None) -> str:
    link = rel_no_ext(vault, path)
    if label:
        return f"[[{link}|{label}]]"
    return f"[[{link}]]"


def truncate(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "\n\n……"


def yaml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def write_batch_index(
    batch_index: Path,
    query: str,
    notes: list[dict[str, Any]],
    raw_json_path: Path | None,
    now: datetime,
) -> None:
    lines = [
        "---",
        "source: Get笔记",
        f'query: "{yaml_escape(query)}"',
        f"date: {now.strftime('%Y-%m-%d')}",
        f"note_count: {len(notes)}",
        "---",
        "",
        f"# Get笔记原始同步：{query}",
        "",
        "## 原始文件",
        "",
    ]
    lines.append(f"- `{raw_json_path.name}`" if raw_json_path else "- 本次没有传入原始 JSON 文件。")
    lines.extend(["", "## 命中笔记", ""])

    for index, note in enumerate(notes):
        title = note_title(note, index)
        nid = note_id(note)
        created = note_time(note)
        parts = [f"{index + 1}. {title}"]
        if nid:
            parts.append(f"ID: `{nid}`")
        if created:
            parts.append(f"时间: `{created}`")
        lines.append(" - ".join(parts))

    batch_index.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_curated_note(
    target_file: Path,
    vault: Path,
    query: str,
    notes: list[dict[str, Any]],
    batch_index: Path,
    raw_json_path: Path | None,
    now: datetime,
    excerpt_chars: int,
) -> None:
    lines = [
        "---",
        "source: Get笔记",
        f'query: "{yaml_escape(query)}"',
        f"date: {now.strftime('%Y-%m-%d')}",
        f"note_count: {len(notes)}",
        f'batch: "{yaml_escape(batch_index.parent.name)}"',
        "---",
        "",
        f"# Get笔记同步：{query}",
        "",
        "## 本次同步",
        "",
        f"- 查询主题：{query}",
        f"- 命中数量：{len(notes)}",
        f"- 原始索引：{obsidian_link(vault, batch_index, 'Get笔记原始同步')}",
    ]
    if raw_json_path:
        lines.append(f"- 原始 JSON：`{raw_json_path.relative_to(vault)}`")

    lines.extend(
        [
            "",
            "## 初步判断",
            "",
            "- 这些材料和我当前哪个问题有关：",
            "- 哪些内容可以进入理论依据：",
            "- 哪些内容可以变成项目素材或写作素材：",
            "- 哪些内容还需要回到 Get笔记查看原文：",
            "",
            "## 命中笔记",
            "",
        ]
    )

    for index, note in enumerate(notes):
        title = note_title(note, index)
        content = truncate(note_content(note), excerpt_chars)
        nid = note_id(note)
        created = note_time(note)
        url = note_url(note)

        lines.extend([f"### {index + 1}. {title}", ""])
        if nid:
            lines.append(f"- Get笔记 ID：`{nid}`")
        if created:
            lines.append(f"- 时间：`{created}`")
        if url:
            lines.append(f"- 链接：{url}")
        if nid or created or url:
            lines.append("")
        if content:
            lines.extend(["> [!quote] 原始摘录", ">", *[f"> {line}" for line in content.splitlines()]])
        else:
            lines.append("> [!quote] 原始摘录\n>\n> 此条结果没有可识别的正文，请回到原始 JSON 或 Get笔记查看。")
        lines.append("")

    target_file.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def append_log(vault: Path, query: str, notes_count: int, batch_index: Path, target_file: Path, now: datetime) -> Path:
    log_path = vault / "meta" / "get-to-obsidian-sync-log.md"
    ensure_dir(log_path.parent)
    if not log_path.exists():
        log_path.write_text("# Get笔记到 Obsidian 同步日志\n\n", encoding="utf-8")

    entry = (
        f"- {now.strftime('%Y-%m-%d %H:%M')} | {query} | {notes_count} 条 | "
        f"原始：{obsidian_link(vault, batch_index, '原始索引')} | "
        f"整理：{obsidian_link(vault, target_file, '同步整理卡')}\n"
    )
    with log_path.open("a", encoding="utf-8") as f:
        f.write(entry)
    return log_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Write GetNote JSON into Obsidian.")
    parser.add_argument("--query", required=True, help="同步主题、知识库名或时间范围")
    parser.add_argument("--source-json", type=Path, help="Get笔记 MCP/CLI 导出的 JSON 文件")
    parser.add_argument("--vault", type=Path, help="Obsidian vault 路径；也可用 OBSIDIAN_VAULT")
    parser.add_argument(
        "--mode",
        choices=("auto", "card", "theory", "project", "raw"),
        default="auto",
        help="目标层级；默认按主题自动判断",
    )
    parser.add_argument("--project-path", help="相对 vault 根目录的项目素材目录")
    parser.add_argument("--title", help="输出文件标题；默认使用查询主题")
    parser.add_argument("--excerpt-chars", type=int, default=1200, help="每条笔记写入整理卡的最大字数")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    now = datetime.now()
    vault = resolve_vault(args.vault)
    query_slug = slugify(args.query)
    batch_slug = f"{now.strftime('%Y-%m-%d')}-{query_slug}"

    raw_dir = vault / "10-raw-原始资料" / "Get笔记" / batch_slug
    ensure_dir(raw_dir)

    data: Any = {}
    raw_json_path: Path | None = None
    if args.source_json:
        data = load_json(args.source_json)
        raw_json_path = raw_dir / "getnote-results.json"
        shutil.copyfile(args.source_json, raw_json_path)

    notes = find_note_list(data)
    batch_index = raw_dir / f"{batch_slug}-原始索引.md"
    write_batch_index(batch_index, args.query, notes, raw_json_path, now)

    target_dir = choose_target_dir(vault, args.query, args.mode, args.project_path)
    ensure_dir(target_dir)
    output_title = args.title or f"{now.strftime('%Y-%m-%d')}-{query_slug}"
    target_file = target_dir / f"{slugify(output_title)}.md"
    write_curated_note(target_file, vault, args.query, notes, batch_index, raw_json_path, now, args.excerpt_chars)

    log_path = append_log(vault, args.query, len(notes), batch_index, target_file, now)

    print(f"raw_dir={raw_dir}")
    print(f"batch_index={batch_index}")
    print(f"target_file={target_file}")
    print(f"log={log_path}")
    print(f"note_count={len(notes)}")


if __name__ == "__main__":
    main()
