import sys
sys.dont_write_bytecode=True
from recheck import run

if __name__=='__main__': run(sys.argv[1:])
