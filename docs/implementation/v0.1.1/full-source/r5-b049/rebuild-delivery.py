"""Minimal successor archive: preserve all unchanged B048 bytes."""
import pathlib,json,hashlib,zipfile
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
def enc(d):return (json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
prior=R/'r5-b048/drive-readback.zip';assert sha(prior)=='fbe6716e5f83b003810e1dd860150ebaa3c42739313a12dfa80309cd949a1f24'
with zipfile.ZipFile(prior) as z:
 assert z.testzip() is None
 files={n:z.read(n) for n in z.namelist()}
oldm=json.loads(files.pop('manifest.json'))
assert set(files)==set(oldm['files'])
assert all(hashlib.sha256(b).hexdigest()==oldm['files'][n] for n,b in files.items())
oldfiles=dict(files)
files['r5-b048/topic-members.json']=(H/'topic-members.json').read_bytes()
files['r5-b049/build-topic-members-v2.py']=(H/'build-topic-members-v2.py').read_bytes()
files['r5-b049/boundary-reconciliation.json']=(H/'boundary-reconciliation.json').read_bytes()
# Retain legacy build and witness as historical, clearly label supersession.
files['README.md']+=b'\n\nB049 P1 correction: r5-b048/topic-members.json is the corrected projection. The B048 topic builder is historical; use r5-b049/build-topic-members-v2.py for the corrected source extraction. The exact previous archive is retained separately.\n'
rem=json.loads(files['closeout-remainder.json'])
rem['groups']['Z02']['status']='SOURCE_AUXILIARY_AND_TOPICS_P1_CORRECTED_CORE_GAPS_ISOLATED'
rem['groups']['Z04']['status']='PENDING_FOCUSED_P1_INDEPENDENT_ACCEPTANCE'
rem['groups']['Z04']['remaining']='Inherit B048 cumulative passes; only cross-page topic parent correction and successor archive restoration require focused independent acceptance.'
files['closeout-remainder.json']=enc(rem)
# Existing full selftest remains, add exact delta and HOLD regressions.
s=files['verify-delivery.py'].decode();anchor="assert sum('HOLD' in r['status'] for r in t['groups']['7-9'])==1"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"""
by={r['id']:r for rows in t['groups'].values() for r in rows}
for i in ('R5.TOPIC.L6.T023','R5.TOPIC.L6.T024'):assert by[i]['path'][:2]==['自然与环境','自然']
assert by['R5.TOPIC.L7-9.T051']['path'][:2]==['文化与传统','文学艺术']
for n in range(21,26):assert by[f'R5.TOPIC.L7-9.T{n:03d}']['path'][0]=='国家与社会'
assert 'HOLD' in by['R5.TOPIC.L7-9.T026']['status']
for lv,rows in t['groups'].items():
 assert len({tuple(r['path'][:2]) for r in rows})=={'4':31,'5':29,'6':25,'7-9':29}[lv]
b=json.loads((R/'r5-b049/boundary-reconciliation.json').read_text())
assert b['new_topic_sha256']==sha(R/'r5-b048/topic-members.json') and b['counts']['members']==309 and b['counts']['empty_parent_cells_witnessed']==35
out['topic_boundary_regression']='PASS_8_PARENT_PATHS_AND_RETAINED_HOLD'
""")
files['verify-delivery.py']=s.encode()
changed=sorted(n for n,b in oldfiles.items() if files[n]!=b);added=sorted(set(files)-set(oldfiles))
assert changed==['README.md','closeout-remainder.json','r5-b048/topic-members.json','verify-delivery.py'] and len(added)==2
m=dict(oldm);m.update(source_commit='fa4c5944268459cf12f581724047accf44df9cb5',status='INTERNAL_RESEARCH_CLOSEOUT_P1_CORRECTED_CANDIDATE',supersedes_archive_sha256=sha(prior),files={n:hashlib.sha256(b).hexdigest() for n,b in sorted(files.items())})
m['topic_boundary_correction']={'changed_parent_paths':8,'retained_hold':1,'unchanged_members':300,'review_comment':7660919840}
files['manifest.json']=enc(m);(H/'delivery-manifest.json').write_bytes(files['manifest.json'])
archive=H/'learn-kg-v011-r5-b049-closeout-internal.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n,b in sorted(files.items()):
  i=zipfile.ZipInfo(n,(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=6)
(H/'archive-delta.json').write_bytes(enc({'parent_sha256':sha(prior),'archive_sha256':sha(archive),'changed':changed,'added':added,'unchanged_payload_files':len(oldfiles)-len(changed),'removed':[],'manifest_sha256':sha(H/'delivery-manifest.json'),'archive_files':len(files)}))
print('ARCHIVE',sha(archive),'files',len(files),'bytes',archive.stat().st_size,'unchanged',len(oldfiles)-len(changed))
