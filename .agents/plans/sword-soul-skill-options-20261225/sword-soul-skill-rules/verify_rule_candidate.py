#!/usr/bin/env python3
"""Validate isolated Sword Soul skill candidate JSON files against project rules.
No formal Config files are read or changed; this is a preflight checker for candidate drafts.
"""
from __future__ import annotations
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT / "rule-candidate.schema.json"


def fail(msg: str) -> int:
    print(f"FAIL: {msg}")
    return 1


def check_candidate(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{path}: invalid JSON: {exc}"]
    if not isinstance(data, dict):
        return [f"{path}: root must be object"]
    required = ["skillId", "name", "awakeningExcluded", "placeholder", "kind", "target", "facing", "segments", "events", "resourceHook", "sources", "limitations"]
    for key in required:
        if key not in data:
            errors.append(f"{path}: missing {key}")
    if data.get("awakeningExcluded") is not True:
        errors.append(f"{path}: awakeningExcluded must be true")
    segments = data.get("segments", [])
    if isinstance(segments, list):
        indices = [s.get("index") for s in segments if isinstance(s, dict)]
        if indices != list(range(1, len(indices) + 1)):
            errors.append(f"{path}: segment indices must be continuous from 1")
        if segments and segments[-1].get("chain") != "end":
            errors.append(f"{path}: last segment chain must be end")
        if any(s.get("chain") == "end" for s in segments[:-1]):
            errors.append(f"{path}: only last segment may have chain=end")
    events = data.get("events", [])
    segment_indices = set(i for i in [s.get("index") for s in segments if isinstance(s, dict)])
    seen: set[tuple[int, int]] = set()
    if isinstance(events, list):
        for event in events:
            if not isinstance(event, dict):
                errors.append(f"{path}: event must be object")
                continue
            key = (event.get("segmentIndex"), event.get("index"))
            if key in seen:
                errors.append(f"{path}: duplicate event index {key}")
            seen.add(key)
            if event.get("segmentIndex") not in segment_indices:
                errors.append(f"{path}: event references missing segment {event.get('segmentIndex')}")
            at = event.get("at")
            if not isinstance(at, (int, float)) or not 0 <= at <= 1:
                errors.append(f"{path}: event at must be in [0,1]")
            if event.get("type") == "hitbox":
                if event.get("shape") not in {"rect", "circle"}:
                    errors.append(f"{path}: hitbox shape must be rect/circle")
                for field in ("sizeW", "sizeH"):
                    if not isinstance(event.get(field), (int, float)) or event[field] <= 0:
                        errors.append(f"{path}: hitbox {field} must be > 0")
    return errors


def main(argv: list[str]) -> int:
    if not SCHEMA_PATH.exists():
        return fail("schema missing")
    paths = [Path(arg) for arg in argv[1:]]
    if not paths:
        print(f"PASS: schema present ({SCHEMA_PATH.name}); no candidate files supplied")
        return 0
    errors = [err for path in paths for err in check_candidate(path)]
    if errors:
        for err in errors:
            print(f"FAIL: {err}")
        return 1
    print(f"PASS: {len(paths)} candidate file(s) satisfy isolated rule checks")
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
