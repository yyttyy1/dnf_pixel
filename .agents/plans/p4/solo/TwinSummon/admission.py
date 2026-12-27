"""One-line, reversible edit to the decoded, transient projection only."""
import difflib, hashlib
from pathlib import Path

KEY = 'Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs'
SOURCE = 'f13e6b485af8396f72f57ba9f96cffd98b5c982103266a510c81cf8b6e578539'
AT = b'            p.echo.Bought = ReadList(r);\n'
LINE = b'            p.market = MarketBook.Start(p); // Wire omits the market; derive its round from the projected wins.\n'


def adapt(raw):
    if hashlib.sha256(raw).hexdigest()!=SOURCE or raw.count(AT)!=1:
        raise ValueError('unexpected RaidBuildWire.cs')
    after = raw.replace(AT,AT+LINE)
    if after.replace(LINE,b'')!=raw:
        raise ValueError('rollback drift')
    return after


def patch(raw):
    return ''.join(difflib.unified_diff(raw.decode().splitlines(True), adapt(raw).decode().splitlines(True),
                                        'a/'+KEY,'b/'+KEY)).encode()


if __name__=='__main__':
    here=Path(__file__).resolve().parent
    data=(here.parents[3]/'tmp/p4-win15walk/ready-ddr9mvch/Project'/KEY).read_bytes()
    (here/'admission.patch').write_bytes(patch(data))
    (here/'delta.sha256').write_bytes((hashlib.sha256(adapt(data)).hexdigest()+'  '+KEY+'\n').encode())
