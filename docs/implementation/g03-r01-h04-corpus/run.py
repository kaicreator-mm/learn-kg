"""Pinned corpus structural observations; not a Mandarin grammar validator."""
import json,hashlib,sys,collections,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
SRC=Path(sys.argv[1])
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dig(v):return hashlib.sha256(canon(v).encode()).hexdigest()
pins={'zh_gsdsimp-ud-dev.conllu':'342a2969df6d6d08bdc25dbc067c93c86ab3099bb054a9921ae7067cbc2c53ad','zh_gsdsimp-ud-test.conllu':'573f59b799b499a920d2d5bdc0e3c1dbd7bcacf86bdece4334ecbd03e21b6150','zh_gsdsimp-ud-train.conllu':'9074cc5dc86dc2a65d8c135a7feac97170321e4f73e629ef261f6b9fabd358da','README.md':'ac036d793c868a0606dc170090edc21ac3bfd2cdf8b880cd0ed503d817755166','LICENSE.txt':'899b1804a12ebc090b96339614eede1b64b686721b650a71430b55b5235f7f79'}
for p,s in pins.items():assert sha(SRC/p)==s
head=subprocess.check_output(['git','-C',str(SRC),'rev-parse','HEAD'],text=True).strip();assert head=='9b1fc1d388b8f4ac7cf12a704995618571454b80'
assert 'CC BY-SA 4.0' in (SRC/'README.md').read_text() and 'not the underlying content' in (SRC/'README.md').read_text()
counts=collections.Counter();evidence=collections.defaultdict(list);sentids=set();sentences=0;tokens=0
def add(q,rs):
 counts[q]+=1
 if len(evidence[q])<3:evidence[q].append(dict(file=name,sent_id=sid,sentence_block_sha256=blockhash,token_rows=[dict(id=r[0],head=r[6],upos=r[3],deprel=r[7],features=r[5],row_sha256=dig(r)) for r in rs]))
for name in sorted(p for p in pins if p.endswith('.conllu')):
 for block in (SRC/name).read_text().strip().split('\n\n'):
  lines=block.splitlines();sid=next(l.split(' = ',1)[1] for l in lines if l.startswith('# sent_id = '))
  assert sid not in sentids;sentids.add(sid);sentences+=1
  blockhash=hashlib.sha256(block.encode()).hexdigest()
  rows=[l.split('\t') for l in lines if l and not l.startswith('#') and l.split('\t')[0].isdigit()]
  by={r[0]:r for r in rows};assert len(by)==len(rows)
  tokens+=len(rows);assert sum(r[6]=='0' for r in rows)==1
  ch=collections.defaultdict(list)
  for r in rows:
   assert len(r)==10 and (r[6]=='0' and r[7]=='root' or r[6] in by and r[7]!='root')
   v=r;seen=set()
   while v[6]!='0':
    assert v[0] not in seen;seen.add(v[0]);v=by[v[6]]
   ch[r[6]].append(r)
   if r[7] in {'nmod','amod','root','nsubj','obj','iobj','advmod','obl','case','conj'}:add(r[7],[r])
   if r[7]=='nmod:tmod':add('tmod',[r])
   form,up,feat,rel=r[1],r[3],r[5],r[7]
   if (form,up,rel,feat)==('吗','PART','discourse:sp','PartType=Int'):add('ma_int',[r])
   if (form,up,rel,feat)==('呢','PART','discourse:sp','PartType=Int'):add('ne_int',[r])
   if (form,up,rel,feat)==('不','ADV','advmod','Polarity=Neg'):add('bu_neg',[r])
   if (form,up,rel,feat)==('没','ADV','advmod','Polarity=Neg'):add('mei_neg',[r])
   if (form,up,rel,feat)==('没有','VERB','root','Polarity=Neg'):add('meiyou_root',[r])
   if (form,up,rel)==('不','PART','case'):add('bu_case',[r])
   if (form,up,rel)==('被','AUX','aux:pass'):add('bei_pass',[r])
   if (form,up,rel,feat)==('过','AUX','aux','Aspect=Perf'):add('guo_aux',[r])
   if form=='过' and up=='VERB':add('guo_verb',[r])
   if (form,up,rel,feat)==('着','AUX','aux','Aspect=Prog'):add('zhe_aux',[r])
   if (form,up,rel)==('着','VERB','xcomp'):add('zhe_verb',[r])
   if (form,up,rel)==('和','CCONJ','cc'):add('he_cc',[r])
   if (form,up,rel)==('和','ADP','case'):add('he_case',[r])
  for h in rows:
   cs=ch[h[0]];rs=collections.defaultdict(list)
   for r in cs:rs[r[7]].append(r)
   if rs['nmod:tmod'] and rs['aux']:add('time_and_aux',[h,rs['nmod:tmod'][0],rs['aux'][0]])
   if h[3]=='VERB':
    if rs['aux:pass'] and rs['nsubj:pass']:add('pass_both',[h,rs['aux:pass'][0],rs['nsubj:pass'][0]])
    for s in rs['nsubj']:
     for o in rs['obj']:add('SVO' if int(s[0])<int(h[0])<int(o[0]) else 'nonSVO',[s,h,o])
    for i in rs['iobj']:
     for o in rs['obj']:add('iobj_before_obj' if int(i[0])<int(o[0]) else 'iobj_other_order',[h,i,o])
