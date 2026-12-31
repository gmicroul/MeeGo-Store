"""HTTPS transport. Invoked only as phablet. Stdout contains untrusted bytes."""
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import catalog


def transfer(args):
    if os.getuid()!=32011 or os.geteuid()!=32011:
        raise SystemExit('phablet only')
    catalog.PROXY=catalog.proxy_address(args[0])
    out=sys.stdout.buffer
    if args[1]=='index':
        data,signature=catalog.online()
        catalog.check(len(signature)==64)
        out.write(signature+data)
        return
    package,release,size=args[1:]
    url=catalog.asset_url(dict(package=package,release=release,status='available'))
    with catalog.connect(url,12) as response:
        if response.status!=200: raise ValueError('http')
        left=int(size)
        while left:
            part=response.read(min(65536,left))
            if not part:raise ValueError('short download')
            out.write(part)
            out.flush()
            left-=len(part)
        if response.read(1):raise ValueError('oversized download')


if __name__=='__main__':
    transfer(sys.argv[1:])
