"""Read-only preflight for a Windows Unity ZIP or a fresh extraction root."""

import argparse
import hashlib
import json
import os
import re
import stat
import unicodedata
import zipfile
import zlib
from pathlib import Path


LINE = re.compile(r"([0-9a-fA-F]{64})  (.+)")
DEVICE = re.compile(r"(?:con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[1-9¹²³])")
LOCAL_NAMES = {
    "campaignprofile", "profile", "profiles", "saves", "savedata", "settings",
    "save.json", "input.json", "preferences.json", "settings.json", "playerprefs",
    "appdata", "localappdata", "logs", "crashes", "temp", "library", "obj",
    ".git", ".agents", ".vs", ".vscode", ".ds_store", "__macosx", "__pycache__",
    "thumbs.db", "desktop.ini", "test", "tests", "testresults", "debug",
}
LOCAL_EXTENSIONS = (".tmp", ".bak", ".log", ".dmp", ".pdb", ".user", ".sav",
                    ".cs", ".csproj", ".sln", ".py", ".pyc", ".ps1", ".cmd", ".bat")
READ_ERRORS = (OSError, EOFError, ValueError, zipfile.BadZipFile, NotImplementedError,
               RuntimeError, zlib.error)


def local_path(arg):
    # Use extended paths even for a short root: its children may exceed MAX_PATH.
    if os.name != "nt":
        return Path(arg)
    path = os.path.abspath(arg)
    if path.startswith("\\\\?\\"):
        return Path(path)
    if path.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + path[2:])
    return Path("\\\\?\\" + path)


def check_name(path):
    """Validate the original spelling before pathlib or zipfile can tidy it."""
    for part in path.split("/"):
        name = part.casefold()
        if (not part or part.endswith((".", " ")) or re.search(r'[\x00-\x1f<>:"\\|?*]', part)
                or DEVICE.fullmatch(name.split(".")[0].rstrip(" "))
                or len(part.encode("utf-16-le")) > 255):
            return "BAD_PATH"
        if (name in LOCAL_NAMES or name.endswith(LOCAL_EXTENSIONS) or "probe" in name
                or "campaignprofile" in name or "donotship" in name
                or name.startswith(("save.json.", "input.json.", "preferences.json."))):
            return "LOCAL_TRACE"
    return None


def key(path):
    return unicodedata.normalize("NFC", path).casefold()


class Index:
    """Track implicit directories too: A/file and a/other must not merge silently."""

    def __init__(self):
        self.files = set()
        self.dirs = set()
        self.spelling = {}
        self.explicit_dirs = set()

    def add(self, path, directory=False):
        problem = check_name(path)
        if problem:
            return problem
        parts = path.split("/")
        for end in range(1, len(parts) + 1):
            prefix = "/".join(parts[:end])
            if self.spelling.setdefault(key(prefix), prefix) != prefix:
                return "NAME_COLLISION"
            if end < len(parts) or directory:
                if prefix in self.files:
                    return "NAME_COLLISION"
                self.dirs.add(prefix)
        names = self.explicit_dirs if directory else self.files
        if path in names or (not directory and path in self.dirs):
            return "NAME_COLLISION"
        names.add(path)
        return None


def rows(raw):
    lines = raw.decode("utf-8-sig").splitlines()
    if not lines:
        raise ValueError("empty manifest")
    for number, line in enumerate(lines, 1):
        match = LINE.fullmatch(line)
        if not match:
            raise ValueError(f"invalid checksum row {number}")
        yield match[1].lower(), match[2]


def startup(exe, backend):
    data = exe[:-4] + "_Data/"
    files = {exe, "UnityPlayer.dll", data + "boot.config", data + "globalgamemanagers"}
    if backend == "mono":
        files.update({data + "Managed/Assembly-CSharp.dll",
                      "MonoBleedingEdge/EmbedRuntime/mono-2.0-bdwgc.dll"})
    else:
        files.update({"GameAssembly.dll", data + "il2cpp_data/Metadata/global-metadata.dat"})
    return files


def special(st):
    return bool(getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)))


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


