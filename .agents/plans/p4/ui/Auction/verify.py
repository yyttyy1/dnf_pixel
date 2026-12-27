"""Run the auction distribution and integration checks on the same J34 source set."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parents[1]/'Ledger/check.py'), run_name='__main__')
