"""Export exact importer input closure from the already accepted B032 research builder.
Only append an export after successful importer checks, preserving its data and checks."""
import pathlib,hashlib,sys
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent
p=R/'r5-b032/build-r5-c4-focused-sync.py'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='a9de47f8003e8fc33c31960d12cec81604e48069f2b9cfd895fd245c7cfe6169'
# This is an explicit extension of repository-owned build code, not a modified import contract.
code=p.read_text();anchor=" finally:im.close()\n"
assert code.count(anchor)==1
extension="""
 export=work/'r5-b048/canonical'
 export.mkdir()
 selected={str(mp.relative_to(root)), 'tools/knowledge_import/importer.py', 'schema-profile/canonical.schema.json', 'schema-profile/mapping-contract.json',str((profile/'interface-contract.json').relative_to(root))}
 source_map=dict(required)
 for k,pin in cat.items():
  f=root/pin.path;selected.add(pin.path);m2=read(f)
  for file in m2['files']:
   p=f.parent/file['path'];assert sha(p)==file['sha256'];selected.add(str(p.relative_to(root)))
   if file['format']=='JSONL_RECORDS':
    for rec in map(json.loads,p.open()):
     for prov in rec['provenance']:
      rel=prov['source_path'];h=prov['source_sha256'];assert source_map.setdefault(rel,h)==h
 for rel,h in source_map.items():assert sha(root/rel)==h;selected.add(rel)
 for rel in sorted(selected):
  src=root/rel;dst=export/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
 dump(export/'import-catalog.json',{'target':list(key),'catalog':[{'package_id':k[0],'version':k[1],'path':v.path,'sha256':v.sha256} for k,v in cat.items()],'schema_dir':'schema-profile','interface':str((profile/'interface-contract.json').relative_to(root)),'expected_records':53808,'source_paths':len(source_map),'mode':'research'})
 print('EXPORT_FILES',len(selected),'PROVENANCE_PATHS',len(source_map),flush=True)
"""
sys.argv=[str(p),str(R),str(H/'export-receipt')]
exec(compile(code.replace(anchor,anchor+extension),str(p),'exec'),{'__name__':'__main__','__file__':str(p)})
