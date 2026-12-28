"""Record and publish a single uninterrupted market demonstration from the approved local build."""
import sys
from argparse import Namespace
from pathlib import Path

sys.dont_write_bytecode=True
import flow, movie

if __name__=='__main__':
    case=flow.BUILD/'run-polish04'
    raw=sys.argv[1]
    take=flow.record(case,raw)
    flow.validate(take)
    movie.main(Namespace(takes=[take],publish=raw))
