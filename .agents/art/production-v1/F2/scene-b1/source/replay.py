# The M4 assemblers are path guarded. Mirror their read-only inputs below this package.
from pathlib import Path
import json, os, runpy, subprocess, tempfile

SOURCE = Path(__file__).resolve().parent
OUT = SOURCE.parent
ROOT = OUT.parents[4]
ART = OUT.parents[1]
HERO = ART.parent / "swordsman/2026-12-25"
M4 = ROOT / ".agents/plans/m4"


def simulate():
    with tempfile.TemporaryDirectory(prefix="run-", dir=OUT) as work:
        box = Path(work).resolve()
        if box.parent != OUT or not box.name.startswith("run-"):
            raise ValueError(box)
        def mirror(p):
            if p.resolve() != p or not p.is_file():
                raise ValueError(p)
            dest = box / p.relative_to(ROOT)
            if dest.is_file():
                return
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(p.read_bytes())
        for mod in ("Combat", "Progression", "World", "Input", "Adventure"):
            for p in (ROOT / "Assets/Scripts" / mod).glob("*.cs"):
                mirror(p)
        for group in ("profile-join", "battle-join", "trial-gate", "journey", "route-matrix", "equipment",
                      "solo-trial", "claim", "integration", "skill-loadout", "settlement", "level-cap", "skill-unlock",
                      "slot-adapter", "save-v3", "workshop", "capacity", "regional-claims", "skill-runtime", "skill-combined",
                      "c1-grants", "c1-room", "combat-input", "enemy-turns", "chapter-route", "combat-c2", "combat-c3", "combat-c4"):
            for p in (M4 / group).iterdir():
                if p.is_file() and p.suffix in {".cs", ".py", ".ps1", ".in", ".patch", ".diff", ".csv", ".json", ".mjs"}:
                    mirror(p)
        for p in (M4 / "data-bridge/candidate").rglob("*"):
            if p.is_file():
                mirror(p)
        for rel in json.loads((M4 / "route-matrix/report.json").read_text(encoding="utf-8-sig"))["inputs"]["files"]:
            mirror(M4 / rel)
        local = box / M4.relative_to(ROOT)
        tree = local / "f2/run-case"
        tree.mkdir(parents=True)
        stamp = runpy.run_path(str(local / "journey/verify.py"))["assemble"](tree)
        expected = json.loads((M4 / "journey/report.json").read_text(encoding="utf-8-sig"))["inputsSha256"]
        if stamp != expected:
            raise ValueError(f"Journey sources drifted: {stamp} vs {expected}")
        subprocess.run(["pwsh", "-NoProfile", "-File", SOURCE / "trace.ps1", "-Tree", tree],
                       cwd=tree, env=dict(os.environ, TMP=work, TEMP=work, TMPDIR=work), check=True)
        return stamp, (tree / "trace.csv").read_text(encoding="utf-8-sig")
