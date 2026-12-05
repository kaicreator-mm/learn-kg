#!/usr/bin/env python3
"""Pack and restore a hash-pinned, human-readable integrated HSK snapshot."""
import argparse
import collections
import hashlib
import json
import pathlib
import zipfile

def sha(b):
    return hashlib.sha256(b).hexdigest()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def safe(name):
    p = pathlib.PurePosixPath(name)
    need(not p.is_absolute() and all(x not in ('','.','..') for x in name.split('/')) and chr(92) not in name, name)
    return p

def pack(a):
    root = a.root.resolve()
    batch = a.batch
    ds = root / 'docs/implementation/v0.1.1/full-source'
    k = root / 'knowledge/v0.1.1'
    pkg = k / ('chinese-integrated-' + batch)
    mp = pkg / 'chinese.manifest.json'
    m = json.loads(mp.read_text())
    rc = json.loads((ds / (batch + '-import-receipt.json')).read_text())
    need(rc['manifest_sha256'] == sha(mp.read_bytes()), 'manifest')
    need(rc['ledger_sha256'] == sha((pkg/'coverage-ledger.jsonl').read_bytes()), 'ledger')
    need(rc['sqlite'] == dict(closed=True, fk=0, integrity='ok', query_only=True), 'import not verified')
    files = {}
    provenance = collections.defaultdict(set)
    def put(f):
        f = f.resolve()
        need(f.is_relative_to(root) and f.is_file(), str(f))
        files[f.relative_to(root).as_posix()] = f
    def visit(x):
        if isinstance(x, dict):
            if isinstance(x.get('source_path'),str) and isinstance(x.get('source_sha256'),str):
                provenance[x['source_path']].add(x['source_sha256'])
            for v in x.values():
                visit(v)
        elif isinstance(x,list):
            for v in x:
                visit(v)
    def add_package(p):
        put(p)
        x = json.loads(p.read_text())
        for f in x['files']:
            target = p.parent / safe(f['path'])
            need(sha(target.read_bytes()) == f['sha256'], str(target))
            put(target)
            if f['format']=='JSONL_RECORDS':
                for line in target.open():
                    visit(json.loads(line))
    add_package(mp)
    put(pkg/'coverage-ledger.jsonl')
    deps = {}
    for p in k.glob('*/evidence.manifest.json'):
        x=json.loads(p.read_text())
        deps.setdefault((x['package_id'],x['version']),[]).append(p)
    for d in m['dependencies']:
        found = deps[(d['package_id'],d['version'])]
        need(len(found)==1 and sha(found[0].read_bytes())==d['manifest_sha256'], 'dependency')
        add_package(found[0])
    for name, hashes in provenance.items():
        f = root / safe(name)
        need(hashes == {sha(f.read_bytes())}, name)
        put(f)
    for f in (ds/'b21t-reuse').rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts:
            put(f)
    inputs = (batch+'-source-claims.json',) if (ds/(batch+'-source-claims.json')).is_file() else (batch+'-lexical-content.tsv',batch+'-relations.tsv',batch+'-content-candidates.json')
    for name in ('build-'+batch+'.py',*inputs,batch+'-import-receipt.json','recovery-snapshot.py'):
        put(ds/name)
    if 'source_registry_sha256' in rc:
        registry=ds/(batch+'-source-registry.json')
        need(sha(registry.read_bytes())==rc['source_registry_sha256'], 'source registry')
        put(registry)
    for name in ('tools/knowledge_import/importer.py','docs/implementation/db01/canonical.schema.json','docs/implementation/db01/mapping-contract.json','docs/implementation/if01/interface-contract.json','b17-source.zip'):
        put(root/name)
    need(sha((root/'b17-source.zip').read_bytes())==rc['pins']['archive'], 'source archive')
    c = next(x for x in rc['packages'] if x['package'][0]=='chinese')
    entries = [dict(path=n,sha256=sha(f.read_bytes()),bytes=f.stat().st_size) for n,f in sorted(files.items())]
    sm = dict(format='learn-kg-v0.1.1-recovery-snapshot-v1',batch=batch,base_commit=a.base_commit,
              manifest_sha256=rc['manifest_sha256'],ledger_sha256=rc['ledger_sha256'],source_archive_sha256=rc['pins']['archive'],
              record_count=c['records'],typed_refs=c['typed_refs'],provenance_files=len(provenance),files=entries,
              qualification='Candidate knowledge, not professional acceptance.')
    with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,f in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(n),f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        z.writestr(zipfile.ZipInfo('snapshot-manifest.json'),json.dumps(sm,ensure_ascii=False,sort_keys=True,indent=2)+'\n',compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    print(json.dumps(dict(archive=str(a.output),sha256=sha(a.output.read_bytes()),bytes=a.output.stat().st_size,files=len(entries),provenance_files=len(provenance)),sort_keys=True))

def restore(a):
    need(sha(a.archive.read_bytes())==a.sha256, 'archive SHA256')
    need(not a.destination.exists(),'destination exists')
    with zipfile.ZipFile(a.archive) as z:
        need(z.testzip() is None,'corrupt ZIP')
        m=json.loads(z.read('snapshot-manifest.json'))
        need(m['format']=='learn-kg-v0.1.1-recovery-snapshot-v1','format')
        names=[e['path'] for e in m['files']]
        need(len(names)==len(set(names)) and len(z.namelist())==len(names)+1 and set(z.namelist())==set(names)|{'snapshot-manifest.json'},'entry set')
        for e in m['files']:
            safe(e['path'])
            b=z.read(e['path'])
            need(len(b)==e['bytes'] and sha(b)==e['sha256'],e['path'])
        a.destination.mkdir(parents=True)
        for n in names+['snapshot-manifest.json']:
            dest=a.destination/safe(n)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(n))
    print('RESTORED',m['batch'],len(names),m['manifest_sha256'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('pack')
    a.add_argument('--root',type=pathlib.Path,required=True)
    a.add_argument('--batch',required=True)
    a.add_argument('--base-commit',required=True)
    a.add_argument('--output',type=pathlib.Path,required=True)
    a.set_defaults(fn=pack)
    a=sub.add_parser('restore')
    a.add_argument('archive',type=pathlib.Path)
    a.add_argument('destination',type=pathlib.Path)
    a.add_argument('--sha256',required=True)
    a.set_defaults(fn=restore)
    a=p.parse_args();a.fn(a)

if __name__=='__main__':
    main()