expected={'nmod':16211,'amod':2045,'root':4997,'nsubj':9426,'obj':7748,'SVO':3406,'nonSVO':1,'ma_int':2,'ne_int':5,'bu_neg':201,'mei_neg':5,'meiyou_root':30,'bu_case':4,'bei_pass':412,'pass_both':272,'iobj':77,'iobj_before_obj':30,'iobj_other_order':0,'guo_aux':60,'guo_verb':7,'zhe_aux':131,'zhe_verb':1,'tmod':1615,'time_and_aux':198,'advmod':3185,'obl':3315,'case':9068,'conj':3228,'he_cc':769,'he_case':73}
cases=[]
for q,n in expected.items():
 assert counts[q]==n,(q,counts[q],n)
 cases.append(dict(query=q,actual=counts[q],author_expected=n,passed=True,examples=evidence[q]))
assert sentences==4997
packet=D/'g03-scope-adjudication/adjudication-input.json';assert sha(packet)=='5e4652650fa98ee7d56f5376c04e5c3e9238bb3df77c6beb2b00865f541c10ba'
rq={t['requirement_id']:t for t in load(packet)['topic_rows']}
claims=load(H/'claims.json');assert len(claims)==12
for c in claims:
 t=rq[c['rq']];assert t['owner']=='H04' and t['disposition']=='HOLD_REQUIRED_PROFESSIONAL_DEPTH'
 assert all(q in expected for q in c['queries']) and len(c['views'])==4
 c['requirement_pin']=t['requirement_sha256'];c['source_id']='UD-ZH-GSDSIMP-R2.16'
out=dict(status='AUTHOR_CHECKED_CORPUS_PREDICATES_PENDING_INDEPENDENT_REVIEW',source=dict(url='https://github.com/UniversalDependencies/UD_Chinese-GSDSimp',tag='r2.16',head=head,files=pins,genre='wiki',rights='ANNOTATIONS_CC_BY_SA_4_0_UNDERLYING_TEXT_RIGHTS_NOT_ESTABLISHED',access='ACTUAL_FULL_CONLLU_READ_NO_RAW_SENTENCES_PUBLISHED'),sentences=sentences,tokens=tokens,cases=cases,claims=claims,full_RQ_pass=0,qualification='NOT_GRANTED',scope='FINITE_ANNOTATION_CORPUS_EVIDENCE_NOT_MANDARIN_UNIVERSAL_GRAMMAR_OR_LEARNER_COMPETENCE')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('sentences',sentences,'tokens',tokens,'claims',len(claims),'queries',len(cases),'locators',sum(len(c['examples']) for c in cases))
