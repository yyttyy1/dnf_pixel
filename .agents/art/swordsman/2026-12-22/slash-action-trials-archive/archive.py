"""Create an in-place trial archive manifest, or verify it without changing files.

Run with --create once to freeze metadata. The default operation is read-only.
Do not rerun preview generators in a frozen revision; create a new trial instead.
"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import argparse
import ast
import hashlib
import json

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
ART = HERE.parent
MANIFEST = HERE / "manifest.json"
BUNDLES = {
    "nb3-iaido-pilot-v1": {
        "outcome": "REJECTED_ACTION_TEST",
        "reason": "默认替代模型而非nb3原模型实测；身体近站姿、剑光关系错误和跨格，用户已否定。",
    },
    "iaido-substitute-v2-no-vfx": {
        "outcome": "REJECTED_ACTION_TEST",
        "reason": "去掉剑光后动作和透视仍失败，用户评价十分糟糕；疑似多余剑柄、跨格及身份漂移。",
    },
    "dnf-pose-guided-strike-v1": {
        "outcome": "REJECTED_WRONG_TWO_HANDED_GRIP",
        "reason": "助手误把双手挥砍读成单手伸剑，并把错误写入生成指令；不得作为动作锚点。",
    },
    "dnf-twohand-slash-keypose-v2": {
        "outcome": "REVIEW_ONLY_NOT_APPROVED",
        "reason": "双手同柄基本成立，但肩腰扭转/前倾不足、服装比例漂移；用户同意继续试作不等于正式验收。",
    },
    "dnf-twohand-slash-sequence-v1": {
        "outcome": "NOT_APPROVED_MISSING_LEFT_SIDE_WINDUP",
        "reason": "六帧连续性不足，缺双手从角色自身左侧约90度持剑的大幅起手；第4格剑尖跨界，派生仅隔离第5格7像素污染。",
    },
    "dnf-twohand-slash-sequence-v2": {
        "outcome": "REJECTED_INSUFFICIENT_LEFT_90_DEGREE_WINDUP",
        "reason": "补成七帧仍只是向画面左边挪握柄，未建立角色自身左侧约90度的大幅持剑起手、肩腰扭转和横扫轨迹；用户再次纠正。",
    },
}
BASELINE_PATHS = [
    *[f"Assets/Art/Characters/Swordsman/IdleV2/hero_idle_{index}.png" for index in range(6)],
    "Assets/Art/Characters/Swordsman/Hero.prefab",
    "Assets/Art/Characters/Swordsman/HeroIdle.anim",
    "Assets/Scenes/HeroPreview.unity",
    "Assets/Scripts/Characters/HeroIdle.cs",
]


def record(path):
    data = path.read_bytes()
    return {
        "path": path.relative_to(PROJECT).as_posix(),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def bundle_files(folder):
    return sorted(path for path in folder.rglob("*")
                  if path.is_file() and "__pycache__" not in path.parts
                  and path.suffix != ".pyc"
                  and not path.name.endswith((".miora", ".miora.meta")))


def create():
    if MANIFEST.exists():
        raise SystemExit("Manifest already exists; verify it or make a new archive version.")
    bundles = []
    for name, classification in BUNDLES.items():
        folder = ART / name
        if not folder.is_dir():
            raise SystemExit(f"Missing trial directory: {name}")
        result_path = folder / "test_result.json"
        result = json.loads(result_path.read_text(encoding="utf-8"))
        paths = bundle_files(folder)
        for path in paths:
            if path.suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"))
            elif path.suffix == ".py":
                ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
            elif path.suffix not in {".png", ".gif"}:
                raise SystemExit(f"Unexpected file type: {path}")
        files = [record(path) for path in paths]
        bundles.append({
            "directory": folder.relative_to(PROJECT).as_posix(),
            **classification,
            "recorded_trial_status": result["status"],
            "approved_for_production": False,
            "unity_integrated": False,
            "files_count": len(files),
            "bytes": sum(item["bytes"] for item in files),
            "files": files,
        })
    manifest = {
        "schema_version": 1,
        "status": "ARCHIVED_UNAPPROVED_TRIALS_NOT_PRODUCTION_ASSETS",
        "archived_at": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
        "user_request": "归档，git提交；本地commit并推送origin/master。",
        "archive_method": "在原试作目录原位冻结，以本清单SHA-256和本次Git版本标识；不重复复制54MB素材，不删除或改写原图。",
        "approval_boundary": "归档与提交仅保存试作和失败证据，不代表挥砍动作通过；不更换已认可的六帧Idle。",
        "required_motion": "面向攻击方向，从角色自身左侧约90度的位置双手握同一剑柄起手，由明显肩腰扭转带动大幅横向挥砍；不是剑尖指左、胸前抱剑或向前送剑。",
        "reference_order_scope": "只有用户提供的那张六缩略图按右至左理解；当前六/七帧输出维持各自记录顺序。",
        "character_vfx_boundary": "角色和实体剑与Skill剑光/剑气/残影分离。历史含特效失败稿只作为淘汰证据。",
        "generation_provenance": "所有本次新增原图都是AI生成试作；前两版实际hy-image-3.5替代模型，后四版服务未返回具体模型名称。不是PixelLab/RetroDiffusion/NanoBanana的成功实测。",
        "external_references": {
            "policy": "不复制外部DNF截图、裁图或用户视频到Git；只保留来源文字。",
            "screenshot": "C:/Users/Administrator/.workbuddy/clipboard-images/clipboard-2026-12-22T08-30-16-800Z-c57d6ced.png",
            "video": "C:/Users/Administrator/Downloads/QQ20261222-150345.mp4",
            "excluded_local_reference_directory": ".agents/tmp/dnf-pose-guided-strike-v1/",
        },
        "exclusions": [
            "第三方原游戏截图、视频及其裁图",
            ".agents/tmp、.agents/tools、.agents/backups和Python缓存",
            "凭据、生成服务令牌及本机配置",
            "未下载或未验证的开源素材包，不冒称已入库",
        ],
        "bundles_count": len(bundles),
        "trial_files_count": sum(bundle["files_count"] for bundle in bundles),
        "trial_bytes": sum(bundle["bytes"] for bundle in bundles),
        "bundles": bundles,
        "archive_support_files": [record(Path(__file__).resolve())],
        "unchanged_production_baseline": [record(PROJECT / path) for path in BASELINE_PATHS],
        "validation_boundary": "内容哈希/JSON/Python语法和预览结构可核验；这些不能证明动作质量、真实分层、授权审查或Unity运行已经通过。",
        "resume_gate": "若用户以后要求继续，应先核准大幅左侧90度双手起手单帧，再处理横扫过渡；不自动生图、重抽、扩帧或恢复旧三工具测试。",
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = []
    for bundle in manifest["bundles"]:
        expected = {entry["path"] for entry in bundle["files"]}
        actual = {path.relative_to(PROJECT).as_posix()
                  for path in bundle_files(PROJECT / bundle["directory"])}
        if expected != actual:
            raise SystemExit(f"Trial inventory changed: {bundle['directory']}")
        entries.extend(bundle["files"])
    entries.extend(manifest["archive_support_files"])
    entries.extend(manifest["unchanged_production_baseline"])
    for expected in entries:
        path = PROJECT / expected["path"]
        if not path.is_file() or record(path) != expected:
            raise SystemExit(f"Archive or unchanged baseline mismatch: {expected['path']}")
    print(json.dumps({
        "status": "VERIFIED",
        "bundles": manifest["bundles_count"],
        "trial_files": manifest["trial_files_count"],
        "trial_bytes": manifest["trial_bytes"],
        "support_files_verified": len(manifest["archive_support_files"]),
        "unchanged_production_files_verified": len(manifest["unchanged_production_baseline"]),
        "manifest": MANIFEST.relative_to(PROJECT).as_posix(),
        "production_approved": False,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true", help="Create a manifest only when none exists")
    args = parser.parse_args()
    if args.create:
        create()
    verify()
