"""Copy the isolated audio join candidate into another private review folder.

This script deliberately refuses destinations outside .agents/tmp/m4-play-audio-join/
and never writes to the formal Unity project or the frozen ZIP.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
PRIVATE_ROOT = (ROOT / ".agents" / "tmp" / "m4-play-audio-join").resolve()
SOURCE_CANDIDATE = PRIVATE_ROOT / "Candidate"
SOURCE_PLAYER = PRIVATE_ROOT / "Player"


def inside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--destination",
        default=str(PRIVATE_ROOT / "Applied"),
        help="private destination under .agents/tmp/m4-play-audio-join/",
    )
    parser.add_argument("--with-player", action="store_true", help="copy the frozen Player folder too")
    args = parser.parse_args()

    destination = Path(args.destination).resolve()
    if not inside(destination, PRIVATE_ROOT):
        raise SystemExit(f"refusing destination outside private root: {destination}")
    if not SOURCE_CANDIDATE.is_dir():
        raise SystemExit(f"missing candidate: {SOURCE_CANDIDATE}")
    if args.with_player and not SOURCE_PLAYER.is_dir():
        raise SystemExit(f"missing private Player baseline: {SOURCE_PLAYER}")

    destination.mkdir(parents=True, exist_ok=True)
    candidate_destination = destination / "Candidate"
    shutil.copytree(SOURCE_CANDIDATE, candidate_destination, dirs_exist_ok=True)
    copied = [str(p.relative_to(destination)) for p in candidate_destination.rglob("*") if p.is_file()]

    if args.with_player:
        player_destination = destination / "Player"
        shutil.copytree(SOURCE_PLAYER, player_destination, dirs_exist_ok=True)
        copied.extend(str(p.relative_to(destination)) for p in player_destination.rglob("*") if p.is_file())

    manifest = {
        "source": str(SOURCE_CANDIDATE),
        "destination": str(destination),
        "with_player": args.with_player,
        "files": sorted(copied),
        "candidate_sha256": {
            str(p.relative_to(candidate_destination)): sha256(p)
            for p in candidate_destination.rglob("*") if p.is_file()
        },
        "formal_project_modified": False,
        "frozen_zip_modified": False,
    }
    (destination / "apply-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "PASS", "destination": str(destination), "files": len(copied)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
