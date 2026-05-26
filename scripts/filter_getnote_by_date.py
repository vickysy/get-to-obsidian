#!/usr/bin/env python3
"""Filter GetNote JSON exports by created time."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, time
from pathlib import Path
from typing import Any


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
    return []


def parse_bound(value: str, is_end: bool) -> datetime:
    value = value.strip()
    if len(value) == 10:
        day = datetime.strptime(value, "%Y-%m-%d").date()
        return datetime.combine(day, time.max if is_end else time.min)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt)
        except ValueError:
            pass
    raise SystemExit(f"Unsupported date format: {value}")


def note_datetime(note: dict[str, Any]) -> datetime | None:
    for key in ("created_at", "create_time", "createdTime", "updated_at", "update_time"):
        value = note.get(key)
        if value is None:
            continue
        text = str(value).strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(text[:19], fmt)
            except ValueError:
                pass
    return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Filter GetNote JSON by date range.")
    parser.add_argument("--source-json", type=Path, required=True, help="Get笔记 JSON 文件")
    parser.add_argument("--start", required=True, help="开始时间，如 2026-05-25")
    parser.add_argument("--end", required=True, help="结束时间，如 2026-05-31")
    parser.add_argument("--out", type=Path, required=True, help="筛选后的输出 JSON")
    parser.add_argument("--timezone", default="local", help="仅写入元数据，不做时区转换")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = load_json(args.source_json)
    notes = find_note_list(data)
    start = parse_bound(args.start, is_end=False)
    end = parse_bound(args.end, is_end=True)

    filtered: list[dict[str, Any]] = []
    skipped_without_time = 0
    for note in notes:
        dt = note_datetime(note)
        if dt is None:
            skipped_without_time += 1
            continue
        if start <= dt <= end:
            filtered.append(note)

    output = {
        "success": True,
        "data": {
            "notes": filtered,
            "source_total": len(notes),
            "filtered_total": len(filtered),
            "skipped_without_time": skipped_without_time,
            "start": start.strftime("%Y-%m-%d %H:%M:%S"),
            "end": end.strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": args.timezone,
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"filtered_total={len(filtered)}")
    print(f"out={args.out}")


if __name__ == "__main__":
    main()
