"""Exact historical treebank, new bounded annotation predicates, no raw text output."""
import json,hashlib,sys,subprocess,collections
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent;SRC=Path(sys.argv[1])
def load(p):return json.loads(Path(p).read_text())
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(v):return hashlib.sha256(canon(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,v):(H/n).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
prior=D/'g03-r01-h04-corpus/results.json';old=load(prior);s=old['source']
for name,h in s['files'].items():assert sha(SRC/name)==h
assert subprocess.check_output(['git','-C',str(SRC),'rev-parse','HEAD'],text=True).strip()==s['head']
assert 'CC BY-SA 4.0' in (SRC/'README.md').read_text() and 'not the underlying content' in (SRC/'README.md').read_text()
design=load(H/'design.json');qnames={q for z in design for q in z['queries']};counts=collections.Counter();samples=collections.defaultdict(list);seen=set();tokens=0
for name in sorted(n for n in s['files'] if n.endswith('.conllu')):
 for block in (SRC/name).read_text().strip().split('\n\n'):
  lines=block.splitlines();sid=next(l.split(' = ',1)[1] for l in lines if l.startswith('# sent_id = '));assert sid not in seen;seen.add(sid)
  rows=[l.split('\t') for l in lines if l and not l.startswith('#') and l.split('\t')[0].isdigit()];tokens+=len(rows);by={r[0]:r for r in rows};assert len(by)==len(rows)
  ch=collections.defaultdict(list)
  for r in rows:ch[r[6]].append(r)
  forms={r[1] for r in rows};bh=hashlib.sha256(block.encode()).hexdigest()
  def add(q,rs,extra=None):
   assert q in qnames;counts[q]+=1
   if len(samples[q])<4:
    item=dict(file=name,sent_id=sid,sentence_block_sha256=bh,token_rows=[dict(id=r[0],head=r[6],upos=r[3],deprel=r[7],features=r[5],row_sha256=dig(r)) for r in rs])
    if extra is not None:item['condition']=extra
    samples[q].append(item)
  for r in rows:
   f,u,rel,ft=r[1],r[3],r[7],r[5];children=ch[r[0]]
   if f=='有' and rel=='root':
    for z in children:
     if z[7]=='nsubj':add('you_subject',[r,z])
     if z[7]=='obl':add('you_oblique',[r,z])
   if f in ('让','请','叫') and u=='VERB' and ft=='Voice=Cau':
    for z in children:
     if z[7] in ('ccomp','xcomp'):add('cau_'+z[7],[r,z])
   if rel in ('xcomp','advcl') and u=='VERB' and by[r[6]][3]=='VERB':add('verb_'+rel,[by[r[6]],r])
   if (f,u,rel,ft)==('了','AUX','aux','Aspect=Perf'):add('le_aux',[r])
   if f=='了' and u=='PART' and rel=='discourse':add('le_discourse',[r])
   if f=='得' and rel=='compound:ext' and by[r[6]][1]=='变':add('bian_de',[by[r[6]],r])
   if f in ('起来','下来','出来','过去','上来') and u=='VERB' and rel=='mark':add('direction_mark',[by[r[6]],r])
   if f=='来' and u=='VERB' and rel=='root':add('lai_root',[r])
   if f=='去' and u=='VERB' and rel=='root':add('qu_root',[r])
   if (f,u,rel)==('很','ADV','advmod'):add('hen_advmod',[by[r[6]],r])
   if (f,u,rel)==('非常','ADV','advmod'):add('feichang_advmod',[by[r[6]],r])
   if (f,u,rel)==('得','PART','compound:ext'):add('de_ext',[by[r[6]],r])
   if f=='因为' and rel in ('case','xcomp'):add('yinwei_'+rel,[by[r[6]],r])
   if (f,u,rel)==('所以','SCONJ','mark'):add('suoyi_mark',[by[r[6]],r])
   if f=='如果' and rel in ('case','xcomp','appos'):add('ruguo_'+rel,[by[r[6]],r])
   if (f,u,rel)==('虽然','ADP','case'):add('suiran_case',[by[r[6]],r],{'danshi_same_sentence':'但是' in forms})
   if (f,u,rel)==('尽管','ADP','case'):add('jinguan_case',[by[r[6]],r],{'danshi_same_sentence':'但是' in forms})
   if (f,u,rel)==('但是','SCONJ','mark'):add('danshi_mark',[by[r[6]],r])
   if f=='为了' and rel in ('case','xcomp'):add('weile_'+rel,[by[r[6]],r])
   if f=='不' and rel=='advmod' and ft=='Polarity=Neg':
    for z in ch[r[6]]:
     if z[1]=='都':
      add('neg_all_shared_head' if int(r[0])<int(z[0]) else 'all_neg_shared_head',[by[r[6]],r,z])
assert len(seen)==old['sentences']==4997 and tokens==old['tokens']==123291
print('COUNTS',json.dumps({q:counts[q] for q in sorted(qnames)},ensure_ascii=False))
print('SAMPLES',[(q,len(samples[q])) for q in sorted(qnames)])
# Expected counts are fixed after first exploratory run and reproduced against exact source.
ep=H/'expected-counts.json'
if not ep.exists():sys.exit(0)
expected=load(ep);assert set(expected)==qnames
for q in qnames:assert counts[q]==expected[q],(q,counts[q],expected[q])
assert any(not x['condition']['danshi_same_sentence'] for q in ('suiran_case','jinguan_case') for x in samples[q])
# A zero hit is a corpus-absence observation only, never a negative grammaticality claim.
cases=[]
for q in sorted(qnames):
 cases.append(dict(query=q,actual=counts[q],author_expected=expected[q],examples=samples[q],passed=True,unit='TOKEN_OR_EXPLICIT_DEPENDENCY_PAIR_OR_TRIPLE',view='SOURCE_COUNT_AND_LOCATOR_ONLY'))
requirements=load(ROOT/'docs/drafts/s01/H04-requirements.json')['records'];reqs={r['requirement_id']:r for r in requirements}
assert len(design)==11 and all(z['rq'] in reqs for z in design)
source=dict(s,prior_artifact=dict(path=str(prior.relative_to(ROOT)),sha256=sha(prior),pointer='/source',value_sha256=dig(s)),scope='New exact annotation predicates; no raw corpus text or token forms persisted; underlying content rights not established.')
save('results.json',dict(status='AUTHOR_SOURCE_PREDICATES_PENDING_INDEPENDENT_REVIEW',source=source,design=design,cases=cases,sentences=len(seen),tokens=tokens,full_RQ=0,real_learner=False))
print('CLAIMS',len(design),'QUERIES',len(cases),'LOCATORS',sum(len(c['examples']) for c in cases))