class Preflight:
    def __init__(self, args):
        self.args = args
        self.manifest = Index()
        self.actual = Index()
        self.expected = {}
        self.required = set()
        self.report = {"verified": 0, "bytes": 0, "errors": []}

    def error(self, code, location):
        self.report["errors"].append({"code": code, "at": location})

    def read_manifest(self):
        args = self.args
        if (check_name(args.folder) or "/" in args.folder or check_name(args.exe)
                or "/" in args.exe or not args.exe.lower().endswith(".exe")):
            self.error("BAD_PATH", "--folder / --exe")
            return
        for name in startup(args.exe, args.backend) | set(args.require):
            problem = check_name(name)
            if problem:
                self.error(problem, "--require")
            self.required.add(f"{args.folder}/{name}")
        raw = args.manifest.read_bytes()
        checksum = self.report["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
        if args.manifest_sha256 and checksum != args.manifest_sha256.lower():
            self.error("MANIFEST_HASH", args.manifest.name)
        for number, (sha, name) in enumerate(rows(raw), 1):
            path = f"{args.folder}/{name}"
            problem = self.manifest.add(path)
            if problem:
                self.error(problem, f"manifest:{number}")
            else:
                self.expected[path] = sha
        for path in sorted(self.required - self.manifest.files):
            self.error("REQUIRED_UNLISTED", path)

    def accept(self, path, directory):
        problem = self.actual.add(path, directory)
        if problem:
            self.error(problem, path)
            return False
        if path not in (self.manifest.dirs if directory else self.manifest.files):
            self.error("EXTRA", path)
            return False
        return True

    def verify(self, path, size, stream):
        if path in self.required and size == 0:
            self.error("REQUIRED_EMPTY", path)
        if digest(stream) != self.expected[path]:
            self.error("FILE_HASH", path)
            return
        self.report["verified"] += 1
        self.report["bytes"] += size

    def directory(self, root, prefix=""):
        for child in sorted(root.iterdir()):
            path = prefix + child.name
            info = child.lstat()
            if special(info):
                self.error("SPECIAL_FILE", path)
                continue
            directory = stat.S_ISDIR(info.st_mode)
            if not self.accept(path, directory):
                continue  # Never descend into personal or unlisted directories.
            if directory:
                self.directory(child, path + "/")
            else:
                with child.open("rb") as stream:
                    self.verify(path, info.st_size, stream)

    def archive(self, package):
        sidecar = self.args.zip_checksum or package.with_suffix(".sha256")
        try:
            [(expected, name)] = rows(sidecar.read_bytes())
        except (OSError, ValueError):
            self.error("ZIP_CHECKSUM", sidecar.name)
            return False
        if name != package.name:
            self.error("ZIP_NAME", sidecar.name)
        with package.open("rb") as source:
            checksum = self.report["zip_sha256"] = digest(source)
            if checksum != expected:
                self.error("ZIP_HASH", package.name)
            with zipfile.ZipFile(source) as archive:
                for entry in archive.infolist():
                    name = entry.orig_filename
                    directory = name.endswith("/")
                    path = name[:-1] if directory else name
                    mode = stat.S_IFMT(entry.external_attr >> 16)
                    if (mode not in (0, stat.S_IFDIR if directory else stat.S_IFREG)
                            or entry.external_attr & stat.FILE_ATTRIBUTE_REPARSE_POINT
                            or (directory and entry.file_size) or entry.flag_bits & 1):
                        self.error("SPECIAL_FILE", path)
                        continue
                    if not self.accept(path, directory) or directory:
                        continue
                    try:
                        with archive.open(entry) as stream:
                            self.verify(path, entry.file_size, stream)
                    except READ_ERRORS:
                        self.error("ZIP_ENTRY", path)
        return True

    def run(self):
        try:
            self.read_manifest()
        except READ_ERRORS:
            self.error("MANIFEST_FORMAT_OR_READ", self.args.manifest.name)
        self.report["expected"] = len(self.expected)
        if not self.report["errors"]:
            package = self.args.package
            try:
                info = package.lstat()
                if special(info):
                    self.error("SPECIAL_FILE", package.name)
                    scanned = False
                elif stat.S_ISDIR(info.st_mode):
                    if self.args.zip_checksum:
                        self.error("ZIP_CHECKSUM_ON_DIRECTORY", package.name)
                    self.directory(package)
                    scanned = True
                else:
                    scanned = self.archive(package)
                if scanned:
                    for path in sorted(self.manifest.files - self.actual.files):
                        self.error("REQUIRED_MISSING" if path in self.required else "MISSING", path)
            except READ_ERRORS:
                self.error("PACKAGE_READ", package.name)
        self.report["ok"] = not self.report["errors"]
        return self.report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=local_path, help="ZIP file or directory containing Player/")
    parser.add_argument("--manifest", type=local_path, required=True, help="external Player.sha256")
    parser.add_argument("--manifest-sha256", help="pin a known manifest SHA-256")
    parser.add_argument("--zip-checksum", type=local_path, help="default: ZIP with .sha256 extension")
    parser.add_argument("--folder", default="Player", help="single top-level directory")
    parser.add_argument("--exe", default="Campaign.exe", help="entry point under --folder")
    parser.add_argument("--backend", choices=("mono", "il2cpp"), default="mono")
    parser.add_argument("--require", action="append", default=[], help="another nonempty required file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = Preflight(args).run()
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        for item in report["errors"]:
            print(item["code"], repr(item["at"]))
        for field in ("manifest_sha256", "zip_sha256"):
            if field in report:
                print(field, report[field])
        print("PASS" if report["ok"] else "FAIL",
              f"{report['verified']}/{report['expected']} files, {report['bytes']} verified bytes")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
