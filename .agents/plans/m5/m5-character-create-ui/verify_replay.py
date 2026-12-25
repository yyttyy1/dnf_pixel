"""Build the sandbox and replay actual keyboard and mouse input in Edge."""
import subprocess
import sys
from pathlib import Path

plan = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(plan / 'build.py')], check=True)
subprocess.run(['node', str(plan / 'replay.cjs')], check=True)
