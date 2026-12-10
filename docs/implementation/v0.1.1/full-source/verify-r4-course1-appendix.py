"""R4 actual course 1 appendix form-level reconciliation; no promotion of grade or sense."""
import pathlib,hashlib,json,collections,sys
root=pathlib.Path(sys.argv[1]);src=root.parent;here=root/'docs/implementation/v0.1.1/full-source'
p=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-c15'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
inp=here/'r4-course1-appendix-form-index.json';spec=read(inp)
assert sha(src/'textbook.pdf')==spec['source_sha256']
assert sha(p/'chinese.manifest.json')==spec['parent_manifest_sha256']
assert sha(p/'coverage-ledger.jsonl')=='1399ad5c1862f5acdaf6af487ad72d0547ac554e61f11a6e521d247ec7bbe1f2'
records={};lex=collections.defaultdict(list);senses=collections.defaultdict(list);ledger=collections.defaultdict(list)
for f in read(p/'chinese.manifest.json')['files']:
 assert sha(p/f['path'])==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in (p/f['path']).open():
   x=json.loads(line);assert x['stable_id'] not in records;records[x['stable_id']]=x
assert len(records)==53221
for x in records.values():
 if x['kind']=='Lexeme':lex[x['lemma']].append(x['stable_id'])
 if x['kind']=='Sense':senses[x['lexeme_ref']['stable_id']].append(x['stable_id'])
for x in map(json.loads,(p/'coverage-ledger.jsonl').read_text().splitlines()):ledger[x['form']].append(x)
out=[];cnt=collections.Counter()
assert len(spec['rows'])==319 and len(set(x['form'] for x in spec['rows']))==319
for x in spec['rows']:
 w=x['form'];ids=sorted(lex[w]);ss=sorted(i for j in ids for i in senses[j]);ll=ledger[w];levels=sorted(set(r['level'] for r in ll))
 if x['kind']=='PROPER_NAME':status='PROPER_NAME_CONTEXT'
 elif x['star']:status='TEXTBOOK_EXPLICIT_BEYOND_LEVEL'
 elif '1' in levels:status='EXACT_LEVEL1_FORM_LEDGER'
 elif levels:status='UNMARKED_CROSS_LEVEL_FORM'
 else:status='UNMARKED_NO_EXACT_LEDGER_FORM'
 cnt[status]+=1
 out.append(dict(x,status=status,lexeme_ids=ids,sense_ids=ss,ledger_levels=levels,membership_ids=sorted(r['membership_id'] for r in ll)))
star=[x for x in out if x['star']]
assert len(star)==8 and all('1' not in x['ledger_levels'] for x in star)
l1={w for w,rr in ledger.items() if any(r['level']=='1' for r in rr)}
forms={x['form'] for x in out if x['kind']=='VOCABULARY'}
report=dict(status='ACTUAL_APPENDIX_FORM_RECONCILIATION',input_sha256=sha(inp),source_sha256=spec['source_sha256'],parent_manifest_sha256=spec['parent_manifest_sha256'],counts=dict(cnt),total=len(out),ordinary=len(forms),proper_names=12,level1_ledger_distinct_forms=len(l1),level1_ledger_not_in_ordinary_appendix=sorted(l1-forms),ordinary_without_lexeme=[x['form'] for x in out if x['kind']=='VOCABULARY' and not x['lexeme_ids']],stars=star,exceptions=[x for x in out if x['status'].startswith('UNMARKED')],rows=out,boundary='Form match only; not exact contextual sense, official source authority, reading or full textbook coverage. No ledger modification.')
(here/'r4-course1-appendix-reconciliation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('rows','level1_ledger_not_in_ordinary_appendix')},ensure_ascii=False))
