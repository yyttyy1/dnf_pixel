"""Exercise the CLI using synthetic files only, below a new per-run directory."""

import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import warnings
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[2] / "tmp/v1-distribution-check"
MANAGED = "Campaign_Data/Managed/Assembly-CSharp.dll"
RUNTIME = "MonoBleedingEdge/EmbedRuntime/mono-2.0-bdwgc.dll"
FILES = {name: b"synthetic, not executable" for name in (
    "Campaign.exe", "UnityPlayer.dll", "Campaign_Data/boot.config",
    "Campaign_Data/globalgamemanagers", MANAGED, RUNTIME, "玩法说明.txt",
    "Campaign_Data/StreamingAssets/地图 范例.txt",
)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def listing(files):
    return "".join(f"{sha(body)}  {path}\r\n" for path, body in files.items())


def write_tree(target, files, folder="Player"):
    for name, body in files.items():
        item = target / folder / name
        item.parent.mkdir(parents=True, exist_ok=True)
        item.write_bytes(body)


def write_zip(target, files, extras=()):
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as zipfile_out:
        for name, body in files.items():
            zipfile_out.writestr("Player/" + name, body)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Duplicate name:.*")
            for name in extras:
                zipfile_out.writestr(name.replace("\\", "~") if isinstance(name, str) else name, b"extra")
    # On Windows ZipInfo converts backslashes to slashes while writing. Preserve
    # the exact malformed spelling in both local and central headers.
    for name in extras:
        if isinstance(name, str) and "\\" in name:
            before = name.replace("\\", "~").encode()
            raw = target.read_bytes()
            if raw.count(before) != 2:
                raise AssertionError("unexpected ZIP name count")
            target.write_bytes(raw.replace(before, name.encode()))
    target.with_suffix(".sha256").write_bytes(listing({target.name: target.read_bytes()}).encode())


def main():
    TEMP.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=TEMP, prefix="run-"))
    print(run)
    cases = []

    def verify(title, target, manifest, code="PASS", *args):
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", HERE / "check.py",
                                 target, "--manifest", manifest, "--json", *args],
                                encoding="utf-8", capture_output=True)
        if result.stderr:
            raise AssertionError((title, result.stderr))
        report = json.loads(result.stdout)
        found = {error["code"] for error in report["errors"]}
        if (result.returncode != int(code != "PASS") or report["ok"] != (code == "PASS")
                or (code != "PASS" and code not in found)
                or (code == "PASS" and report["verified"] != report["expected"])):
            raise AssertionError((title, report))
        cases.append({"case": title, "exit": result.returncode, "report": report})
        print(f"{len(cases):02d} {title}: {code}")

    manifest = run / "Player.sha256"
    manifest.write_bytes(listing(FILES).encode())
    deep = run / ("含空格 的远征手记" * 10) / ("中文 长路径测试" * 10) / ("第 三层" * 10)
    if os.name == "nt":
        deep = Path("\\\\?\\" + str(deep))
    extracted = deep / "完整解压"
    write_tree(extracted, FILES)
    archive = deep / "游戏 试玩.zip"
    write_zip(archive, FILES)
    plain_tree = str(extracted).removeprefix("\\\\?\\")
    plain_zip = str(archive).removeprefix("\\\\?\\")
    longest = len(str(Path(plain_tree) / "Player" / RUNTIME).encode("utf-16-le")) // 2
    if min(len(plain_zip), longest) <= 260:
        raise AssertionError("fixture must really exceed 260 characters")
    print("ZIP / DLL length (UTF-16):", len(plain_zip), longest)
    verify("long directory", plain_tree, manifest, "PASS", "--require", "玩法说明.txt")
    verify("long ZIP", plain_zip, manifest, "PASS", "--manifest-sha256", sha(manifest.read_bytes()))
    verify("bad manifest pin", archive, manifest, "MANIFEST_HASH", "--manifest-sha256", "0" * 64)
    verify("missing required guide", archive, manifest, "REQUIRED_UNLISTED", "--require", "发布须知.txt")
    verify("missing package", run / "absent", manifest, "PACKAGE_READ")
    verify("missing manifest", archive, run / "absent", "MANIFEST_FORMAT_OR_READ")

    for title, change, code in [
        ("missing data", {"玩法说明.txt": None}, "MISSING"),
        ("missing launcher", {"Campaign.exe": None}, "REQUIRED_MISSING"),
        ("missing library", {"UnityPlayer.dll": None}, "REQUIRED_MISSING"),
        ("changed same size", {MANAGED: b"?" * len(FILES[MANAGED])}, "FILE_HASH"),
        ("unexpected file", {"Campaign_Data/other.data": b"extra"}, "EXTRA"),
        ("save folder", {"CampaignProfile/save.json": b"fixture"}, "LOCAL_TRACE"),
    ]:
        changed = {k: v for k, v in (FILES | change).items() if v is not None}
        folder = run / title
        write_tree(folder, changed)
        verify(title + " tree", folder, manifest, code)
        package = folder.with_suffix(".zip")
        write_zip(package, changed)
        verify(title + " ZIP", package, manifest, code)

    for title, changed, code in [
        ("both missing launcher", {k: v for k, v in FILES.items() if k != "Campaign.exe"}, "REQUIRED_UNLISTED"),
        ("both missing runtime", {k: v for k, v in FILES.items() if k != RUNTIME}, "REQUIRED_UNLISTED"),
        ("empty launcher", FILES | {"Campaign.exe": b""}, "REQUIRED_EMPTY"),
    ]:
        package = run / (title + ".zip")
        write_zip(package, changed)
        changed_list = run / (title + ".manifest")
        changed_list.write_bytes(listing(changed).encode())
        verify(title, package, changed_list, code)

    for index, (text, code) in enumerate([
        ("", "MANIFEST_FORMAT_OR_READ"), ("bad  file\n", "MANIFEST_FORMAT_OR_READ"),
        (listing(FILES) * 2, "NAME_COLLISION"),
        (listing(FILES | {"campaign.EXE": b""}), "NAME_COLLISION"),
        (listing(FILES | {"../escape": b""}), "BAD_PATH"),
        (listing(FILES | {"C:/absolute": b""}), "BAD_PATH"),
        (listing(FILES | {"Campaign.exe/other": b""}), "NAME_COLLISION"),
    ]):
        bad = run / f"manifest-{index}.sha256"
        bad.write_bytes(text.encode())
        verify(bad.stem, archive, bad, code)

    for index, path in enumerate(("CampaignProfile/slot", "profiles/data", "Save.json", "settings/input.json",
                                  "preferences.json", "Player-prev.log", "x.tmp", "x.bak", "Thumbs.db",
                                  ".git/config", "debug.pdb", "tests/replay", "Probe.txt", "dev.cs")):
        leaked = FILES | {path: b"fixture"}
        package = run / f"local-{index}.zip"
        write_zip(package, leaked)
        leaked_list = run / f"local-{index}.manifest"
        leaked_list.write_bytes(listing(leaked).encode())
        verify("listed " + path, package, leaked_list, "LOCAL_TRACE")

    link = zipfile.ZipInfo("Player/link")
    link.create_system = 3
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    for index, (path, code) in enumerate([
        ("Player/../escape", "BAD_PATH"), ("/absolute", "BAD_PATH"),
        ("C:/file", "BAD_PATH"), ("Player//file", "BAD_PATH"),
        ("Player/alias.", "BAD_PATH"), ("Player/dir /file", "BAD_PATH"),
        ("Player/COM1.txt", "BAD_PATH"), ("Player/./file", "BAD_PATH"),
        ("Player/file:stream", "BAD_PATH"), (r"Player\file", "BAD_PATH"),
        ("Player/" + "a" * 256, "BAD_PATH"), ("Player/Campaign.exe", "NAME_COLLISION"),
        ("Player/CAMPAIGN.exe", "NAME_COLLISION"), ("Player/campaign_data/other", "NAME_COLLISION"),
        ("outside.txt", "EXTRA"), (link, "SPECIAL_FILE"),
    ]):
        package = run / f"path-{index}.zip"
        write_zip(package, FILES, [path])
        verify(package.stem, package, manifest, code)

    for title, content, sidecar, code in [
        ("missing checksum", archive.read_bytes(), None, "ZIP_CHECKSUM"),
        ("bad checksum", archive.read_bytes(), "0" * 64 + "  bad checksum.zip", "ZIP_HASH"),
        ("wrong filename", archive.read_bytes(), listing({"other.zip": archive.read_bytes()}), "ZIP_NAME"),
        ("broken ZIP", archive.read_bytes()[:-40], None, "PACKAGE_READ"),
    ]:
        package = run / (title + ".zip")
        package.write_bytes(content)
        if title != "missing checksum":
            package.with_suffix(".sha256").write_bytes((sidecar or listing({package.name: content})).encode())
        verify(title, package, manifest, code)

    future = {k.replace("Campaign", "远征"): v for k, v in FILES.items() if k not in (MANAGED, RUNTIME)}
    future.update({"GameAssembly.dll": b"dummy", "远征_Data/il2cpp_data/Metadata/global-metadata.dat": b"dummy"})
    write_tree(run / "future", future, "正式版")
    future_manifest = run / "future.sha256"
    future_manifest.write_bytes(listing(future).encode())
    verify("custom IL2CPP layout", run / "future", future_manifest, "PASS", "--folder", "正式版",
           "--exe", "远征.exe", "--backend", "il2cpp")
    (run / "results.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"PASS {len(cases)} cases; {sum(c['exit'] == 1 for c in cases)} expected rejections")


if __name__ == "__main__":
    main()
