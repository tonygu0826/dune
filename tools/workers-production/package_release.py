#!/usr/bin/env python3
"""Build the DUNE production asset package offline from the reviewed Git commit.
Only assets/ is public. Output must not already exist. No network deployment.
Review a new pin, hashes and public inventory before any subsequent release.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PUBLIC = 'c6ac578a3ac23a993708c1f2e316c9717c3a4914'
WORKER = 'energydune-web'
GUARDS = """/*
  X-Dune-Release: %s
  Referrer-Policy: no-referrer
  X-Content-Type-Options: nosniff
  Access-Control-Allow-Origin: *
""" % PUBLIC[:7]

def git(*args):
    return subprocess.check_output(['git', *args])

def build(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    files = out / 'assets'
    files.mkdir()
    paths = {}
    rules = []
    for row in git('ls-tree','-r','-z',PUBLIC).split(b'\0'):
        if not row:
            continue
        meta, path = row.decode().split('\t',1)
        if not meta.startswith('100644 blob '):
            raise ValueError(path)
        if path in {'.nojekyll','CNAME'}:
            continue
        if not re.fullmatch(r'[A-Za-z0-9_/-]+\.(?:css|html|jpg|js|json|pdf|svg|txt|webp|xml)', path) or path.startswith(('api/','functions/','_worker','/')):
            raise ValueError(path)
        data = git('cat-file','blob',meta.split()[2])
        if path == 'robots.txt' and b'Sitemap: https://energydune.com/sitemap.xml' not in data:
            raise ValueError("Invalid production robots policy")
        target = files / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        paths[path] = hashlib.sha256(data).hexdigest()
        if target.name == 'index.html':
            public_dir = '/' + path[:-len('index.html')]
            if public_dir != '/':
                rules.append(f'{public_dir[:-1]} {public_dir} 301')
            rules.append(f'{public_dir} /{path} 200')
    if len(paths) != 143 or len(rules) != 119:
        raise ValueError("Review unexpected public inventory")
    if not {'robots.txt','sitemap.xml','404.html','mail/index.html','fr/mail/index.html'} <= paths.keys():
        raise ValueError("Missing production files")
    (files / '_headers').write_text(GUARDS)
    (files / '_redirects').write_text('\n'.join(rules)+'\n')
    config = {'name':WORKER, 'compatibility_date':'2026-12-25', 'workers_dev':False,
              'preview_urls':False, 'assets':{'directory':'./assets',
              'html_handling':'none', 'not_found_handling':'404-page'}}
    (out / 'wrangler.json').write_text(json.dumps(config,indent=2)+'\n')
    (out / 'checksums.json').write_text(json.dumps(paths,sort_keys=True,indent=2)+'\n')
    print(f'{WORKER}: {len(paths)} static files, {len(rules)} directory rules')
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    build(parser.parse_args().output)
